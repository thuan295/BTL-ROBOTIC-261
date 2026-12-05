"""Default production collision policy; legacy FSM unit tests isolate sequencing."""
import copy
import math
import unittest
from unittest.mock import patch

from robotics.core import coordinates
from robotics.cell.collision import Box, CollisionWorld, boxes_overlap, capsule_box, Capsule, point, robot_volumes
from robotics.core.kinematics import forward, from_pose, multiply, to_pose
from robotics.core.model import RobotModel
from robotics.cell.station import SwapStation


class GeometryTests(unittest.TestCase):
    def setUp(self):
        self.s = SwapStation(RobotModel())
        self.w = self.s.collision_world

    def test_default_parking_clear_and_not_work_home(self):
        self.assertNotEqual(self.s.q,self.s.model.home)
        for robot,q in [('R1',self.s.q),('R2',self.s.r2.q)]:
            self.assertIsNone(self.w.at(robot,q))
        self.assertTrue(self.s.snapshot()['geometry_checked'])

    def test_checked_prepare_preserves_pose_and_waits_for_start(self):
        before=(self.s.q.copy(),self.s.r2.q.copy(),self.s.old_at,self.s.lift)
        self.s.prepare_swap()
        self.assertEqual(before,(self.s.q,self.s.r2.q,self.s.old_at,self.s.lift))
        self.assertTrue(self.s.plans)
        self.assertEqual(self.s.swap_status,'ready')

    def test_sweep_finds_thin_obstacle_between_clear_endpoints(self):
        self.s.factory=False
        q0=[math.radians(-20),0,0,0,0,0]
        q1=[math.radians(20),0,0,0,0,0]
        z=forward(self.s.model,[0]*6)[2][2][3]
        obs=[Box.at('tấm mỏng 2 mm',(.02,.002,.02),(.45,0,z))]
        self.assertIsNone(self.w.at('R1',q0,obs))
        self.assertIsNone(self.w.at('R1',q1,obs))
        issue=self.w.sweep('R1',q0,q1,obs)
        self.assertIsNotNone(issue)
        self.assertEqual(issue['obstacle'],'tấm mỏng 2 mm')
        self.assertGreater(issue['fraction'],0)
        self.assertLess(issue['fraction'],1)

    def test_rotated_box_uses_orientation(self):
        a=Box.at('a',(.4,.01,.1),(0,0,.3),yaw=45)
        b=Box.at('b',(.01,.01,.01),(.14,.14,.3))
        c=Box.at('c',(.01,.01,.01),(.14,-.14,.3))
        self.assertTrue(boxes_overlap(a,b))
        self.assertFalse(boxes_overlap(a,c))

    def test_capsule_segment_hits_between_endpoints(self):
        box=Box.at('wall',(.002,.2,.2),(0,0,0))
        self.assertTrue(capsule_box(Capsule('link',[-1,0,0],[1,0,0],.01,0),box))

    def test_held_pack_is_part_of_collision_volume(self):
        self.s.factory=False
        q=self.s.r2.q
        t=robot_volumes(self.s.model,q,self.w.base('R2'),'R2')[3][-1]
        obstacle=Box('pin chạm vật',(.008,.008,.008),multiply(t,from_pose([0,140,40,0,0,0])))
        self.assertIsNone(self.w.at('R2',q,[obstacle]))
        self.s.carry='old'
        issue=self.w.at('R2',q,[obstacle])
        self.assertEqual(issue['part'],'pin đang giữ')

    def test_two_robots_are_checked_against_each_other(self):
        with patch.object(self.w,'base',return_value=from_pose([0,0,0,0,0,0])):
            issue=self.w.at('R1',self.s.q,[])
        self.assertIn('R2',issue['obstacle'])

    def test_live_guard_rejects_obstacle_added_after_preflight(self):
        self.s.command({'command':'station_mode','enabled':False})
        self.s.command({'command':'mode','value':'teach'})
        self.s.command({'command':'pendant_ready','enabled':True})
        self.s.command({'command':'pendant_enable','enabled':True})
        self.s.command({'command':'jog','axis':0,'delta':1})
        before=self.s.q.copy()
        t=forward(self.s.model,before)[2]
        obstacle=Box.at('vật cản mới',(.1,.1,.1),point(t))
        with patch('robotics.cell.collision.cell_obstacles',return_value=[obstacle]):
            self.s.tick(.15)
        self.assertEqual(self.s.q,before)
        self.assertEqual(self.s.status,'held')
        self.assertEqual(self.s.collision['obstacle'],'vật cản mới')

    def test_direct_code_api_cannot_bypass_collision(self):
        self.s.command({'command':'program_mode','value':'code'})
        before=self.s.q.copy()
        with self.assertRaisesRegex(ValueError,'VA CHẠM'):
            self.s.command({'command':'code_check','robot':'R1','source':'MOVJ HOME VJ=20\nEND'})
        self.assertEqual(self.s.q,before)
        self.assertFalse(self.s.code_checked)

    def test_bench_safe_motion_and_tool_selection(self):
        self.s.command({'command':'station_mode','enabled':False})
        self.s.command({'command':'tool_select','robot':'R1','tool':0})
        self.assertEqual(self.s.tool,0)
        self.s.command({'command':'mode','value':'teach'})
        self.s.command({'command':'pendant_ready','enabled':True})
        self.s.command({'command':'pendant_enable','enabled':True})
        self.s.command({'command':'jog','axis':0,'delta':1})
        for _ in range(20):
            self.s.tick(.15)
        self.assertEqual(self.s.status,'completed')
        self.assertIsNone(self.w.at('R1',self.s.q))

    def test_stop_can_leave_collision_and_return_to_safe_cell(self):
        self.s.command({'command':'program_mode','value':'code'})
        with self.assertRaisesRegex(ValueError,'VA CHẠM'):
            self.s.command({'command':'code_check','robot':'R1','source':'MOVJ HOME VJ=20\nEND'})
        self.s.command({'command':'stop'})
        self.s.command({'command':'program_mode','value':'sequence'})
        self.s.command({'command':'station_mode','enabled':False})
        self.assertFalse(self.s.factory)
        self.assertEqual(self.s.q,self.s.model.home)
        self.s.command({'command':'station_mode','enabled':True})
        self.assertTrue(self.s.factory)
        self.assertIsNone(self.w.at('R1',self.s.q))

    def test_clock_alone_cannot_attach_a_remote_pack(self):
        self.s.old_at='lift'
        self.s.stage,self.s.clock,self.s.swap_status=4,3.99,'running'
        self.s.r2.status='running'
        self.s.r2.steps.clear()
        self.s.tick(.02)
        self.assertEqual(self.s.old_at,'lift')
        self.assertIsNone(self.s.carry)
        self.assertEqual(self.s.swap_status,'alarm')
        self.assertIn('tiếp xúc',self.s.collision['message'])


class CoordinateTests(unittest.TestCase):
    def setUp(self):
        self.model=RobotModel()

    def test_base_origin_and_tool_offsets_do_not_change_dh(self):
        q=[0]*6
        old=to_pose(forward(self.model,q)[-1])
        tip=coordinates.base_pose(self.model,q,1)
        flange=coordinates.base_pose(self.model,q,0)
        self.assertAlmostEqual(old[2]-tip[2],320)
        self.assertAlmostEqual(math.dist(tip[:3],flange[:3]),113)
        self.assertEqual(self.model.rows[1]['a_mm'],480)
        self.assertNotEqual(flange[:3],[185,0,125])

    def test_base_tool_target_roundtrip(self):
        q=list(map(math.radians,[20,-30,40,35,30,-50]))
        expected=forward(self.model,q)[-1]
        for tool in (0,1):
            t=coordinates.mount_target(self.model,coordinates.base_pose(self.model,q,tool),tool)
            for a,b in zip(sum(t,[]),sum(expected,[])):
                self.assertAlmostEqual(a,b,places=9)

    def test_form_tool_and_joints_survive_point_restore(self):
        s=SwapStation(self.model,check_collisions=False)
        s.factory=False
        s.tool=0
        s.q=list(map(math.radians,[20,-30,40,100,20,-40]))
        s.command({'command':'teach','name':'FORM TEST'})
        saved=copy.deepcopy(s.positions)
        self.assertEqual(saved[0]['form']['wrist'],'FLIP')
        other=SwapStation(self.model,check_collisions=False)
        other.command({'command':'restore_points','positions':saved})
        self.assertEqual(other.positions,saved)
        saved[0]['form']['wrist']='NOFLIP'
        with self.assertRaisesRegex(ValueError,'FORM'):
            other.command({'command':'restore_points','positions':saved})

    def test_old_points_migrate_without_changing_joints_or_tcp(self):
        s=SwapStation(self.model,check_collisions=False)
        old={'id':3,'name':'legacy','joints':[1,2,3,4,5,6]}
        s.command({'command':'restore_points','positions':[old]})
        restored=s.positions[0]
        for a,b in zip(old['joints'],restored['joints']):
            self.assertAlmostEqual(a,b)
        self.assertEqual(restored['frame'],'BASE')
        self.assertEqual(restored['tool'],1)

    def test_r2_restore_is_independent(self):
        s=SwapStation(self.model)
        s.command({'command':'restore_points','robot':'R2','positions':[{'id':2,'joints':[0]*6}]})
        self.assertEqual(s.positions,[])
        self.assertEqual(s.r2.positions[0]['id'],2)


if __name__=='__main__':
    unittest.main()
