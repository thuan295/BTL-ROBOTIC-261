"""One source of WORLD geometry for planning, collision and the rendered cell."""
from ..core.kinematics import from_pose, multiply

VEHICLE_RAISE = .4
R1_MOUNT = [610, -500, 1400, 180, 0, 0]
R2_MOUNT = [1435, 0, 0, 0, 0, 180]
BOLT_Z = .845
LIFT_LOW, LIFT_STROKE = .19, .63
PACK_CENTER_LOW, PACK_CENTER_VEHICLE = .25, .88
GRIP_TCP_Z = .29

R1_SUPPORT = [
    {'name':'chân giá R1','size':[.32,.32,.04],'xyz':[.61,-1.1,.02]},
    {'name':'trụ giá R1','size':[.09,.09,1.38],'xyz':[.61,-1.1,.73]},
    {'name':'dầm giá R1','size':[.14,.72,.04],'xyz':[.61,-.8,1.42]},
]

# Cantilever forks leave open lanes under every 4/6/8-bolt column.
# The rear cross beam and lifting columns sit behind the workpiece.
LIFT_FRAME = [
    {'size':[.025,.42,.025],'xyz':[x,.04,0]} for x in (-.11,.11)
]+[{'size':[.245,.025,.025],'xyz':[0,.25,0]}]
LIFT_PADS = [{'size':[.025,.28,.0075],'xyz':[x,0,.01625]} for x in (-.11,.11)]
LIFT_POSTS = [(x,.23) for x in (.50,.72)]



def mount(robot, factory=True):
    return from_pose(R2_MOUNT if robot=='R2' else R1_MOUNT if factory else [0,0,0,0,0,0])


def inverse_rigid(t):
    r=[[t[j][i] for j in range(3)] for i in range(3)]
    return [r[i]+[-sum(r[i][j]*t[j][3] for j in range(3))] for i in range(3)]+[[0,0,0,1]]


def local_target(robot, world):
    return multiply(inverse_rigid(mount(robot)),world)


def world_bolt(bolt):
    return [bolt['x']/1000,-bolt['y']/1000,BOLT_Z]


def public():
    return {'mounts':{'R1':R1_MOUNT,'R2':R2_MOUNT},'r1_support':R1_SUPPORT,
            'lift_frame':LIFT_FRAME,'lift_pads':LIFT_PADS,'lift_posts':LIFT_POSTS,
            'vehicle_raise':VEHICLE_RAISE,'lift_low':LIFT_LOW,'lift_stroke':LIFT_STROKE,'bolt_z':BOLT_Z}
