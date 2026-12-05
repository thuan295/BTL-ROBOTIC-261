import math
import random
import unittest
from robotics.core.model import RobotModel
from robotics.core.kinematics import forward,inverse,analytic_solutions


class AnalyticIKTests(unittest.TestCase):
    def test_fk_round_trip_and_nearest_branch_for_random_and_singular_poses(self):
        model=RobotModel();rng=random.Random(124)
        cases=[[rng.uniform(lo+.001,hi-.001) for lo,hi in model.limits] for _ in range(150)]
        cases += [[0]*6,[.2,-.4,.5,1.,0.,-2.],[.3,-.2,.4,-1.2,0.,2.5]]
        for q in cases:
            target=forward(model,q)[-1]
            solutions=analytic_solutions(model,target,q)
            self.assertTrue(solutions)
            result=inverse(model,target,q)
            self.assertTrue(model.valid(result))
            self.assertLess(max(abs(a-b) for a,b in zip(q,result)),1e-6)
            self.assertLess(max(abs(a-b) for a,b in zip(sum(target,[]),sum(forward(model,result)[-1],[]))),1e-8)


if __name__=='__main__':unittest.main()
