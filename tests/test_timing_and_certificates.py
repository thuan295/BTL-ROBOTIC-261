import copy
import math
import time
import unittest
from unittest.mock import patch
from robotics.core.model import RobotModel
from robotics.cell.station import SwapStation
from robotics.core.simulation import Simulation
from robotics.cell.collision import Box,cell_obstacles
from robotics.core import timing

class TimingTests(unittest.TestCase):
    def test_nonuniform_ik_path_keeps_joint_speed_cap_without_whole_segment_penalty(self):
        start=[0.]*6;path=[[x,0.,0.,0.,0.,0.] for x in (0,.01,.02,.03,.5,.51,.52)]
        step={'q':path[-1],'samples':path,'kind':'MOVL','duration':None,'from':start}
        timing.prepare(step,start)
        self.assertLess(step['duration'],2.)
        previous=start
        for k in range(1,1001):
            q,_=timing.sample(step,k/1000)
            self.assertLessEqual(abs(q[0]-previous[0])/(step['duration']/1000),timing.PLAY_JOINT[0]+1e-5);previous=q
        self.assertEqual(previous,path[-1])
    def test_retiming_active_high_speed_keeps_current_position(self):
        start=[0.]*6;path=[[x,0.,0.,0.,0.,0.] for x in (0,.01,.5,.6)]
        step={'q':path[-1],'samples':path,'kind':'MOVL','from':start}
        timing.prepare(step,start);step['time']=step['duration']*.4
        q,coordinate=timing.sample(step,.4);step['last_coordinate']=coordinate
        timing.change_active(step,start,RobotModel(),1,joint=(.1,)*6)
        after,_=timing.sample(step,step['time']/step['duration'])
        self.assertLess(math.dist(q,after),1e-9)
    def test_speed_change_is_live_and_timers_do_not_scale(self):
        e=Simulation(RobotModel());e.servo=True;e.settings['speed']=25
        e.queue_motion([.8,0,0,0,0,0],'motion');e.status='running';e.tick(.1)
        q=e.q.copy();before=e.active['time'];e.settings['speed']=50;e.tick(.1)
        self.assertGreater(e.active['time']-before,.025);self.assertLess(e.active['time']-before,.05);self.assertGreater(e.q[0],q[0])
        e.clear_motion();e.queue_motion(e.q,'TIMER',duration=1,kind='TIMER');e.settings['speed']=100
        for _ in range(9):e.tick(.1)
        self.assertIsNotNone(e.active);e.tick(.11);self.assertIsNone(e.active)

class CertificateTests(unittest.TestCase):
    def setUp(self):
        self.s=SwapStation(RobotModel());self.w=self.s.collision_world
        q=self.s.q.copy();end=q.copy();end[0]+=.002
        self.step={'from':q,'q':end,'samples':[q,end],'last_q':q,'last_coordinate':0.}
        self.step['certificate']=self.w.certify('R1',q,end,[q,end])
    def test_same_exact_path_reuses_sweep_but_checks_live_endpoint(self):
        with patch.object(self.w,'sweep',wraps=self.w.sweep) as swept,patch.object(self.w,'at',wraps=self.w.at) as endpoint:
            self.assertIsNone(self.w.guarded_step('R1',self.step,self.step['from'],self.step['q'],1.))
            self.assertEqual(swept.call_count,0);self.assertEqual(endpoint.call_count,1)
    def test_changed_obstacle_other_robot_or_path_invalidates_certificate(self):
        issue={'message':'new obstacle'}
        obs=cell_obstacles(self.s)+[Box.at('added',(.1,.1,.1),(4,4,4))]
        with patch('robotics.cell.collision.cell_obstacles',return_value=obs),patch.object(self.w,'sweep',return_value=issue) as swept:
            self.assertEqual(self.w.guarded_step('R1',self.step,self.step['from'],self.step['q'],1.),issue);self.assertGreater(swept.call_count,0)
        self.s.r2.q[0]+=.01
        with patch.object(self.w,'sweep',return_value=issue):self.assertEqual(self.w.guarded_step('R1',self.step,self.step['from'],self.step['q'],1.),issue)
        self.s.r2.q[0]-=.01;self.step['samples'][1][1]+=.01
        with patch.object(self.w,'sweep',return_value=issue):self.assertEqual(self.w.guarded_step('R1',self.step,self.step['from'],self.step['q'],1.),issue)
    def test_ik_samples_crossed_within_one_tick_all_receive_fallback_sweeps(self):
        q=self.step['from'];path=[[v+(k*.001 if i==0 else 0) for i,v in enumerate(q)] for k in range(4)]
        self.step.update(samples=path,q=path[-1],certificate=None)
        with patch.object(self.w,'sweep',return_value=None) as swept:
            self.w.guarded_step('R1',self.step,q,path[-1],3.)
            self.assertEqual(swept.call_count,4) # three intervals + final endpoint, no shortcut chord
    def test_pose_changed_before_activation_cannot_reuse_sample_certificate(self):
        changed=self.step['from'].copy();changed[0]+=.01;self.step['from']=changed;self.step['last_q']=changed
        with patch.object(self.w,'sweep',return_value={'message':'blocked'}) as swept:
            self.assertIsNotNone(self.w.guarded_step('R1',self.step,changed,self.step['q'],1.));self.assertGreater(swept.call_count,0)

if __name__=='__main__':unittest.main()
