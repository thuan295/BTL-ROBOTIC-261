"""Kiểm tra hành vi vận hành mới: phiên, liên động và dữ liệu JOB sống."""
import unittest
from robotics.core.model import RobotModel
from robotics.cell.station import SwapStation
from robotics.inform.robot_program import compile_job


class PendantControlsTests(unittest.TestCase):
    def setUp(self):
        self.s = SwapStation(RobotModel(), check_collisions=False)

    def cmd(self, name, **values):
        self.s.command({'command':name, **values})

    def code(self, source, robot='R1'):
        self.cmd('program_mode',value='code')
        self.cmd('code_check',source=source,robot=robot)
        self.cmd('swap_start')

    def test_startup_servo_on_without_automatic_motion(self):
        q=self.s.q.copy()
        for _ in range(30):self.s.tick(.15)
        self.assertTrue(self.s.servo)
        self.assertTrue(self.s.r2.servo)
        self.assertEqual(self.s.swap_status,'ready')
        self.assertEqual(self.s.q,q)
        self.cmd('program_mode',value='code')
        self.assertTrue(self.s.servo)
        self.cmd('program_mode',value='sequence')
        self.cmd('station_mode',enabled=False)
        self.assertTrue(self.s.servo)
        self.cmd('estop')
        self.cmd('reset')
        self.assertFalse(self.s.servo)
        with self.assertRaises(ValueError):self.cmd('home')

    def test_interlock_is_modifier_and_remote_requires_external_commands(self):
        self.code('MOVJ J=10,0,0,0,0,0 VJ=20\nEND')
        self.s.tick(.15)
        self.cmd('pendant_control',kind='interlock',enabled=True)
        self.assertEqual(self.s.status,'running')
        self.cmd('pendant_control',kind='remote',enabled=True)
        q=self.s.q.copy()
        for _ in range(20):self.s.tick(.15)
        self.assertEqual(self.s.q,q)
        self.assertFalse(self.s.servo)
        with self.assertRaises(ValueError):self.cmd('swap_start')
        with self.assertRaises(ValueError):self.cmd('io_set',bank='inputs',index=0,value=True)
        self.cmd('pendant_control',kind='remote',enabled=False)
        self.cmd('servo',enabled=True)
        self.cmd('code_check',source='MOVJ J=10,0,0,0,0,0 VJ=20\nEND',robot='R1')
        self.cmd('swap_start')
        self.cmd('pendant_test_end')
        self.assertEqual(self.s.status,'held')
        self.cmd('estop');self.assertFalse(self.s.servo);self.assertFalse(self.s.r2.servo)

    def test_live_wait_output_and_registers_for_both_robots(self):
        source='DOUT OT#(2) ON\nWAIT IN#(1)=ON T=10\nSET I000 4\nADD I000 -1\nDOUT OT#(2) OFF\nEND'
        for robot in ('R1','R2'):
            self.setUp()
            self.code(source,robot)
            for _ in range(8):self.s.tick(.15)
            engine=self.s if robot=='R1' else self.s.r2
            self.assertTrue(self.s.io['outputs'][1])
            self.assertEqual(engine.status,'running')
            self.assertEqual(self.s.snapshot()['code']['line'],2)
            self.assertEqual(self.s.io['integers'][0],0)
            self.cmd('io_set',bank='inputs',index=0,value=True)
            for _ in range(15):self.s.tick(.15)
            self.assertEqual(engine.status,'completed')
            self.assertEqual(self.s.io['integers'][0],3)
            self.assertFalse(self.s.io['outputs'][1])

    def test_wait_timeout_hold_resume_and_no_effect_during_check(self):
        self.cmd('program_mode',value='code')
        self.cmd('code_check',source='WAIT IN#(1)=ON T=0.3\nDOUT OT#(1) ON\nEND')
        self.assertFalse(self.s.io['outputs'][0])
        self.cmd('swap_start')
        for _ in range(8):self.s.tick(.15)
        self.assertEqual(self.s.status,'held')
        self.assertFalse(self.s.io['outputs'][0])
        self.cmd('io_set',bank='inputs',index=0,value=True)
        self.cmd('swap_start')
        for _ in range(8):self.s.tick(.15)
        self.assertEqual(self.s.status,'completed')
        self.assertTrue(self.s.io['outputs'][0])

    def test_data_limits_and_register_overflow_are_not_silent(self):
        for payload in ({'command':'io_set','bank':'inputs','index':-1,'value':True},
                        {'command':'io_set','bank':'inputs','index':True,'value':True},
                        {'command':'integer_set','index':0,'value':1.5},
                        {'command':'integer_set','index':0,'value':10**9}):
            with self.assertRaises(ValueError):self.s.command(payload)
        for source in ('DOUT OT#(9) ON\nEND','SET I008 1\nEND','WAIT IN#(1)=ON T=0\nEND'):
            with self.assertRaises(ValueError):compile_job(self.s.model,source,self.s.q,[])
        self.cmd('integer_set',index=0,value=999999999)
        self.code('ADD I000 1\nEND')
        for _ in range(5):self.s.tick(.15)
        self.assertEqual(self.s.status,'held')
        self.assertEqual(self.s.io['integers'][0],999999999)
