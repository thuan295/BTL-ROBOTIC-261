"""JOB control flow, held teaching keys, live data and error boundaries."""
import math
import unittest
from robotics.core.model import RobotModel
from robotics.cell.station import SwapStation
from robotics.inform.jobs import JobProgram

class JobRuntimeTests(unittest.TestCase):
    def setUp(self):self.s=SwapStation(RobotModel(),check_collisions=False)
    def cmd(self,name,**data):self.s.command({'command':name,**data})
    def check(self,source,robot='R1'):
        self.cmd('program_mode',value='code');self.cmd('code_check',source=source,robot=robot)
    def run_vm(self,vm):
        self.s.program_mode='code';self.s.code_vm=vm;self.s.code_checked=True;self.s.code_robot='R1';self.s.status='ready';self.cmd('swap_start')
    def finish(self):
        for _ in range(1500):
            self.s.tick(.05)
            if self.s.status in ('completed','held'):return
        self.fail('JOB did not terminate')
    def test_call_returns_to_caller_and_repeats_label_loop(self):
        jobs={'PICK-A1.jbi':'ADD I000 1\nRET\nEND'}
        root='SET I000 0\n*LOOP\nCALL JOB: PICK-A1\nJUMP *LOOP IF I000<3\nDOUT OT#(1) ON\nEND'
        vm=JobProgram(self.s.model,root,self.s.q,[],loader=jobs.__getitem__)
        self.assertEqual(self.s.io['integers'][0],0);self.run_vm(vm);seen=set()
        for _ in range(200):
            self.s.tick(.05);seen.add(self.s.snapshot()['code']['job'])
            if self.s.status=='completed':break
        self.assertEqual(self.s.status,'completed');self.assertEqual(self.s.io['integers'][0],3)
        self.assertTrue(self.s.io['outputs'][0]);self.assertIn('PICK-A1.jbi',seen)
    def test_nested_if_elseif_else_uses_only_live_branch(self):
        for level,expected in ((0,30),(1,10),(2,20)):
            self.setUp();self.s.io['bytes'][0]=level
            self.check('IF ( B000=1 ) THEN\nSET I000 10\nELSEIF ( B000=2 ) THEN\nIF IN#(1)=OFF THEN\nSET I000 20\nENDIF\nELSE\nSET I000 30\nENDIF\nEND')
            self.cmd('swap_start');self.finish();self.assertEqual(self.s.io['integers'][0],expected)
    def test_din_pause_and_integer_arithmetic_do_not_execute_during_check(self):
        self.s.io['inputs'][5]=True
        self.check('DIN B016 IN#(6)\nSET I000 4\nMUL I000 3\nSUB I000 B016\nPAUSE IF B016=1\nDIV I000 2\nEND')
        self.assertEqual(self.s.io['bytes'][16],0);self.cmd('swap_start');self.finish()
        self.assertEqual(self.s.status,'held');self.assertEqual(self.s.io['integers'][0],11)
        self.cmd('swap_start');self.finish();self.assertEqual(self.s.io['integers'][0],5)
    def test_pulse_duration_independent_of_override_hold_and_stop_switches_off(self):
        self.check('PULSE OT#(2) T=0.5\nEND');self.cmd('speed',value=100);self.cmd('swap_start');self.s.tick(.1)
        self.assertTrue(self.s.io['outputs'][1]);self.cmd('hold')
        for _ in range(10):self.s.tick(.1)
        self.assertTrue(self.s.io['outputs'][1]);self.cmd('swap_start')
        for _ in range(3):self.s.tick(.1)
        self.assertTrue(self.s.io['outputs'][1]);self.cmd('stop');self.assertFalse(self.s.io['outputs'][1])
    def test_errors_name_job_line_and_reject_missing_calls_points_and_cycles(self):
        for source in ('CALL JOB:MISSING\nEND','JUMP *MISSING\nEND','IF I000=1 THEN\nNOP\nEND','MOVJ P009 VJ=20\nEND','MOVL HOME V=30 PL=1\nEND'):
            with self.subTest(source=source),self.assertRaises(ValueError):JobProgram(self.s.model,source,self.s.q,[],loader={}. __getitem__)
        with self.assertRaisesRegex(ValueError,'SUB.jbi.*Dòng 1'):
            JobProgram(self.s.model,'CALL JOB:SUB\nEND',self.s.q,[],loader={'SUB.jbi':'MOVJ P008 VJ=20\nEND'}.__getitem__)
        with self.assertRaisesRegex(ValueError,'đệ quy'):
            JobProgram(self.s.model,'CALL JOB:SUB\nEND',self.s.q,[],loader={'SUB.jbi':'CALL JOB:MAIN\nEND'}.__getitem__)
    def test_preflight_checks_both_conditional_motion_routes_without_io(self):
        checked=[]
        def guard(a,b,p):
            checked.append(tuple(b))
            if b[0]<0:raise ValueError('test obstacle')
        with self.assertRaisesRegex(ValueError,'Dòng 4'):
            JobProgram(self.s.model,'IF IN#(1)=ON THEN\nMOVJ J=5,0,0,0,0,0 VJ=20\nELSE\nMOVJ J=-5,0,0,0,0,0 VJ=20\nENDIF\nEND',self.s.q,[],validator=guard)
        self.assertTrue(checked)
    def test_held_fwd_bwd_release_resume_no_outputs_without_interlock(self):
        self.check('DOUT OT#(1) ON\nMOVJ J=10,0,0,0,0,0 VJ=100\nMOVJ J=20,0,0,0,0,0 VJ=100\nEND')
        self.cmd('pendant_mode',value='teach');self.cmd('pendant_ready',enabled=True);self.cmd('pendant_enable',enabled=True)
        self.cmd('pendant_seek',enabled=True,direction=1,line=1)
        for _ in range(5):self.s.tick(.05)
        self.cmd('pendant_seek',enabled=False);q=self.s.q.copy()
        for _ in range(10):self.s.tick(.05)
        self.assertEqual(q,self.s.q);self.assertFalse(self.s.io['outputs'][0]);self.assertLess(math.degrees(q[0]),10)
        self.cmd('pendant_seek',enabled=True,direction=1,line=2)
        for _ in range(200):
            self.s.tick(.05)
            if not self.s.pendant.seeking:break
        self.assertAlmostEqual(math.degrees(self.s.q[0]),10);self.assertEqual(self.s.pendant.job_cursor['line'],3)
        self.cmd('pendant_seek',enabled=True,direction=1,line=3)
        for _ in range(200):
            self.s.tick(.05)
            if not self.s.pendant.seeking:break
        self.assertAlmostEqual(math.degrees(self.s.q[0]),20)
        self.cmd('pendant_seek',enabled=True,direction=-1,line=3)
        for _ in range(200):
            self.s.tick(.05)
            if not self.s.pendant.seeking:break
        self.assertAlmostEqual(math.degrees(self.s.q[0]),10);self.assertFalse(self.s.io['outputs'][0])
    def test_interlock_fwd_resolves_sequential_data_at_runtime(self):
        self.check('SET I000 2\nADD I000 3\nDOUT OT#(1) ON\nMOVJ J=1,0,0,0,0,0 VJ=100\nEND')
        self.cmd('pendant_mode',value='teach');self.cmd('pendant_ready',enabled=True);self.cmd('pendant_enable',enabled=True);self.cmd('pendant_interlock',enabled=True)
        self.cmd('pendant_seek',enabled=True,direction=1,line=1)
        for _ in range(100):
            self.s.tick(.05)
            if not self.s.pendant.seeking:break
        self.assertEqual(self.s.io['integers'][0],5);self.assertTrue(self.s.io['outputs'][0])
    def test_data_error_holds_at_exact_line_without_mutation(self):
        self.check('SET I000 2\nDIV I000 0\nEND');self.cmd('swap_start');self.finish()
        self.assertEqual(self.s.status,'held');self.assertEqual(self.s.io['integers'][0],2)
        self.assertIn('Dòng 2',self.s.code_vm.error)

if __name__=='__main__':unittest.main()
