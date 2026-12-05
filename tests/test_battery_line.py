"""Parallel battery line: scheduling, interlocks, devices and stop semantics.

Dense geometry (static sweeps + concurrent pair certificate) is exercised by
tools/validate_battery_line.py; these tests run with collision checks off so
they finish quickly, except the explicit pair-checker tests at the end.
"""
import copy
import unittest
from robotics.core import timing
from robotics.cell import concurrency
from robotics.cell.battery_line import BatteryLine, WARNING, W02, W03, W04
from robotics.cell.line_schedule import INITIAL_TOKENS
from robotics.core.model import RobotModel


def station(**cfg):
    s = BatteryLine(RobotModel(), False)
    s.cfg.update(cfg)
    s.command({'command': 'swap_prepare'})
    s.command({'command': 'pendant_ready'})
    s.command({'command': 'speed', 'value': 100})
    return s


class BatteryLineTests(unittest.TestCase):
    def run_to(self, s, predicate, limit=20000, dt=.05, watch=None):
        for _ in range(limit):
            if predicate():
                return
            before = {r: e.q.copy() for r, e in s.line_robots().items()}
            s.tick(dt)
            if watch is not None:
                watch({r for r, e in s.line_robots().items() if e.q != before[r]})
        self.fail(f'Không đạt trạng thái mong đợi (status={s.swap_status}, warning={s.warning}, collision={s.collision})')

    def test_parallel_loop_finishes_packs_and_robots_overlap(self):
        s = station()
        s.command({'command': 'swap_start'})
        seen = set()
        self.run_to(s, lambda: s.accepted >= 3, watch=lambda moving: seen.add(frozenset(moving)))
        self.assertEqual(s.swap_status, 'running')
        self.assertTrue(any({'R1', 'R3'} <= m for m in seen), 'R1 và R3 phải có lúc cùng chuyển động')
        self.assertTrue(any({'R1', 'R2'} <= m for m in seen), 'R1 và R2 phải có lúc cùng chuyển động')
        self.assertEqual(len(s.bin_items), 3)
        self.assertEqual([b['slot'] for b in s.bin_items], [0, 1, 2])
        takt = s.takt()
        self.assertIsNotNone(takt['average'])
        # Parallel takt is well below the old sequential 177.8 s cycle and the
        # sum of the robots' own cycle times.
        serial = sum(seg['duration'] for lane in ('R1', 'R2', 'R3') for seg in s.programs[lane]['variants'][0])
        self.assertLess(takt['average'], serial)
        self.assertLess(takt['average'], 40)

    def test_every_compiled_move_is_certified_to_limits(self):
        s = BatteryLine(RobotModel(), False)
        programs, _ = s.compile_programs()
        for lane, program in programs.items():
            for seg in program['prologue']+[x for v in program['variants'] for x in v]:
                if seg.get('step'):
                    self.assertLessEqual(timing.certified(seg['step']), 1+1e-8, (lane, seg['phase']))

    def test_handshakes_are_deadlock_free_and_state_assumptions_hold(self):
        s = BatteryLine(RobotModel(), False)
        programs, _ = s.compile_programs()
        pairs, nodes, reach = concurrency.overlap_pairs(programs, INITIAL_TOKENS)
        self.assertEqual(concurrency.check_states(nodes, reach), [])
        keys = {(a[0], b[0]) for a, b in pairs}
        self.assertIn(('R1', 'R3'), keys)

    def test_removing_fixture_free_wait_is_detected(self):
        s = BatteryLine(RobotModel(), False)
        programs, _ = s.compile_programs()
        broken = copy.deepcopy(programs)
        broken['R3']['variants'] = [[seg for seg in v if seg.get('wait') != 'fixture_free'] for v in broken['R3']['variants']]
        initial = {k: v for k, v in INITIAL_TOKENS.items() if k != 'fixture_free'}
        pairs, nodes, reach = concurrency.overlap_pairs(broken, initial)
        self.assertTrue(concurrency.check_states(nodes, reach))

    def test_stop_freezes_scene_and_hold_freezes_all_lanes(self):
        s = station()
        s.command({'command': 'swap_start'})
        self.run_to(s, lambda: s.holding('R3') and s.pack_by_owner('fixture') is not None)
        s.command({'command': 'hold'})
        before = (copy.deepcopy(s.snapshot()['line']), {r: e.q.copy() for r, e in s.line_robots().items()})
        for _ in range(20):
            s.tick(.1)
        self.assertEqual(before, (s.snapshot()['line'], {r: e.q for r, e in s.line_robots().items()}))
        s.command({'command': 'swap_start'})
        s.tick(.1)
        s.command({'command': 'stop'})
        frozen = copy.deepcopy(s.snapshot()['line']['packs'])
        for _ in range(20):
            s.tick(.1)
        self.assertEqual(frozen, s.snapshot()['line']['packs'])
        with self.assertRaises(ValueError):
            s.command({'command': 'swap_start'})

    def test_estop_reset_keeps_poses_and_workpieces(self):
        s = station()
        s.command({'command': 'swap_start'})
        self.run_to(s, lambda: s.holding('R3'))
        s.command({'command': 'estop'})
        poses = {r: e.q.copy() for r, e in s.line_robots().items()}
        s.command({'command': 'reset'})
        s.tick(.15)
        self.assertEqual(poses, {r: e.q for r, e in s.line_robots().items()})
        self.assertTrue(s.holding('R3'))
        self.assertFalse(any(e.servo for e in s.line_robots().values()))

    def test_failed_inspection_is_pushed_out_and_robots_wait(self):
        s = BatteryLine(RobotModel(), False)
        s.command({'command': 'line_next_quality', 'value': 'fail'})
        self.assertEqual(s.packs[0]['inspection'], 'fail')
        s.command({'command': 'line_next_quality', 'value': 'pass'})
        s.packs[0]['inspection'] = 'fail'
        s.command({'command': 'swap_prepare'})
        s.command({'command': 'pendant_ready'})
        park = s.r3.q.copy()
        s.command({'command': 'swap_start'})
        self.run_to(s, lambda: s.warning == WARNING)
        self.run_to(s, lambda: s.rejected == 1)
        self.assertEqual(s.r3.q, park)
        self.assertEqual(len(s.reject_items), 1)
        self.run_to(s, lambda: s.holding('R3'))
        self.assertEqual(s.warning, '')

    def test_interlocks_refuse_out_of_order_events(self):
        s = station()
        lane = type('L', (), {'name': 'R1', 'variant': 0, 'time': 0.})()
        issue = s.on_complete(lane, {'kind': 'FEED', 'event': 'bolt:0'})
        self.assertIn('kẹp', issue['message'])
        issue = s.on_complete(type('L', (), {'name': 'R2'})(), {'kind': 'GRIP', 'event': 'grip:R2'})
        self.assertEqual(issue['part'], 'liên động')
        issue = s.on_complete(type('L', (), {'name': 'R3'})(), {'kind': 'GRIP', 'event': 'grip:R3'})
        self.assertIn('điểm dừng', issue['message'])

    def test_torque_ng_holds_then_retightens(self):
        s = station()
        s.command({'command': 'swap_start'})
        self.run_to(s, lambda: s.fixture_progress >= 1)
        s.command({'command': 'torque_ng'})
        self.run_to(s, lambda: s.swap_status == 'held')
        self.assertEqual(s.warning, W02)
        fixture = s.pack_by_owner('fixture')
        done = sum(fixture['bolts'])
        s.command({'command': 'swap_start'})
        self.run_to(s, lambda: sum(fixture['bolts']) > done)
        self.assertEqual(s.warning, '')

    def test_door_open_is_protective_stop(self):
        s = station()
        s.command({'command': 'swap_start'})
        s.tick(.5)
        s.command({'command': 'safety_input', 'name': 'door', 'value': False})
        self.assertEqual((s.swap_status, s.warning), ('held', W04))
        with self.assertRaises(ValueError):
            s.command({'command': 'swap_start'})
        with self.assertRaises(ValueError):
            s.command({'command': 'safety_reset'})
        s.command({'command': 'safety_input', 'name': 'door', 'value': True})
        s.command({'command': 'safety_reset'})
        s.command({'command': 'swap_start'})
        self.assertEqual(s.swap_status, 'running')
        self.assertFalse(s.snapshot()['line']['safety']['stop'])

    def test_full_bin_waits_for_exchange(self):
        s = station(auto_bin_exchange=False)
        s.command({'command': 'swap_start'})
        self.run_to(s, lambda: s.scheduler.lanes['R2'].waiting == '?bin_ok' and s.bin_full())
        self.assertEqual(s.warning, W03)
        finished = s.accepted
        for _ in range(40):
            s.tick(.1)
        self.assertEqual(s.accepted, finished)
        s.command({'command': 'bin_exchange'})
        self.run_to(s, lambda: s.accepted > finished)
        self.assertEqual(len(s.bin_items), 1)

    def test_check_never_moves_live_scene(self):
        s = BatteryLine(RobotModel(), False)
        poses = {r: e.q.copy() for r, e in s.line_robots().items()}
        packs = copy.deepcopy(s.packs)
        s.command({'command': 'swap_prepare'})
        self.assertEqual(poses, {r: e.q for r, e in s.line_robots().items()})
        self.assertEqual(packs, s.packs)
        self.assertFalse(any(b['installed'] for b in s.bolts))

    def test_scenario_reset_keeps_counts_and_points(self):
        s = station()
        s.command({'command': 'swap_start'})
        self.run_to(s, lambda: s.accepted >= 1)
        s.command({'command': 'stop'})
        s.command({'command': 'scenario_reset'})
        self.assertEqual(s.accepted, 1)
        self.assertEqual(s.swap_status, 'ready')
        self.assertEqual(len(s.packs), 1)
        self.assertFalse(s.servo)

    def test_sensor_inputs_follow_the_pack(self):
        s = BatteryLine(RobotModel(), False)
        p = s.packs[0]
        p['xyz'] = [-1.18, .75, .46]
        self.assertTrue(s.snapshot()['line']['sensor_presence'])
        p['xyz'], p['phase'] = [0, .75, .46], 'stop'
        state = s.snapshot()
        self.assertTrue(state['line']['sensor_stop'])
        self.assertTrue(state['pendant']['io']['inputs'][0])
        p['owner'] = 'fixture'
        state = s.snapshot()
        self.assertFalse(state['line']['sensor_stop'])
        self.assertTrue(state['pendant']['io']['inputs'][2])


class PairCertifierTests(unittest.TestCase):
    def test_thinning_keeps_ends_and_margin_is_below_pair_clearance(self):
        leaves = list(range(19))
        kept = concurrency.thin(leaves)
        self.assertEqual(kept[0], 0)
        self.assertEqual(kept[-1], 18)
        self.assertTrue(all(min(abs(i-k) for k in kept) <= concurrency.THIN//2 for i in leaves))
        self.assertAlmostEqual(concurrency.PAIR_CLEARANCE, .003+2*concurrency.MARGIN)

    def test_pair_checker_finds_robots_in_contact(self):
        s = BatteryLine(RobotModel(), True)
        checker = concurrency.PairChecker(s.collision_world)
        same = [(s.r2.q, False)]
        # R2 placed onto itself is a trivial contact; distant parks are clear.
        self.assertIsNotNone(checker.clear('R2', 'a', same, 'R2', 'b', same))
        self.assertIsNone(checker.clear('R1', 'c', [(s.q, False)], 'R3', 'd', [(s.r3.q, False)]))


if __name__ == '__main__':
    unittest.main()
