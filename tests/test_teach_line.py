"""TEACH / JOB CODE on the battery line: OT#1 end effector and the manual machine
controller (conveyor Start/Stop, clamp valve).

Reference: huong_dan_thi_nghiem_robot.pdf p.3 and p.6 (OT#1 toggles the end
effector in TEACH; the part must lie right under the tool), p.10-11 (DOUT
OT#(1) ON + TIMER in a JOB); All_TN-Robot.pdf p.26 (the machine controller runs
the conveyor, which stops when the part blocks the sensor and reports IN#1).
"""
import unittest
from robotics.core.model import RobotModel
from robotics.core.kinematics import analytic_solutions, from_pose, multiply
from robotics.cell import layout
from robotics.cell import battery_line as bl


class TeachLineTests(unittest.TestCase):
    def setUp(self):
        self.s = bl.BatteryLine(RobotModel())

    def cmd(self, name, **data):
        self.s.command({'command': name, **data})

    def run_for(self, seconds, dt=.1):
        for _ in range(round(seconds/dt)):
            self.s.tick(dt)

    def place(self, robot, pose, dz=0.):
        """Put a robot at a tool pose (the jog itself is covered elsewhere)."""
        pose = [*pose[:2], pose[2]+dz, *pose[3:]]
        e = self.s.robot_engine(robot)
        local = multiply(layout.inverse_rigid(self.s.line_mount(robot)), from_pose(pose))
        e.q = analytic_solutions(self.s.model, local, e.q)[0]
        self.assertIsNone(self.s.collision_world.at(robot, e.q))

    def ot1(self, value):
        self.cmd('io_set', bank='outputs', index=0, value=value)
        self.run_for(.4)

    def feed_to_stop(self):
        self.cmd('mc_conveyor', value=True)
        for _ in range(120):
            self.s.tick(.1)
            belt = self.s.pack_by_owner('belt')
            if belt and belt['phase'] == 'stop':
                break
        self.cmd('mc_conveyor', value=False)
        return belt

    def teach(self, robot):
        self.cmd('pendant_mode', value='teach')
        self.cmd('pendant_select', robot=robot)

    def test_conveyor_runs_in_teach_and_stops_at_the_sensor(self):
        self.teach('R3')
        self.cmd('mc_conveyor', value=True)
        self.run_for(.5)
        self.assertTrue(self.s.snapshot()['line']['conveyor_running'])
        self.run_for(8)
        belt = self.s.pack_by_owner('belt')
        self.assertEqual(belt['phase'], 'stop')
        line = self.s.snapshot()['line']
        self.assertFalse(line['conveyor_running'])
        for e in self.s.engines():
            self.assertTrue(e.io['inputs'][0], 'IN#1 wired to every controller')

    def test_conveyor_stops_before_the_pack_hits_a_lowered_r3(self):
        self.teach('R3')
        self.place('R3', bl.R3_GRIP)
        self.cmd('mc_conveyor', value=True)
        self.run_for(10)
        belt = self.s.pack_by_owner('belt')
        self.assertFalse(self.s.mc_conveyor)
        self.assertNotEqual(belt['phase'], 'stop')
        self.assertIsNone(self.s.collision_world.at('R3', self.s.r3.q))
        self.assertTrue(any('sắp chạm R3' in x['message'] for x in list(self.s.logs)[:3]))

    def test_r3_picks_from_belt_places_on_fixture_and_refuses_mid_air_release(self):
        self.teach('R3')
        self.feed_to_stop()
        self.place('R3', bl.R3_GRIP)
        self.ot1(True)
        self.assertTrue(self.s.holding('R3'))
        self.assertTrue(self.s.r3.io['inputs'][5], 'IN#6 gripper has part')
        self.assertFalse(self.s.r2.io['inputs'][5])
        self.place('R3', bl.S3)
        self.ot1(False)
        self.assertTrue(self.s.holding('R3'), 'no support below: jaws stay closed')
        self.assertTrue(self.s.r3.io['outputs'][0])
        self.assertEqual(self.s.warning, bl.W05)
        self.place('R3', bl.FIX_GRIP)
        self.ot1(False)
        self.assertEqual(self.s.pack_by_owner('fixture')['xyz'], list(bl.dev.FIXTURE_XYZ))
        self.assertEqual(self.s.warning, '')
        self.assertTrue(all(e.io['inputs'][2] for e in self.s.engines()), 'IN#3 part on fixture')

    def test_misaligned_grip_closes_empty_and_explains(self):
        self.teach('R3')
        self.feed_to_stop()
        self.place('R3', bl.R3_GRIP, dz=10)
        self.ot1(True)
        self.assertFalse(self.s.holding('R3'))
        self.assertEqual(self.s.grip['R3'], 1.)
        self.assertTrue(any('lệch cao +10.0 mm' in x['message'] for x in list(self.s.logs)[:3]))

    def test_r2_cannot_take_a_clamped_pack_then_takes_it_to_the_bin(self):
        self.teach('R3')
        self.feed_to_stop()
        self.place('R3', bl.R3_GRIP)
        self.ot1(True)
        self.place('R3', bl.FIX_GRIP)
        self.ot1(False)
        self.s.r3.q = self.s.parks['R3'].copy()
        self.cmd('mc_clamp', value=True)
        self.run_for(.5)
        self.assertEqual(self.s.fixture_progress, 1.)
        self.assertTrue(self.s.r2.io['inputs'][3], 'IN#4 clamp closed')
        self.cmd('pendant_select', robot='R2')
        self.place('R2', bl.FIX_GRIP)
        self.ot1(True)
        self.assertFalse(self.s.holding('R2'), 'clamped pack is not taken')
        self.ot1(False)
        self.cmd('mc_clamp', value=False)
        self.run_for(.5)
        self.ot1(True)
        self.assertTrue(self.s.holding('R2'))
        x, y, z = bl.dev.bin_slot_xyz(0)
        self.place('R2', [x*1000, y*1000, (z+bl.GRIP_HEIGHT)*1000, 180, 0, 0])
        self.ot1(False)
        self.assertEqual(len(self.s.bin_items), 1)
        self.assertFalse(self.s.holding('R2'))

    def test_machine_controller_is_manual_only(self):
        with self.assertRaises(ValueError):
            self.cmd('mc_conveyor', value=True)
        self.teach('R2')
        self.cmd('mc_conveyor', value=True)
        self.cmd('pendant_mode', value='play')
        self.assertFalse(self.s.mc_conveyor, 'leaving manual stops the conveyor')

    def test_teach_changes_must_be_reset_before_auto_check(self):
        self.teach('R3')
        self.place('R3', bl.R3_GRIP)
        self.ot1(True)
        self.s.r3.q = self.s.parks['R3'].copy()
        self.cmd('pendant_mode', value='play')
        with self.assertRaises(ValueError):
            self.cmd('swap_prepare')

    def test_manual_example_job_moves_a_pack_from_belt_to_fixture(self):
        """The R3 JOB printed in docs/HUONG-DAN-HE-THONG.md section 16.5."""
        from robotics.core.simulation import Simulation
        for name, pose in (('TREN BANG', [0, 750, 700, 180, 0, 0]), ('GAP BANG', bl.R3_GRIP), ('CHO S3', bl.S3),
                           ('TREN DO GA', bl.FIX_ABOVE), ('DAT DO GA', bl.FIX_GRIP)):
            self.place('R3', pose)
            Simulation.command(self.s.r3, {'command': 'teach', 'name': name})
        self.s.r3.q = self.s.parks['R3'].copy()
        ids = [p['id'] for p in self.s.r3.positions]
        source = '\n'.join(['NOP', 'WAIT IN#(1)=ON T=20', f'MOVJ P{ids[0]:03d} VJ=20', f'MOVL P{ids[1]:03d} V=100',
                            'DOUT OT#(1) ON', 'TIMER T=0.20', f'MOVL P{ids[0]:03d} V=100', f'MOVJ P{ids[2]:03d} VJ=20',
                            f'MOVJ P{ids[3]:03d} VJ=20', f'MOVL P{ids[4]:03d} V=100', 'DOUT OT#(1) OFF', 'TIMER T=0.20',
                            f'MOVL P{ids[3]:03d} V=100', f'MOVJ P{ids[2]:03d} VJ=20', 'END'])
        self.cmd('program_mode', value='code')
        self.cmd('servo', enabled=True)
        self.cmd('code_check', robot='R3', source=source)
        self.cmd('mc_conveyor', value=True)
        self.cmd('swap_start')
        for _ in range(600):
            self.s.tick(.1)
            if self.s.r3.status != 'running':
                break
        self.assertEqual(self.s.r3.status, 'completed', self.s.r3.phase)
        self.assertIsNone(self.s.r3.collision)
        self.assertEqual(self.s.pack_by_owner('fixture')['xyz'], list(bl.dev.FIXTURE_XYZ))
        self.assertFalse(self.s.holding('R3'))

    def test_manual_r2_route_takes_the_fixture_pack_to_bin_layer_one(self):
        """R2 via points of the table in docs section 8.7, run as a JOB."""
        from robotics.core.simulation import Simulation
        pack = self.s.pack_by_owner('belt')
        pack.update(owner='fixture', xyz=list(bl.dev.FIXTURE_XYZ), phase='placed')
        x, y, z = bl.dev.bin_slot_xyz(0)
        route = [bl.S2, bl.FIX_ABOVE, bl.FIX_GRIP, bl.R2_OUT, bl.R2_CORRIDOR, bl.BIN_ABOVE,
                 [x*1000, y*1000, (z+bl.GRIP_HEIGHT)*1000, 180, 0, 0]]
        for k, pose in enumerate(route):
            self.place('R2', pose)
            Simulation.command(self.s.r2, {'command': 'teach', 'name': f'R2-{k}'})
        self.s.r2.q = self.s.parks['R2'].copy()
        P = [f'P{p["id"]:03d}' for p in self.s.r2.positions]
        source = '\n'.join(['NOP', f'MOVJ {P[0]} VJ=20', f'MOVJ {P[1]} VJ=20', f'MOVL {P[2]} V=100', 'DOUT OT#(1) ON',
                            'TIMER T=0.20', f'MOVL {P[1]} V=100', f'MOVJ {P[0]} VJ=20', f'MOVJ {P[3]} VJ=20',
                            f'MOVJ {P[4]} VJ=20', f'MOVJ {P[5]} VJ=20', f'MOVL {P[6]} V=100', 'DOUT OT#(1) OFF',
                            'TIMER T=0.20', f'MOVL {P[5]} V=100', 'END'])
        self.cmd('program_mode', value='code')
        self.cmd('servo', enabled=True)
        self.cmd('code_check', robot='R2', source=source)
        self.cmd('swap_start')
        for _ in range(900):
            self.s.tick(.1)
            if self.s.r2.status != 'running':
                break
        self.assertEqual(self.s.r2.status, 'completed', self.s.r2.phase)
        self.assertEqual(len(self.s.bin_items), 1)
        self.assertIsNone(self.s.pack_by_owner('fixture'))

    def test_r3_job_dout_ot1_grips(self):
        self.cmd('program_mode', value='code')
        self.feed_to_stop()
        self.place('R3', bl.R3_GRIP)
        self.cmd('servo', enabled=True)
        self.cmd('code_check', robot='R3', source='DOUT OT#(1) ON\nTIMER T=0.30\nEND')
        self.cmd('swap_start')
        self.run_for(1.)
        self.assertTrue(self.s.holding('R3'))
        self.assertEqual(self.s.r3.status, 'completed')


if __name__ == '__main__':
    unittest.main()
