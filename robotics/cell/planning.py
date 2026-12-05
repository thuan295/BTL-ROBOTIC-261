"""IK continuity and timing limits for the collision-checked cell routes."""
import math
from ..core.kinematics import analytic_solutions, from_pose, linear_path
from . import layout


def pose_solutions(world,robot,pose,seed):
    target=layout.local_target(robot,from_pose(pose))
    choices=[q for q in analytic_solutions(world.station.model,target,seed) if not world.at(robot,q)]
    if not choices:raise ValueError(robot+': không có tư thế IK tránh va chạm cho bố trí hiện tại.')
    return choices


def line(world,robot,start,pose):
    samples=linear_path(world.station.model,start,layout.local_target(robot,from_pose(pose)))
    if any(max(abs(a-b) for a,b in zip(x,y))>math.radians(20) for x,y in zip(samples,samples[1:])):
        raise ValueError(f'{robot}: MOVL đổi nhánh IK; cần thêm điểm chuyển vùng.')
    return samples


def duration(start,target,samples=None):
    # Quintic maximum factors: velocity 1.875, acceleration 5.774.
    # Samples are traversed at uniform path parameter. Bound the steepest IK
    # interval, rather than its average, especially near wrist/base singularities.
    travel=[max(abs(b[i]-a[i]) for a,b in zip(samples,samples[1:]))*(len(samples)-1) if samples else abs(target[i]-start[i]) for i in range(6)]
    return max(.45,max(1.875*d/.65 for d in travel),max(math.sqrt(5.774*d/1.2) for d in travel))
