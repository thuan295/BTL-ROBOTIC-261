"""Kiểm chứng compiler JOB, chạy R1/R2, bước đơn và khóa khi gặp lỗi."""
import unittest
from robotics.core.model import RobotModel
from robotics.cell.station import SwapStation
from robotics.inform.robot_program import compile_job

SOURCE = "NOP\nMOVJ J=10,0,0,0,0,0 VJ=20\nTIMER T=0.2\nMOVJ HOME VJ=20\nEND"


class ProgramTests(unittest.TestCase):
    def test_rejects_unsupported_missing_point_and_limits(self):
        model = RobotModel()
        for text in ['JUMP *LOOP\nEND', 'MOVJ P009 VJ=20\nEND', 'MOVJ J=999,0,0,0,0,0 VJ=20\nEND', 'NOP', 'END\nNOP']:
            with self.assertRaises(ValueError): compile_job(model,text,model.home,[])

    def test_runs_both_robots_and_highlights_lines(self):
        for robot in ('R1','R2'):
            s=SwapStation(RobotModel(), check_collisions=False)
            s.command({'command':'program_mode','value':'code'})
            s.command({'command':'code_check','robot':robot,'source':SOURCE})
            s.command({'command':'servo','enabled':True})
            s.command({'command':'swap_step'})
            engine=s if robot=='R1' else s.r2
            for _ in range(10): s.tick(.15)
            self.assertEqual(engine.status,'held')
            s.command({'command':'swap_start'})
            seen=set()
            for _ in range(500):
                s.tick(.15)
                line=s.snapshot()['code']['line']
                if line: seen.add(line)
                if engine.status=='completed': break
            self.assertEqual(engine.status,'completed')
            self.assertIn(2,seen)
            self.assertIn(4,seen)
            self.assertEqual(engine.q,engine.model.home)

    def test_failed_check_invalidates_and_estop_blocks(self):
        s=SwapStation(RobotModel(), check_collisions=False)
        s.command({'command':'program_mode','value':'code'})
        s.command({'command':'code_check','robot':'R2','source':SOURCE})
        with self.assertRaises(ValueError): s.command({'command':'code_check','robot':'R2','source':'BAD\nEND'})
        self.assertFalse(s.code_checked)
        s.command({'command':'servo','enabled':True})
        with self.assertRaises(ValueError): s.command({'command':'swap_start'})
        s.command({'command':'code_check','robot':'R2','source':SOURCE})
        s.command({'command':'swap_start'})
        s.command({'command':'estop'})
        q=s.r2.q.copy()
        s.tick(.15)
        self.assertEqual(q,s.r2.q)
        self.assertFalse(s.servo)

    def test_file_path_cannot_escape_program_folder(self):
        s=SwapStation(RobotModel(), check_collisions=False)
        for name in ('../BAD.jbi','x.py','C:\\BAD.jbi'):
            with self.assertRaises(ValueError): s.command({'command':'code_save','filename':name,'source':SOURCE})


class ProgramFixTests(unittest.TestCase):
    """v4.3: TIMER/NOP kinds, MOVL V range, all errors listed, shipped JOBs parse."""
    def test_timer_and_nop_are_not_motion_and_do_not_scale(self):
        from robotics.core.simulation import Simulation
        model=RobotModel()
        steps,program,_=compile_job(model,'NOP\nTIMER T=1\nEND',model.home,[])
        self.assertEqual([s['kind'] for s in steps],['NOP','TIMER'])
        e=Simulation(model);e.servo=True;e.settings['speed']=10
        e.steps.extend(steps[1:]);e.status='running'
        t=0.
        while e.steps or e.active:
            e.tick(.05);t+=.05
            if t>5:break
        self.assertAlmostEqual(t,1.,delta=.11)

    def test_movl_speed_range_follows_config(self):
        model=RobotModel()
        vmax=model.motion_limits.movl*1000
        with self.assertRaisesRegex(ValueError,'V: 1'):
            compile_job(model,f'MOVJ J=0,10,0,0,0,0 VJ=20\nMOVL J=0,0,0,0,0,0 V={vmax+1:g}\nEND',model.home,[])

    def test_job_check_lists_every_error_with_line(self):
        from robotics.inform.jobs import JobProgram
        model=RobotModel()
        source='FOO\nMOVJ P1 VJ=20\nWAIT T=99\nBAR\nEND'
        with self.assertRaises(ValueError) as ctx:
            JobProgram(model,source,model.home,[],parse_only=True)
        text=str(ctx.exception)
        for line in (1,2,3,4):self.assertIn(f'Dòng {line}:',text)

    def test_shipped_jobs_parse(self):
        from pathlib import Path
        from robotics.inform.jobs import JobProgram, FOLDER
        model=RobotModel()
        for path in sorted(Path(FOLDER).glob('*.jbi')):
            with self.subTest(job=path.name):
                JobProgram(model,path.read_text(encoding='utf-8'),model.home,[],name=path.name,parse_only=True)
