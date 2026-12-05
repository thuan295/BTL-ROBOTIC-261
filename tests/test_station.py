"""Kiểm chứng phối hợp hai robot và các liên động của chu kỳ thay pin."""
import copy
import unittest

from robotics.core.model import RobotModel
from robotics.cell.station import SwapStation


class StationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Tái dùng kế hoạch IK bất biến, mỗi kiểm thử vẫn có trạng thái độc lập.
        cls.prepared = SwapStation(RobotModel(), check_collisions=False)
        cls.prepared.prepare_swap()

    def setUp(self):
        self.s = copy.deepcopy(self.prepared)
        self.s.command({'command': 'servo', 'enabled': True})
        self.s.command({'command': 'swap_start'})

    def run_until(self, predicate):
        for _ in range(18000):
            if predicate():
                return
            self.s.tick(.15)
        self.fail('Chu kỳ không tiến tới trạng thái mong đợi.')

    def test_full_swap_and_ownership(self):
        seen = set()
        for _ in range(18000):
            s = self.s
            seen.add(s.stage)
            if s.stage == 2:
                self.assertEqual(s.lift, 1)
                self.assertTrue(s.verified)
                self.assertIsNone(s.carry)
            if 3 <= s.stage < 9:
                self.assertTrue(all(not b['installed'] for b in s.bolts))
            if s.stage in (8, 9):
                self.assertEqual(s.r2.q, s.r2_home)
            if s.stage == 9:
                self.assertEqual(s.new_at, 'vehicle')
                self.assertEqual(s.lift, 1)
            if s.carry:
                self.assertEqual(getattr(s, s.carry+'_at'), 'r2')
            if s.swap_status == 'completed':
                break
            s.tick(.15)
        self.assertEqual(seen, set(range(12)))
        self.assertEqual(self.s.swap_status, 'completed')
        self.assertEqual((self.s.old_at, self.s.new_at), ('rack-old', 'vehicle'))
        self.assertEqual(self.s.lift, 0)
        self.assertTrue(all(b['installed'] for b in self.s.bolts))

    def test_hold_and_servo_freeze_transfer(self):
        self.run_until(lambda: self.s.stage == 5 and self.s.clock > 1)
        self.s.command({'command': 'hold'})
        before = (self.s.clock, self.s.r2.q.copy(), self.s.old_at)
        self.s.tick(.15)
        self.assertEqual(before, (self.s.clock, self.s.r2.q, self.s.old_at))
        self.s.command({'command': 'swap_start'})
        self.s.command({'command': 'servo', 'enabled': False})
        self.s.tick(.15)
        self.assertEqual(before, (self.s.clock, self.s.r2.q, self.s.old_at))

    def test_estop_keeps_pack_and_requires_new_scenario(self):
        self.run_until(lambda: self.s.carry == 'old')
        before = self.s.r2.q.copy()
        self.s.command({'command': 'estop'})
        self.s.tick(.15)
        self.assertEqual(before, self.s.r2.q)
        self.assertEqual(self.s.old_at, 'r2')
        with self.assertRaises(ValueError):
            self.s.command({'command': 'swap_start'})
        self.s.command({'command': 'reset'})
        self.s.command({'command': 'servo', 'enabled': True})
        with self.assertRaises(ValueError):
            self.s.command({'command': 'swap_start'})

    def test_manual_and_mode_switch_are_blocked(self):
        for command in [{'command': 'start'}, {'command': 'home'},
                        {'command': 'station_mode', 'enabled': False},
                        {'command': 'swap_prepare'}]:
            with self.assertRaises(ValueError):
                self.s.command(command)

    def test_fwd_pauses_between_stages_and_after_bolt_job(self):
        # FWD dừng ở ranh giới công đoạn, kể cả công đoạn có nhiều đoạn MOVL của R1.
        self.s.command({'command': 'hold'})
        for next_stage in (1, 2, 3):
            self.s.command({'command': 'swap_step'})
            self.run_until(lambda: self.s.swap_status == 'held')
            self.assertEqual(self.s.stage, next_stage)
            before = (self.s.clock, self.s.q.copy(), self.s.r2.q.copy(), self.s.lift)
            self.s.tick(.15)
            self.assertEqual(before, (self.s.clock, self.s.q, self.s.r2.q, self.s.lift))
        self.assertTrue(all(not b['installed'] for b in self.s.bolts))

    def test_world_readouts_match_robot_frames(self):
        # R1 lắp ngược và R2 quay đế; readout không được nhầm tọa độ LOCAL với WORLD.
        f = self.s.snapshot()['station']
        self.assertAlmostEqual(f['r1_frames'][0][2][3], 1.4)
        self.assertAlmostEqual(f['r2_frames'][0][0][3], 1.435)
        for robot in ('r1', 'r2'):
            for axis in range(3):
                self.assertAlmostEqual(f[robot+'_tcp'][axis], f[robot+'_frames'][-1][axis][3]*1000)


if __name__ == '__main__':
    unittest.main()
