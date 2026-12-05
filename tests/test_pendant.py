"""Kiểm chứng MOVL lấy mẫu, bước FWD, dạy điểm và chạy từ giao diện Live Server."""

import json
import math
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app import APP_ID, Handler, RobotServer
from tools.launch import choose_server, existing_app
from robotics.core.kinematics import forward, from_pose, interpolate_transform, linear_path, rotation_error, to_pose
from robotics.core.model import RobotModel
from robotics.core.simulation import Simulation


class PendantTests(unittest.TestCase):
    """So sánh quỹ đạo TCP và chuyển động theo hệ TOOL với kết quả hình học mong đợi."""

    def setUp(self):
        self.sim = Simulation(RobotModel())

    def command(self, command, **values):
        self.sim.command({"command": command, **values})

    def finish(self):
        for _ in range(5000):
            self.sim.tick(0.1)
            if self.sim.status in ("completed", "held"):
                return
        self.fail("Chuyển động không kết thúc.")

    def test_fwd_one_step_then_resume(self):
        self.command("servo", enabled=True)
        self.command("step")
        self.finish()
        self.assertEqual(self.sim.status, "held")
        self.assertEqual(self.sim.current_line, 0)
        self.assertEqual(self.sim.completed, 0)
        q = self.sim.q.copy()
        self.sim.tick(0.15)
        self.assertEqual(self.sim.q, q)
        self.command("step")
        self.finish()
        self.assertEqual(self.sim.current_line, 1)
        self.assertEqual(self.sim.motion_kind, "MOVL")
        self.command("start")
        self.finish()
        self.assertEqual(self.sim.completed, 6)

    def test_preview_does_not_move(self):
        self.command("preview")
        self.assertEqual(self.sim.q, [0] * 6)
        self.assertFalse(self.sim.servo)
        self.assertEqual(len(self.sim.program), 25)
        self.assertIn("MOVL", {line["kind"] for line in self.sim.program})

    def test_linear_trajectory_within_half_mm(self):
        self.command("servo", enabled=True)
        self.command("mode", value="teach")
        self.command("cartesian", values=[600, 50, 480, 180, 0, 0], motion="MOVL")
        start = to_pose(forward(self.sim.model, self.sim.q)[-1])[:3]
        end = [600, 50, 480]
        direction = [b - a for a, b in zip(start, end)]
        for _ in range(200):
            self.sim.tick(0.012)
            point = to_pose(forward(self.sim.model, self.sim.q)[-1])[:3]
            fraction = sum((p - a) * d for p, a, d in zip(point, start, direction)) / sum(d*d for d in direction)
            on_line = [a + fraction * d for a, d in zip(start, direction)]
            self.assertLess(math.dist(point, on_line), 0.5)
        self.finish()
        self.assertLess(math.dist(to_pose(forward(self.sim.model, self.sim.q)[-1])[:3], end), 0.4)

    def test_tool_and_base_jog_are_different(self):
        self.command("mode", value="teach")
        self.command("servo", enabled=True)
        before = to_pose(forward(self.sim.model, self.sim.q)[-1])
        self.command("cartesian_jog", frame="TOOL", axis=2, delta=5)
        self.finish()
        after = to_pose(forward(self.sim.model, self.sim.q)[-1])
        self.assertAlmostEqual(after[2] - before[2], -5, delta=0.4)
        self.command("cartesian_jog", frame="BASE", axis=2, delta=5)
        self.finish()
        self.assertAlmostEqual(to_pose(forward(self.sim.model, self.sim.q)[-1])[2], before[2], delta=0.4)

    def test_teach_restore_rename_and_move(self):
        self.command("teach", name="Home mẫu")
        self.command("rename_point", id=0, name="Điểm A")
        points = self.sim.snapshot()["positions"]
        another = Simulation(self.sim.model)
        another.command({"command": "restore_points", "positions": points})
        self.assertEqual(another.positions[0]["name"], "Điểm A")
        self.command("mode", value="teach")
        self.command("servo", enabled=True)
        self.command("jog", axis=0, delta=10)
        self.finish()
        self.command("move_point", id=0)
        self.finish()
        self.assertEqual(self.sim.q, self.sim.model.home)
        self.command("delete_point", id=0)
        self.assertEqual(self.sim.positions, [])

    def test_invalid_restore_is_atomic(self):
        self.command("teach", name="Giữ lại")
        with self.assertRaises(ValueError):
            self.command("restore_points", positions=[{"name": "Lỗi", "joints": [999]*6}])
        self.assertEqual(self.sim.positions[0]["name"], "Giữ lại")

    def test_restore_preserves_ids_and_rejects_duplicates(self):
        self.command("teach", name="A")
        self.command("teach", name="B")
        self.command("delete_point", id=0)
        saved = self.sim.snapshot()["positions"]
        self.command("restore_points", positions=saved)
        self.assertEqual(self.sim.positions[0]["id"], 1)
        with self.assertRaises(ValueError):
            self.command("restore_points", positions=[saved[0], saved[0]])
        self.assertEqual(self.sim.positions[0]["id"], 1)


class ConnectionTests(unittest.TestCase):
    """Thực sự gọi preflight/POST khác cổng localhost và xác nhận launcher nhận diện server."""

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

    def test_live_server_cors_preflight_and_post(self):
        origin = "http://127.0.0.1:5500"
        request = Request(self.url + "/api/session", method="OPTIONS", headers={"Origin": origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type,x-session-id"})
        with urlopen(request, timeout=5) as response:
            self.assertEqual(response.status, 204)
            self.assertEqual(response.headers["Access-Control-Allow-Origin"], origin)
            self.assertIn("X-Session-ID", response.headers["Access-Control-Allow-Headers"])
        request = Request(self.url + "/api/session", data=b"{}", headers={"Origin": origin, "Content-Type": "application/json"})
        with urlopen(request, timeout=5) as response:
            self.assertEqual(response.headers["Access-Control-Allow-Origin"], origin)
            self.assertIn("session", json.load(response))

    def test_unrelated_origin_and_null_not_allowed(self):
        for origin in ("https://unrelated.example", "http://localhost.evil.example", "null"):
            with self.assertRaises(HTTPError) as error:
                urlopen(Request(self.url + "/api/session", method="OPTIONS", headers={"Origin": origin}), timeout=5)
            self.assertEqual(error.exception.code, 403)
            self.assertIsNone(error.exception.headers.get("Access-Control-Allow-Origin"))
            error.exception.close()

    def test_launcher_reuses_matching_server(self):
        self.assertTrue(existing_app(self.server.server_port))
        server, port = choose_server(self.server.server_port)
        self.assertIsNone(server)
        self.assertEqual(port, self.server.server_port)


if __name__ == "__main__":
    unittest.main()
