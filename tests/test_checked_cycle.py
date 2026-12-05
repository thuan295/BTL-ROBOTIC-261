"""Run the complete cell with live collision guards, tools and carried packs enabled."""
import unittest
from robotics.core.model import RobotModel
from robotics.cell.station import SwapStation
from robotics.core.timing import PLAY_JOINT


class CheckedCycleTests(unittest.TestCase):
    def test_all_bolt_counts_finish_without_pose_jumps_and_hold_resumes(self):
        for count in (4,6,8):
            with self.subTest(bolts=count):
                s=SwapStation(RobotModel())
                s.command({'command':'station_config','bolt_count':count})
                before=s.q.copy(),s.r2.q.copy()
                s.command({'command':'swap_prepare'})
                self.assertEqual(before,(s.q,s.r2.q))
                self.assertTrue(s.check_collisions)
                s.command({'command':'pendant_ready','enabled':True})
                s.command({'command':'speed','value':100})
                s.command({'command':'swap_start'})
                stages=set();held=False
                for _ in range(20000):
                    stages.add(s.stage)
                    q1,q2=s.q.copy(),s.r2.q.copy()
                    if s.stage==5 and not held and s.r2.active and s.r2.active['time']>.2:
                        s.command({'command':'hold'})
                        owner=(s.old_at,s.new_at,s.carry,s.lift)
                        for _ in range(3):s.tick(.15)
                        self.assertEqual((q1,q2),(s.q,s.r2.q))
                        self.assertEqual(owner,(s.old_at,s.new_at,s.carry,s.lift))
                        s.command({'command':'swap_start'});held=True
                    s.tick(.15)
                    self.assertIsNone(s.collision)
                    self.assertIsNone(s.r2.collision)
                    for before,after in ((q1,s.q),(q2,s.r2.q)):
                        for a,b,cap in zip(before,after,PLAY_JOINT):self.assertLessEqual(abs(a-b),cap*.15+1e-8)
                    if s.stage==3:self.assertTrue(all(not b['installed'] for b in s.bolts))
                    if s.swap_status=='completed':break
                self.assertEqual(s.swap_status,'completed')
                self.assertEqual(stages|{s.stage},set(range(12)))
                self.assertTrue(held)
                self.assertEqual((s.old_at,s.new_at,s.carry,s.lift),('rack-old','vehicle',None,0))
                self.assertTrue(all(b['installed'] for b in s.bolts))


if __name__=='__main__':unittest.main()
