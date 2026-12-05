"""FK DH, IK giải tích cho cổ tay cầu EDU-6R và DLS dự phòng; thư viện chuẩn."""

import math


def identity():
    """Tạo ma trận biến đổi đơn vị 4x4."""
    return [[float(i == j) for j in range(4)] for i in range(4)]


def multiply(a, b):
    """Nhân ma trận; dùng cho chuỗi biến đổi từ đế đến TCP."""
    if len(a)==len(b)==4 and a[3]==b[3]==[0,0,0,1]:
        return [[r[0]*b[0][j]+r[1]*b[1][j]+r[2]*b[2][j]+(r[3] if j==3 else 0) for j in range(4)] for r in a[:3]]+[[0,0,0,1]]
    return [[sum(x * y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


def dh_transform(a, d, alpha, theta):
    """DH tiêu chuẩn: Rz(theta) Tz(d) Tx(a) Rx(alpha)."""
    c, s, ca, sa = math.cos(theta), math.sin(theta), math.cos(alpha), math.sin(alpha)
    return [[c, -s * ca, s * sa, a * c], [s, c * ca, -c * sa, a * s],
            [0, sa, ca, d], [0, 0, 0, 1]]


def forward(model, q):
    """Trả về đủ 7 hệ trục (base + 6 khâu), giúp giao diện vẽ đúng FK Python."""
    frames = [identity()]
    for row, angle in zip(model.rows, q):
        local = dh_transform(row["a_mm"] / 1000, row["d_mm"] / 1000,
                             math.radians(row["alpha_deg"]), angle + math.radians(row["offset_deg"]))
        frames.append(multiply(frames[-1], local))
    return frames


def from_pose(pose):
    """Vị trí mm, hướng độ. Quy ước cố định R = Rz(yaw) Ry(pitch) Rx(roll)."""
    x, y, z, roll, pitch, yaw = pose
    r, p, w = map(math.radians, (roll, pitch, yaw))
    cr, sr, cp, sp, cw, sw = math.cos(r), math.sin(r), math.cos(p), math.sin(p), math.cos(w), math.sin(w)
    return [[cw * cp, cw * sp * sr - sw * cr, cw * sp * cr + sw * sr, x / 1000],
            [sw * cp, sw * sp * sr + cw * cr, sw * sp * cr - cw * sr, y / 1000],
            [-sp, cp * sr, cp * cr, z / 1000], [0, 0, 0, 1]]


def to_pose(t):
    """Xuất XYZ (mm), roll/pitch/yaw (độ); quy ước yaw=0 tại khóa gimbal."""
    pitch = math.asin(max(-1, min(1, -t[2][0])))
    if abs(math.cos(pitch)) > 1e-7:
        roll, yaw = math.atan2(t[2][1], t[2][2]), math.atan2(t[1][0], t[0][0])
    else:
        roll, yaw = math.atan2(-t[1][2], t[1][1]), 0
    return [t[i][3] * 1000 for i in range(3)] + list(map(math.degrees, (roll, pitch, yaw)))


def rotation_error(target, actual):
    """Vector log SO(3) trong hệ đế; nhánh góc pi vẫn giữ sai số khác 0."""
    r = [[sum(target[i][k] * actual[j][k] for k in range(3)) for j in range(3)] for i in range(3)]
    angle = math.acos(max(-1, min(1, (sum(r[i][i] for i in range(3)) - 1) / 2)))
    skew = [r[2][1] - r[1][2], r[0][2] - r[2][0], r[1][0] - r[0][1]]
    if angle < 1e-7:
        return [v / 2 for v in skew]
    if math.pi - angle < 1e-5:
        # Chọn trục từ phần tử đường chéo lớn nhất, tránh chia cho sin(pi).
        axis_index = max(range(3), key=lambda i: r[i][i])
        axis = [0.0] * 3
        axis[axis_index] = math.sqrt(max(0, (r[axis_index][axis_index] + 1) / 2))
        for j in range(3):
            if j != axis_index:
                axis[j] = (r[axis_index][j] + r[j][axis_index]) / (4 * max(axis[axis_index], 1e-9))
        return [angle * v for v in axis]
    return [angle * v / (2 * math.sin(angle)) for v in skew]


def error_vector(target, actual):
    """Sai số tịnh tiến mét + sai số hướng radian."""
    return [target[i][3] - actual[i][3] for i in range(3)] + rotation_error(target, actual)


def solve_linear(a, b):
    """Khử Gauss có chọn pivot để giải hệ 6x6 của bước DLS."""
    rows = [list(row) + [value] for row, value in zip(a, b)]
    n = len(b)
    for col in range(n):
        pivot = max(range(col, n), key=lambda i: abs(rows[i][col]))
        rows[col], rows[pivot] = rows[pivot], rows[col]
        if abs(rows[col][col]) < 1e-14:
            raise ValueError("Ma trận không giải được tại tư thế này.")
        scale = rows[col][col]
        rows[col] = [v / scale for v in rows[col]]
        for i in range(n):
            if i != col:
                scale = rows[i][col]
                rows[i] = [v - scale * p for v, p in zip(rows[i], rows[col])]
    return [row[-1] for row in rows]


def analytic_solutions(model, target, seed):
    """Exact branches for this configured 6R spherical wrist; no dimensions changed."""
    expected = [(0,90),(None,0),(None,90),(0,-90),(0,90),(0,0)]
    if any(abs(r['alpha_deg']-al)>1e-8 or (a is not None and abs(r['a_mm']-a)>1e-8)
           for r,(a,al) in zip(model.rows,expected)):
        return []
    if any(abs(model.rows[i]['d_mm'])>1e-8 for i in (1,2,3,4)):
        return []
    l1,l2 = [model.rows[i]['a_mm']/1000 for i in (1,2)]
    if min(l1,l2)<=0:
        return []
    wrist=[target[i][3]-model.rows[5]['d_mm']/1000*target[i][2] for i in range(3)]
    z=wrist[2]-model.rows[0]['d_mm']/1000
    radius=math.hypot(*wrist[:2]);c=(radius*radius+z*z-l1*l1-l2*l2)/(2*l1*l2)
    if abs(c)>1+1e-9:
        return []
    def wrap_options(angle,index):
        off=math.radians(model.rows[index]['offset_deg'])
        return [angle-off+2*math.pi*k for k in range(-2,3) if model.limits[index][0]-1e-10<=angle-off+2*math.pi*k<=model.limits[index][1]+1e-10]
    result=[]
    for back in (False,True):
        t1=math.atan2(wrist[1],wrist[0])+(math.pi if back else 0)
        r=-radius if back else radius
        for t3 in (math.acos(max(-1,min(1,c))),-math.acos(max(-1,min(1,c)))):
            t2=math.atan2(z,r)-math.atan2(l2*math.sin(t3),l1+l2*math.cos(t3))
            for q1 in wrap_options(t1,0):
                for q2 in wrap_options(t2,1):
                    for q3 in wrap_options(t3,2):
                        q=[q1,q2,q3,0,0,0];r03=forward(model,q)[3]
                        rr=[[sum(r03[k][i]*target[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
                        b=math.acos(max(-1,min(1,rr[2][2])))
                        if abs(math.sin(b))<1e-8:
                            if b>math.pi/2:continue
                            a=seed[3]+math.radians(model.rows[3]['offset_deg'])
                            branches=[(a,0,math.atan2(rr[1][0],rr[0][0])-a)]
                        else:
                            a=math.atan2(rr[1][2],rr[0][2]);t=math.atan2(rr[2][1],-rr[2][0])
                            branches=[(a,b,t),(a+math.pi,-b,t+math.pi)]
                        for a,b,t in branches:
                            for q4 in wrap_options(a,3):
                                for q5 in wrap_options(b,4):
                                    for q6 in wrap_options(t,5):
                                        v=[q1,q2,q3,q4,q5,q6]
                                        if model.valid(v) and max(map(abs,error_vector(target,forward(model,v)[-1])))<1e-7:
                                            result.append(v)
    return sorted(result,key=lambda q:sum((a-b)**2 for a,b in zip(q,seed)))


def inverse(model, target, seed, attempts=True):
    """Giải IK trong giới hạn khớp; không trả nghiệm khi chỉ khớp vị trí mà sai hướng."""
    exact=analytic_solutions(model,target,seed)
    if exact:
        return exact[0]
    seeds = [seed]
    if attempts:
        seeds += [[0, 0.3, -0.3, 0.2, 0.4, 0], [0, -0.4, 0.6, -0.2, -0.4, 0], model.home]
    for initial in seeds:
        q = [max(lo, min(hi, v)) for v, (lo, hi) in zip(initial, model.limits)]
        for _ in range(160):
            current = forward(model, q)[-1]
            error = error_vector(target, current)
            if math.dist(error[:3], [0] * 3) < 0.0004 and math.dist(error[3:], [0] * 3) < 0.004:
                return q
            # Jacobian sai phân tiến; các cột cùng dùng hệ tọa độ đế.
            jacobian = [[0.0] * 6 for _ in range(6)]
            h = 1e-5
            for j in range(6):
                perturbed = q.copy()
                perturbed[j] += h
                delta = error_vector(forward(model, perturbed)[-1], current)
                for i in range(6):
                    jacobian[i][j] = delta[i] / h
            damping = 0.035
            normal = [[sum(jacobian[i][k] * jacobian[j][k] for k in range(6))
                       + (damping ** 2 if i == j else 0) for j in range(6)] for i in range(6)]
            correction = solve_linear(normal, error)
            step = [sum(jacobian[i][j] * correction[i] for i in range(6)) for j in range(6)]
            factor = min(1, 0.18 / max(max(map(abs, step)), 1e-9))
            q = [max(lo, min(hi, v + dq * factor)) for v, dq, (lo, hi) in zip(q, step, model.limits)]
    raise ValueError("Không tìm được nghiệm IK trong giới hạn khớp. Thử vị trí/hướng khác hoặc tư thế khởi đầu khác.")


def interpolate_transform(start, end, fraction):
    """Đường thẳng XYZ và nội suy hướng theo trục-góc ngắn nhất trong SO(3)."""
    omega = rotation_error(end, start)
    angle = math.dist(omega, [0, 0, 0])
    result = identity()
    if angle < 1e-9:
        rotation = [[float(i == j) for j in range(3)] for i in range(3)]
    else:
        x, y, z = [v / angle for v in omega]
        c, s, d = math.cos(angle * fraction), math.sin(angle * fraction), 1 - math.cos(angle * fraction)
        rotation = [[c + x*x*d, x*y*d-z*s, x*z*d+y*s],
                    [y*x*d+z*s, c+y*y*d, y*z*d-x*s],
                    [z*x*d-y*s, z*y*d+x*s, c+z*z*d]]
    for i in range(3):
        for j in range(3):
            result[i][j] = sum(rotation[i][k] * start[k][j] for k in range(3))
        result[i][3] = start[i][3] + fraction * (end[i][3] - start[i][3])
    return result


def linear_path(model, start_q, target):
    """MOVL lấy mẫu IK tối đa 5 mm / 2°; kiểm tra toàn bộ mẫu trước khi chuyển động."""
    start = forward(model, start_q)[-1]
    distance = math.dist([start[i][3] for i in range(3)], [target[i][3] for i in range(3)])
    angle = math.dist(rotation_error(target, start), [0] * 3)
    count = max(2, math.ceil(distance / 0.005), math.ceil(angle / math.radians(2)))
    if count > 500:
        raise ValueError("Đường MOVL quá dài cho mô phỏng. Chọn các điểm trung gian gần hơn.")
    points = [start_q.copy()]
    for i in range(1, count + 1):
        points.append(inverse(model, interpolate_transform(start, target, i / count), points[-1], attempts=False))
    return points
