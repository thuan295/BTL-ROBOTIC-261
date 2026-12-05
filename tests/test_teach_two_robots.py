import math
import unittest
from robotics.core.model import RobotModel
from robotics.cell.station import SwapStation
from robotics.core import coordinates


class TeachTests(unittest.TestCase):
    def setUp(self):
        # Controller unit tests; physical sweeps have separate integration tests.
        self.s=SwapStation(RobotModel(),check_collisions=False)
        self.cmd('pendant_mode',value='teach')

    def cmd(self,command,**kwargs):self.s.command({'command':command,**kwargs})
    def enable(self):
        self.cmd('pendant_ready',enabled=True)
        self.cmd('pendant_enable',enabled=True)

    def test_enable_release_keeps_ready_and_stops_at_current_pose(self):
        with self.assertRaises(ValueError):self.cmd('pendant_jog',axes=[{'axis':0,'sign':1}])
        self.enable();self.cmd('pendant_jog',axes=[{'axis':0,'sign':1}]);self.s.tick(.05)
        q=self.s.q.copy();self.assertGreater(q[0],0)
        self.cmd('pendant_release');self.s.tick(.15)
        self.assertEqual(self.s.q,q);self.assertFalse(self.s.servo);self.assertTrue(self.s.pendant.ready)

    def test_watchdog_stops_before_next_motion(self):
        self.enable();self.cmd('pendant_jog',axes=[{'axis':0,'sign':1}])
        self.s.pendant.heartbeat-=1
        q=self.s.q.copy();self.s.tick(.15)
        self.assertEqual(q,self.s.q);self.assertFalse(self.s.servo);self.assertFalse(self.s.pendant.enable)

    def test_inch_is_one_increment_for_each_press(self):
        self.enable();self.cmd('pendant_setup',inch=True)
        self.cmd('pendant_jog',axes=[{'axis':0,'sign':1}])
        q=self.s.q.copy()
        for _ in range(10):self.s.tick(.05)
        self.assertAlmostEqual(math.degrees(q[0]),.1);self.assertEqual(q,self.s.q)

    def test_interlock_is_modifier_and_high_is_temporary(self):
        self.enable();self.cmd('pendant_interlock',enabled=True)
        self.cmd('pendant_jog',axes=[{'axis':0,'sign':1}]);self.s.tick(.05)
        first=self.s.q[0]
        self.cmd('pendant_high',enabled=True)
        before=coordinates.tool_frame(self.s.model,self.s.q,self.s.tool);start=self.s.q[0];self.s.tick(.05)
        after=coordinates.tool_frame(self.s.model,self.s.q,self.s.tool)
        # HIGH SPEED is faster than MED but TEACH keeps the TCP <= 250 mm/s.
        self.assertGreater(self.s.q[0]-start,first*1.5)
        speed=math.dist([r[3] for r in before[:3]],[r[3] for r in after[:3]])/.05
        self.assertLessEqual(speed,.250+1e-6)
        self.cmd('pendant_high',enabled=False);self.assertFalse(self.s.pendant.high)
        self.cmd('pendant_release');self.assertFalse(self.s.pendant.interlock)

    def test_base_rotation_preserves_tcp_position_user_x_follows_user_rotation(self):
        self.enable();self.cmd('pendant_setup',frame='BASE',inch=True)
        before=coordinates.base_pose(self.s.model,self.s.q)
        self.cmd('pendant_jog',axes=[{'axis':5,'sign':1}])
        after=coordinates.base_pose(self.s.model,self.s.q)
        for a,b in zip(before[:3],after[:3]):self.assertAlmostEqual(a,b,places=5)
        self.cmd('pendant_setup',frame='USER',user=[100,200,300,0,0,90])
        before=coordinates.base_pose(self.s.model,self.s.q)
        self.cmd('pendant_jog',axes=[{'axis':0,'sign':1}])
        after=coordinates.base_pose(self.s.model,self.s.q)
        self.assertAlmostEqual(after[0],before[0],places=4)
        self.assertAlmostEqual(after[1]-before[1],.2,places=4)

    def test_points_are_independent_and_update_preserves_metadata(self):
        self.cmd('manual_teach',name='R1 point')
        self.cmd('pendant_select',robot='R2');self.cmd('manual_teach',name='R2 point')
        self.assertEqual(self.s.positions[0]['name'],'R1 point')
        self.cmd('manual_update_point',id=0,space='joint',values=[0,-10,20,0,10,0])
        point=self.s.r2.positions[0]
        self.assertEqual(point['joints'],[0,-10,20,0,10,0])
        self.assertEqual(point['form'],coordinates.posture(self.s.model,list(map(math.radians,point['joints']))))
        self.assertEqual(point['tool'],1)
        self.cmd('manual_delete_point',id=0);self.assertEqual(self.s.r2.positions,[])

    def test_test_start_requires_three_held_controls_and_release_holds(self):
        self.cmd('program_mode',value='code')
        self.cmd('code_check',robot='R2',source='MOVJ J=-80,0,0,0,0,0 VJ=20\nEND')
        self.enable()
        with self.assertRaises(ValueError):self.cmd('pendant_test',enabled=True)
        self.cmd('pendant_interlock',enabled=True);self.cmd('pendant_test',enabled=True)
        self.s.tick(.15);q=self.s.r2.q.copy()
        self.cmd('pendant_test',enabled=False);self.s.tick(.15)
        self.assertEqual(self.s.r2.q,q);self.assertEqual(self.s.r2.status,'held')
        self.cmd('pendant_test',enabled=True);self.s.tick(.15)
        self.assertNotEqual(self.s.r2.q,q)

    def test_remote_commands_use_explicit_remote_entry(self):
        self.cmd('pendant_mode',value='remote')
        with self.assertRaises(ValueError):self.cmd('servo',enabled=True)
        self.s.pendant.remote({'command':'servo','enabled':True})
        self.assertTrue(self.s.servo)
        self.cmd('pendant_mode',value='play');self.assertFalse(self.s.servo)

    def test_program_collision_latches_servo_off_until_reset(self):
        self.cmd('program_mode',value='code')
        self.cmd('code_check',robot='R2',source='MOVJ J=-80,0,0,0,0,0 VJ=20\nEND')
        self.enable();self.cmd('pendant_interlock',enabled=True)
        self.cmd('pendant_test',enabled=True)
        q=self.s.r2.q.copy()
        self.s.r2.motion_guard=lambda *_:{'message':'vật cản mới','robot':'R2','part':'tay','obstacle':'vật cản'}
        self.s.tick(.15)
        self.assertEqual(q,self.s.r2.q)
        self.assertTrue(self.s.collision_alarm)
        self.assertFalse(self.s.servo);self.assertFalse(self.s.r2.servo)
        with self.assertRaises(ValueError):self.cmd('pendant_ready',enabled=True)
        self.cmd('reset');self.assertFalse(self.s.collision_alarm)
        self.assertFalse(self.s.servo)

    def test_estop_keeps_carried_pack_ownership_and_both_poses(self):
        self.s.carry='old';self.s.old_at='r2'
        poses=self.s.q.copy(),self.s.r2.q.copy()
        self.cmd('estop');self.s.tick(.15)
        self.assertEqual(poses,(self.s.q,self.s.r2.q))
        self.assertEqual((self.s.old_at,self.s.carry),('r2','old'))
        self.assertFalse(self.s.servo);self.assertFalse(self.s.r2.servo)
        self.cmd('reset');self.assertEqual(self.s.carry,'old')

    def test_late_key_messages_cannot_reenable_after_release(self):
        self.cmd('pendant_ready',enabled=True)
        self.cmd('pendant_enable',enabled=True,seq=10)
        self.cmd('pendant_release',seq=12)
        self.cmd('pendant_enable',enabled=True,seq=10)
        self.cmd('pendant_jog',axes=[{'axis':0,'sign':1}],seq=11)
        q=self.s.q.copy();self.s.tick(.15)
        self.assertEqual(q,self.s.q);self.assertFalse(self.s.servo)

    def test_manual_motion_invalidates_checked_job_and_held_job_requires_stop(self):
        self.cmd('program_mode',value='code')
        self.cmd('code_check',robot='R2',source='MOVJ J=-80,0,0,0,0,0 VJ=20\nEND')
        self.enable();self.cmd('pendant_jog',axes=[{'axis':0,'sign':1}])
        self.assertFalse(self.s.code_checked);self.assertFalse(self.s.r2.steps)
        self.cmd('pendant_jog',axes=[])
        self.cmd('code_check',robot='R2',source='MOVJ J=-80,0,0,0,0,0 VJ=20\nEND')
        self.cmd('pendant_interlock',enabled=True);self.cmd('pendant_test',enabled=True)
        self.s.tick(.15);self.cmd('pendant_test',enabled=False)
        with self.assertRaises(ValueError):self.cmd('pendant_jog',axes=[{'axis':0,'sign':1}])

    def test_mode_change_stops_the_job_and_requires_ready_again(self):
        self.cmd('program_mode',value='code')
        self.cmd('code_check',robot='R2',source='MOVJ J=-80,0,0,0,0,0 VJ=20\nEND')
        self.enable();self.cmd('pendant_interlock',enabled=True);self.cmd('pendant_test',enabled=True)
        self.s.tick(.15);q=self.s.r2.q.copy()
        self.cmd('pendant_mode',value='play');self.s.tick(.15)
        self.assertEqual(q,self.s.r2.q)
        self.assertFalse(self.s.r2.active);self.assertFalse(self.s.r2.steps)
        self.assertFalse(self.s.code_checked);self.assertFalse(self.s.servo)

    def test_manual_movl_respects_selected_linear_speed(self):
        self.enable()
        pose=coordinates.base_pose(self.s.model,self.s.q)
        pose[0]+=50
        self.cmd('manual_cartesian',space='cartesian',values=pose,motion='MOVL')
        previous=coordinates.base_pose(self.s.model,self.s.q)
        for _ in range(120):
            self.s.tick(.05)
            current=coordinates.base_pose(self.s.model,self.s.q)
            self.assertLessEqual(math.dist(previous[:3],current[:3]),2.1)  # MED 40 mm/s × 0.05 s
            previous=current
            if not self.s.pendant.manual:break
        self.assertLess(math.dist(previous[:3],pose[:3]),.01)

    def test_tool_zero_movl_keeps_flange_tcp_on_its_taught_line(self):
        from robotics.pendant.pendant import tool_linear_path
        self.s.q=list(map(math.radians,[10,-20,30,20,30,-30]));self.s.tool=0
        pose=coordinates.base_pose(self.s.model,self.s.q,0);pose[3]+=5
        target=self.s.pendant.target({'space':'cartesian','values':pose})
        samples=tool_linear_path(self.s.model,self.s.q,target,0)
        origin=coordinates.base_pose(self.s.model,self.s.q,0)[:3]
        for q in samples:self.assertLess(math.dist(origin,coordinates.base_pose(self.s.model,q,0)[:3]),1e-6)


if __name__=='__main__':unittest.main()


class TeachLimitTests(unittest.TestCase):
    """v4.3 pendant fixes checked against TN p.6-7 (speed levels, held keys)."""
    def setUp(self):
        self.s=SwapStation(RobotModel(),check_collisions=False)
        self.cmd('pendant_mode',value='teach')
        self.cmd('pendant_ready',enabled=True);self.cmd('pendant_enable',enabled=True)

    def cmd(self,command,**kwargs):self.s.command({'command':command,**kwargs})

    def test_jog_distance_does_not_depend_on_poll_rate(self):
        self.cmd('pendant_jog',axes=[{'axis':0,'sign':1}])
        q0=self.s.q[0]
        for _ in range(3):
            self.s.pendant.heartbeat+=1e9;self.s.tick(.12)
        fast=self.s.q[0]-q0
        self.s.q[0]=q0
        for _ in range(9):
            self.s.pendant.heartbeat+=1e9;self.s.tick(.04)
        slow=self.s.q[0]-q0
        self.assertAlmostEqual(fast,slow,places=9)
        self.assertAlmostEqual(math.degrees(fast),.36*10,places=6)

    def test_every_jog_level_keeps_tcp_under_teach_limit(self):
        for setup in ({'inch':False,'speed':0},{'speed':1},{'speed':2}):
            self.cmd('pendant_jog',axes=[]);self.cmd('pendant_setup',**setup)
            for axis in range(3):
                self.cmd('pendant_jog',axes=[{'axis':axis,'sign':1}])
                a=coordinates.tool_frame(self.s.model,self.s.q,self.s.tool)
                self.s.pendant.heartbeat+=1e9;self.s.tick(.05)
                b=coordinates.tool_frame(self.s.model,self.s.q,self.s.tool)
                self.assertLessEqual(math.dist([r[3] for r in a[:3]],[r[3] for r in b[:3]])/.05,.25+1e-6)
                self.cmd('pendant_jog',axes=[])

    def test_levels_follow_fast_slow_sequence(self):
        p=self.s.pendant
        self.cmd('pendant_setup',inch=True);self.assertEqual(p.snapshot()['level'],'INCH')
        for speed,name in ((0,'LOW'),(1,'MED'),(2,'HIGH')):
            self.cmd('pendant_setup',inch=False,speed=speed);self.assertEqual(p.snapshot()['level'],name)
        self.cmd('pendant_high',enabled=True);self.assertEqual(p.snapshot()['level'],'HIGH SPEED')

    def test_release_in_play_does_not_hold_and_estop_clears_cursor(self):
        self.cmd('pendant_mode',value='play')
        self.s.swap_status='running'
        self.cmd('pendant_release')
        self.assertEqual(self.s.swap_status,'running')
        self.s.swap_status='ready'
        self.s.pendant.job_cursor={'filename':'MAIN.jbi','line':3}
        self.cmd('estop')
        self.assertIsNone(self.s.pendant.job_cursor)
