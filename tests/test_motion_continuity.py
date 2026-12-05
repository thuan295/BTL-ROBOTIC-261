"""Numerical regression checks against physical-time velocity/acceleration."""
import math
import unittest
from robotics.core import timing
from robotics.core.model import RobotModel
from robotics.core.simulation import Simulation


class MotionContinuityTests(unittest.TestCase):
    def test_corner_has_zero_velocity_and_acceleration_on_both_sides(self):
        path=[[0.]*6,[1.,0,0,0,0,0],[1.,1.,0,0,0,0]]
        step={'from':path[0],'q':path[-1],'samples':path,'kind':'MOVL'}
        timing.prepare(step,path[0])
        corner=step['timing_segments'][1]['start'];h=1e-4
        def q(t):return timing.sample(step,t/step['duration'])[0]
        center=q(corner)
        for sign in (-1,1):
            one,two=q(corner+sign*h),q(corner+sign*2*h)
            self.assertLess(max(abs(b-a)/h for a,b in zip(center,one)),1e-5)
            self.assertLess(max(abs(c-2*b+a)/h**2 for a,b,c in zip(center,one,two)),.01)
        for k in range(1001):
            point,coordinate=timing.sample(step,k/1000)
            if coordinate<1:self.assertAlmostEqual(point[1],0.,places=10)
            else:self.assertAlmostEqual(point[0],1.,places=10)

    def test_curved_ik_join_keeps_nonzero_velocity_and_continuous_acceleration(self):
        path=[[0.]*6,[.05,.03,0,0,0,0],[.12,.1,0,0,0,0],[.18,.16,0,0,0,0]]
        step={'from':path[0],'q':path[-1],'samples':path,'kind':'MOVL'}
        timing.prepare(step,path[0]);previous=None
        # Velocity, acceleration with the live-override reserve and TCP speed.
        self.assertLessEqual(timing.certified(step),1+1e-8)
        for seg in step['timing_segments']:
            c,dt=seg['control'],seg['duration']
            v,a=timing.bounds(c,dt)
            for actual,cap in zip(v,timing.PLAY_JOINT):self.assertLessEqual(actual,cap+1e-8)
            for actual,velocity,cap in zip(a,v,timing.PLAY_ACCEL):self.assertLessEqual(actual+timing.RDOT_MAX*velocity,cap+1e-8)
            start_v=[5*(b-a)/dt for a,b in zip(c[0],c[1])]
            if previous:
                self.assertGreater(math.dist(start_v,[0.]*6),.001)
                self.assertLess(math.dist(start_v,previous),1e-9)
            previous=[5*(b-a)/dt for a,b in zip(c[-2],c[-1])]
            for i in range(6):
                self.assertAlmostEqual(20*(c[2][i]-2*c[1][i]+c[0][i])/dt**2,0.,places=9)
                self.assertAlmostEqual(20*(c[-1][i]-2*c[-2][i]+c[-3][i])/dt**2,0.,places=9)

    def test_preflight_and_changed_context_check_actual_curve_not_old_chord(self):
        from robotics.cell.station import SwapStation
        from unittest.mock import patch
        s=SwapStation(RobotModel());w=s.collision_world;q=s.q.copy()
        path=[q,[x+(.03 if i==0 else .01 if i==1 else 0) for i,x in enumerate(q)],
              [x+(.06 if i==0 else .03 if i==1 else 0) for i,x in enumerate(q)]]
        step={'from':q,'q':path[-1],'samples':path,'kind':'MOVL','last_q':q,'last_coordinate':0.}
        timing.prepare(step,q)
        c=step['timing_curves'][0];middle=timing.bezier(c,.5)
        self.assertGreater(math.dist(middle,[(a+b)/2 for a,b in zip(c[0],c[-1])]),1e-5)
        obstacle={'message':'curve obstacle'}
        def at(robot,pose,obs=None,*context):return obstacle if math.dist(pose,middle)<1e-9 else None
        with patch.object(w,'at',side_effect=at):
            with self.assertRaisesRegex(ValueError,'curve obstacle'):
                w.certify('R1',q,path[-1],path,step['timing_curves'])
            self.assertEqual(w.guarded_step('R1',step,q,path[-1],2.),obstacle)

    def test_speed_100_and_repeated_live_override_stay_inside_joint_limits(self):
        e=Simulation(RobotModel());e.servo=True;e.settings['speed']=100
        e.queue_motion([2.,0,0,0,0,0],'MOVJ');e.status='running'
        dt=.001;last=e.q[0];velocity=0.;peak_v=peak_a=0.
        for k in range(14000):
            if k in (500,1200,1800,2600,4500):e.settings['speed']=10 if k in (500,1800,4500) else 100
            e.tick(dt);v=(e.q[0]-last)/dt
            peak_v=max(peak_v,abs(v));peak_a=max(peak_a,abs(v-velocity)/dt)
            last=e.q[0];velocity=v
        self.assertLessEqual(peak_v,timing.PLAY_JOINT[0]+1e-5)
        self.assertLessEqual(peak_a,timing.PLAY_ACCEL[0]+.01)

    def test_override_time_integral_is_tick_size_independent(self):
        from types import SimpleNamespace
        def run(dt):
            e=SimpleNamespace(settings={'speed':100},override_input=.1,override_rate=.1)
            return sum(timing.override_increment(e,dt) for _ in range(round(2/dt))),e.override_rate
        a,b=run(.001),run(.1)
        self.assertAlmostEqual(a[0],b[0],places=10)
        self.assertAlmostEqual(a[1],b[1],places=10)


if __name__=='__main__':unittest.main()
