"""Controller BASE / TOOL conventions without changing the existing EDU-6R DH.

The original seventh DH frame is the fitted tool's tip. Its measured drawing
offset from the flange is 113 mm. Legacy MOUNT poses stay readable for saved JOBs.
"""
import math

from .kinematics import forward, from_pose, multiply, to_pose

FLANGE_TO_TIP_MM = 113.0


def tools(robot='R1'):
    return [{'id': 0, 'name': 'Mặt bích', 'offset_mm': 0.0},
            {'id': 1, 'name': 'Kẹp chuyển pin' if robot=='R2' else 'Đầu vặn bu lông', 'offset_mm': FLANGE_TO_TIP_MM}]


def tool_frame(model, q, tool=1):
    if isinstance(tool, bool) or tool not in (0, 1):
        raise ValueError('EDU-6R có TOOL 00 (mặt bích) và TOOL 01 (dụng cụ lắp sẵn).')
    return multiply(forward(model,q)[-1], from_pose([0,0,-FLANGE_TO_TIP_MM if tool==0 else 0,0,0,0]))


def base_pose(model, q, tool=1):
    base_from_mount = from_pose([0,0,-model.rows[0]['d_mm'],0,0,0])
    return to_pose(multiply(base_from_mount, tool_frame(model,q,tool)))


def mount_target(model, pose, tool=1, frame='BASE'):
    if frame not in ('BASE','MOUNT'):
        raise ValueError('Chọn hệ ROBOT / BASE hoặc MOUNT cũ.')
    t = from_pose(pose)
    if frame == 'BASE':
        t = multiply(from_pose([0,0,model.rows[0]['d_mm'],0,0,0]),t)
    if tool == 0:
        t = multiply(t,from_pose([0,0,FLANGE_TO_TIP_MM,0,0,0]))
    return t


def posture(model, q):
    frames = forward(model,q)
    wrist = frames[5]
    radial = wrist[0][3]*math.cos(q[0])+wrist[1][3]*math.sin(q[0])
    elbow = q[2]+math.radians(model.rows[2]['offset_deg'])
    return {'front': 'FRONT' if radial>=0 else 'BACK',
            'elbow': 'UP' if math.sin(elbow)>=0 else 'DOWN',
            'wrist': 'FLIP' if abs(q[3])>math.pi/2 else 'NOFLIP'}


def point_metadata(model, q, tool=1):
    return {'type':'ROBOT','frame':'BASE','tool':tool,'base_tcp':base_pose(model,q,tool),'form':posture(model,q)}


def snapshot(model, q, tool=1, robot='R1'):
    return {'frame':'BASE','origin_height_mm':model.rows[0]['d_mm'],
            'tool':tool,'tools':tools(robot),'tcp':base_pose(model,q,tool),
            'flange':base_pose(model,q,0),'form':posture(model,q),
            'home':base_pose(model,model.home,tool),
            'rotation':'R = Rz(Rz) · Ry(Ry) · Rx(Rx)',
            'profile':'EDU-6R; không dùng kích thước hoặc tư thế Home MotoMINI'}
