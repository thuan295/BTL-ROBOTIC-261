"""Kiểm tra toán học, FSM và HTTP thật; chạy bằng python -m unittest discover -s tests -v."""

import json
import math
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app import Handler, RobotServer
from robotics.core.kinematics import error_vector, forward, from_pose, inverse, rotation_error, to_pose
from robotics.core.model import RobotModel
from robotics.core.simulation import Simulation


class KinematicsTests(unittest.TestCase):
    """Dùng kết quả hình học độc lập và sai số ma trận để tránh chỉ so sánh số Euler."""

    def setUp(self):
        self.model = RobotModel()

    def test_home_geometry(self):
        # Hai khâu tại theta2=60°, theta3=-60°, tool hướng xuống 180 mm.
        tcp = to_pose(forward(self.model, [0] * 6)[-1])
        self.assertAlmostEqual(tcp[0], 480 * math.cos(math.pi / 3) + 420, places=6)
        self.assertAlmostEqual(tcp[1], 0, places=6)
        self.assertAlmostEqual(tcp[2], 320 + 480 * math.sin(math.pi / 3) - 180, places=6)
        self.assertAlmostEqual(abs(tcp[3]), 180, places=6)

    def test_ik_round_trip(self):
        for degrees in ([20, -15, 25, 35, -25, 50], [-30, 10, -20, -40, 35, -60], [40, 25, -30, 10, 60, 20]):
            with self.subTest(degrees=degrees):
                target = forward(self.model, list(map(math.radians, degrees)))[-1]
                answer = inverse(self.model, target, self.model.home)
                delta = error_vector(target, forward(self.model, answer)[-1])
                self.assertLess(math.dist(delta[:3], [0] * 3), 0.0004)
                self.assertLess(math.dist(delta[3:], [0] * 3), 0.004)
                self.assertTrue(self.model.valid(answer))

    def test_unreachable_target(self):
        with self.assertRaisesRegex(ValueError, "IK"):
            inverse(self.model, from_pose([1900, 1900, 1900, 180, 0, 0]), self.model.home)

    def test_pi_rotation_is_not_zero(self):
        error = rotation_error(from_pose([0, 0, 0, 180, 0, 0]), from_pose([0] * 6))
        self.assertAlmostEqual(math.dist(error, [0] * 3), math.pi, places=6)

    def test_pose_matrix_round_trip(self):
        for angles in ([20, 30, 40], [0, 90, 35], [10, -90, 0], [180, 0, 0]):
            transform = from_pose([450, 100, 420, *angles])
            rebuilt = from_pose(to_pose(transform))
            for i in range(4):
                for j in range(4):
                    self.assertAlmostEqual(transform[i][j], rebuilt[i][j], places=7)


class SimulationTests(unittest.TestCase):
    """Xác nhận khóa servo/E-stop và khả năng tiếp tục đúng điểm sau HOLD."""

    def setUp(self):
        self.sim = Simulation(RobotModel())

    def cmd(self, command, **kwargs):
        self.sim.command({"command": command, **kwargs})

    def finish(self):
        for _ in range(12000):
            self.sim.tick(0.15)
            if self.sim.status == "completed":
                return
        self.fail("JOB không hoàn thành trong thời gian giới hạn.")

    def test_servo_required(self):
        with self.assertRaisesRegex(ValueError, "Servo"):
            self.cmd("start")
        self.assertEqual(self.sim.q, [0] * 6)

    def test_hold_resume_servo_off(self):
        self.cmd("servo", enabled=True)
        self.cmd("start")
        for _ in range(4):
            self.sim.tick(0.1)
        self.cmd("hold")
        held_q = self.sim.q.copy()
        for _ in range(10):
            self.sim.tick(0.15)
        self.assertEqual(self.sim.q, held_q)
        self.cmd("start")
        self.sim.tick(0.1)
        self.assertNotEqual(self.sim.q, held_q)
        self.cmd("servo", enabled=False)
        held_q = self.sim.q.copy()
        self.sim.tick(0.1)
        self.assertEqual(self.sim.q, held_q)
        self.assertEqual(self.sim.status, "held")

    def test_estop_latch_and_reset(self):
        self.cmd("servo", enabled=True)
        self.cmd("start")
        self.sim.tick(0.1)
        self.cmd("estop")
        q = self.sim.q.copy()
        self.assertFalse(self.sim.servo)
        self.assertTrue(self.sim.estop)
        self.assertEqual(len(self.sim.steps), 0)
        with self.assertRaises(ValueError):
            self.cmd("servo", enabled=True)
        self.cmd("stop")
        self.assertTrue(self.sim.estop)
        self.assertEqual(self.sim.status, "estop")
        self.cmd("reset")
        self.assertFalse(self.sim.estop)
        self.assertFalse(self.sim.servo)
        self.assertEqual(self.sim.q, q)

    def test_remove_then_install_every_count(self):
        for count in (4, 6, 8):
            with self.subTest(count=count):
                self.setUp()
                self.cmd("settings", bolt_count=count)
                self.cmd("servo", enabled=True)
                self.cmd("speed", value=100)
                self.cmd("start")
                self.finish()
                self.assertEqual(self.sim.completed, count)
                self.assertTrue(all(not b["installed"] for b in self.sim.bolts))
                self.assertEqual(self.sim.q, self.sim.model.home)
                self.cmd("job", value="INSTALL-BOLT")
                self.cmd("start")
                self.finish()
                self.assertEqual(self.sim.completed, count)
                self.assertTrue(all(b["installed"] for b in self.sim.bolts))

    def test_changed_battery_pose(self):
        for yaw in (-15, 15):
            self.cmd("settings", battery_x=580, battery_y=20, battery_yaw=yaw, bolt_count=8)
            self.sim.build_job()
            self.assertEqual(len(self.sim.steps), 33)
            self.sim.clear_motion()

    def test_reject_unreachable_plan_without_moving(self):
        self.cmd("settings", battery_x=750, battery_y=180, battery_yaw=45, bolt_count=8)
        self.cmd("servo", enabled=True)
        before = self.sim.q.copy()
        with self.assertRaisesRegex(ValueError, "IK"):
            self.cmd("start")
        self.assertEqual(self.sim.q, before)
        self.assertEqual(len(self.sim.steps), 0)
        self.assertNotEqual(self.sim.status, "running")

    def test_stop_and_restart_keeps_completed_bolts(self):
        self.cmd("servo", enabled=True)
        self.cmd("speed", value=100)
        self.cmd("start")
        while self.sim.completed < 1:
            self.sim.tick(0.15)
        self.cmd("stop")
        self.assertEqual(self.sim.completed, 1)
        self.cmd("start")
        self.finish()
        self.assertEqual(self.sim.completed, 6)

    def test_manual_hold_resume_and_limits(self):
        self.cmd("mode", value="teach")
        self.cmd("servo", enabled=True)
        self.cmd("jog", axis=0, delta=10)
        self.sim.tick(0.1)
        self.cmd("hold")
        self.cmd("start")
        self.finish()
        self.assertAlmostEqual(math.degrees(self.sim.q[0]), 10)
        with self.assertRaises(ValueError):
            self.cmd("joints", values=[999, 0, 0, 0, 0, 0])
        with self.assertRaises(ValueError):
            self.cmd("settings", speed=float("nan"))


class HttpTests(unittest.TestCase):
    """Dùng HTTP trên loopback để kiểm tra tích hợp thực giữa API, phiên và bộ điều khiển."""

    @classmethod
    def setUpClass(cls):
        cls.server = RobotServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def post(self, path, payload=None, session="", origin=None):
        headers = {"Content-Type": "application/json", "X-Session-ID": session}
        if origin:
            headers["Origin"] = origin
        req = Request(self.url + path, data=json.dumps(payload or {}).encode(), headers=headers)
        with urlopen(req, timeout=10) as response:
            return json.load(response)

    def test_separate_sessions(self):
        first, second = self.post("/api/session"), self.post("/api/session")
        self.assertTrue(first['state']['servo'])
        self.assertTrue(second['state']['servo'])
        self.post("/api/control", {"command": "servo", "enabled": False}, first["session"])
        self.assertTrue(self.post("/api/state", session=second["session"])["state"]["servo"])
        self.assertFalse(self.post("/api/state", session=first["session"])["state"]["servo"])

    def test_unknown_session_and_cross_origin(self):
        with self.assertRaises(HTTPError) as error:
            self.post("/api/state", session="missing")
        self.assertEqual(error.exception.code, 401)
        error.exception.close()
        with self.assertRaises(HTTPError) as error:
            self.post("/api/session", origin="https://unrelated.example")
        self.assertEqual(error.exception.code, 403)
        error.exception.close()

    def test_bad_command_returns_400(self):
        session = self.post("/api/session")["session"]
        with self.assertRaises(HTTPError) as error:
            self.post("/api/control", {"command": "joints", "values": []}, session)
        self.assertEqual(error.exception.code, 400)
        error.exception.close()

    def test_health_and_no_source_file_access(self):
        with urlopen(self.url + "/api/health", timeout=5) as response:
            self.assertTrue(json.load(response)["ok"])
        with self.assertRaises(HTTPError) as error:
            urlopen(self.url + "/../../app.py", timeout=5)
        self.assertEqual(error.exception.code, 404)
        error.exception.close()


if __name__ == "__main__":
    unittest.main()
