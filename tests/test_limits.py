"""Speed limits from config/robot.json (All_TN-Robot.pdf p.4, Table 1)."""
import copy
import json
import math
import unittest
from robotics.core import limits, timing
from robotics.core.model import RobotModel
from robotics.core.kinematics import forward


class LimitTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads(limits.CONFIG.read_text(encoding='utf-8'))

    def test_joint_speeds_match_datasheet_table(self):
        lim = limits.load(self.config)
        self.assertEqual([round(math.degrees(v)) for v in lim.joint_v], [315, 315, 420, 600, 600, 600])
        self.assertEqual(timing.PLAY_JOINT, lim.joint_v)
        self.assertLessEqual(lim.teach_tcp, .25)

    def test_invalid_limits_are_rejected(self):
        for key, value in (('joint_velocity_deg_s', [315]*5), ('joint_accel_deg_s2', [0]*6), ('movl_max_mm_s', -1)):
            bad = copy.deepcopy(self.config)
            bad['limits'][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                limits.load(bad)
        bad = copy.deepcopy(self.config)
        bad['limits']['manual']['high_speed_cartesian_mm_s'] = 400
        with self.assertRaises(ValueError):
            limits.load(bad)

    def test_levers_bound_actual_tcp_speed(self):
        model = RobotModel()
        lim = model.motion_limits
        q = [0.3, -0.4, 0.5, 0.2, -0.6, 0.1]
        tip = lambda x: [r[3] for r in forward(model, x)[-1][:3]]
        for axis in range(6):
            d = 1e-6
            moved = q.copy()
            moved[axis] += d
            speed = math.dist(tip(q), tip(moved))/d
            self.assertLessEqual(speed, lim.levers[axis]+1e-6, axis)

    def test_profiles_respect_joint_tcp_and_acceleration_limits(self):
        model = RobotModel()
        start = model.home.copy()
        target = [0.8, -0.5, 0.6, 1.0, -0.7, 1.2]
        step = {'q': target, 'kind': 'MOVJ', 'samples': None}
        timing.prepare(step, start, model, 1)
        self.assertLessEqual(timing.certified(step), 1+1e-8)
        slow = {'q': target, 'kind': 'MOVJ', 'samples': None}
        timing.prepare(slow, start, model, 1, teach=True)
        self.assertGreater(slow['duration'], step['duration'])
        self.assertLessEqual(slow['timing_limits']['tcp'], .25+1e-12)


if __name__ == '__main__':
    unittest.main()
