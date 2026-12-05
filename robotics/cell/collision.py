"""Collision volumes in WORLD metres; shared by preflight and the live motion guard.

Capsules enclose the painted arm/cables. Tools, payloads and cell structures use
oriented boxes. Sweeps subdivide by a conservative angular displacement bound,
not merely by the two TCP endpoints. This is a geometric simulator, not a safety PLC.
"""
import math
import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache

from ..core.kinematics import forward, from_pose, identity, multiply
from . import layout
from ..core import timing

CLEARANCE = 0.003
# Between probes each point travels <=2.5 mm. At the nearest probe the
# relative displacement of two parts of the SAME robot is <=2.5 mm,
# smaller than the 3 mm clearance. Static-world pairs have twice this margin.
SWEEP_STEP = 0.0025


def point(t, p=(0, 0, 0)):
    return [r[0]*p[0]+r[1]*p[1]+r[2]*p[2]+r[3] for r in t[:3]]


def local_point(t, p):
    return [sum(t[j][i] * (p[j] - t[j][3]) for j in range(3)) for i in range(3)]


def sub(a, b):
    return [x - y for x, y in zip(a, b)]


def dot(a, b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]


def bounds_overlap(a,b,clearance=CLEARANCE):
    return not (a.lo[0]>=b.hi[0]+clearance or b.lo[0]>=a.hi[0]+clearance or
                a.lo[1]>=b.hi[1]+clearance or b.lo[1]>=a.hi[1]+clearance or
                a.lo[2]>=b.hi[2]+clearance or b.lo[2]>=a.hi[2]+clearance)


class Bounds:
    def __init__(self,parts):
        self.lo=[min(p.lo[i] for p in parts) for i in range(3)]
        self.hi=[max(p.hi[i] for p in parts) for i in range(3)]


@dataclass
class Box:
    name: str
    size: tuple
    transform: list
    owner: str = "cell"

    def __post_init__(self):
        self.center = point(self.transform)
        self.radius = math.sqrt(sum(v*v for v in self.size))/2
        self.axes=[[self.transform[i][j] for i in range(3)] for j in range(3)]
        extent=[sum(abs(self.transform[i][j])*self.size[j]/2 for j in range(3)) for i in range(3)]
        self.lo=[c-e for c,e in zip(self.center,extent)]
        self.hi=[c+e for c,e in zip(self.center,extent)]

    @classmethod
    def at(cls, name, size, xyz, owner="cell", yaw=0):
        return cls(name, tuple(size), from_pose([*(v * 1000 for v in xyz), 0, 0, yaw]), owner)

    def public(self):
        return {"name": self.name, "size": self.size, "transform": self.transform, "owner": self.owner}


@dataclass
class Capsule:
    name: str
    a: list
    b: list
    radius: float
    index: int

    def __post_init__(self):
        self.lo=[min(a,b)-self.radius for a,b in zip(self.a,self.b)]
        self.hi=[max(a,b)+self.radius for a,b in zip(self.a,self.b)]


def segment_box_distance(a, b, half):
    """Exact minimum distance: piecewise quadratic over segment/slab crossings."""
    d = sub(b, a)
    cuts = {0.0, 1.0}
    for i in range(3):
        if abs(d[i]) > 1e-14:
            for boundary in (-half[i], half[i]):
                u = (boundary - a[i]) / d[i]
                if 0 < u < 1:
                    cuts.add(u)
    cuts = sorted(cuts)
    best = float("inf")
    for lo, hi in zip(cuts, cuts[1:]):
        mid = (lo + hi) / 2
        aa = bb = 0.0
        for i in range(3):
            v = a[i] + mid * d[i]
            boundary = -half[i] if v < -half[i] else half[i] if v > half[i] else None
            if boundary is not None:
                aa += d[i] ** 2
                bb += d[i] * (a[i] - boundary)
        u = max(lo, min(hi, -bb / aa)) if aa else mid
        dist = sum(max(abs(a[i] + u * d[i]) - half[i], 0) ** 2 for i in range(3))
        best = min(best, dist)
    return math.sqrt(best)


def capsule_box(cap, box, clearance=CLEARANCE):
    if not bounds_overlap(cap,box,clearance):
        return False
    midpoint = [(a+b)/2 for a,b in zip(cap.a, cap.b)]
    if math.dist(midpoint, box.center) > math.dist(cap.a, cap.b)/2+cap.radius+box.radius+clearance:
        return False
    a, b = local_point(box.transform, cap.a), local_point(box.transform, cap.b)
    return segment_box_distance(a, b, [s / 2 for s in box.size]) < cap.radius + clearance


def segment_distance(a, b, c, d):
    """Closest distance between finite segments, including zero-length wrists."""
    u, v, w = sub(b, a), sub(d, c), sub(a, c)
    aa, bb, cc, dd, ee = dot(u, u), dot(u, v), dot(v, v), dot(u, w), dot(v, w)
    if aa < 1e-15:
        s, t = 0.0, max(0, min(1, ee / cc)) if cc else 0.0
    else:
        den = aa * cc - bb * bb
        s = max(0, min(1, (bb * ee - cc * dd) / den)) if den > 1e-15 else 0.0
        t = (bb * s + ee) / cc if cc else 0.0
        if t < 0:
            t, s = 0.0, max(0, min(1, -dd / aa))
        elif t > 1:
            t, s = 1.0, max(0, min(1, (bb - dd) / aa))
    return math.dist([a[i] + s * u[i] for i in range(3)], [c[i] + t * v[i] for i in range(3)])


def boxes_overlap(a, b, clearance=CLEARANCE):
    """OBB separating axis theorem: three axes per box and nine cross axes."""
    if not bounds_overlap(a,b,clearance):
        return False
    if math.dist(a.center, b.center) >= a.radius+b.radius+clearance:
        return False
    axes_a,axes_b = a.axes,b.axes
    axes = axes_a + axes_b
    axes += [[x[1]*y[2]-x[2]*y[1], x[2]*y[0]-x[0]*y[2], x[0]*y[1]-x[1]*y[0]] for x in axes_a for y in axes_b]
    delta = sub(point(b.transform), point(a.transform))
    for axis in axes:
        length = math.sqrt(dot(axis, axis))
        if length < 1e-10:
            continue
        ra = sum(a.size[i] / 2 * abs(dot(axis, axes_a[i])) for i in range(3))
        rb = sum(b.size[i] / 2 * abs(dot(axis, axes_b[i])) for i in range(3))
        if abs(dot(delta, axis)) >= ra + rb + clearance * length:
            return False
    return True


def between_transform(a, b):
    """Same minimal rotation from local +Y used by Three.setFromUnitVectors."""
    length = math.dist(a, b)
    direction = [(y-x)/max(length, 1e-15) for x,y in zip(a,b)]
    c = direction[1]
    v = [direction[2], 0, -direction[0]]
    k = [[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]
    t = identity()
    for i in range(3):
        t[i][3] = (a[i]+b[i])/2
        for j in range(3):
            t[i][j] = float(i==j)+k[i][j]+sum(k[i][z]*k[z][j] for z in range(3))/max(1+c,1e-12)
    if c < -.999999:
        for i in range(3):
            for j in range(3):
                t[i][j] = (1 if i==0 else -1) if i==j else 0
    return t


@lru_cache(maxsize=8)
def wire_shapes(length):
    """Tight envelopes of the same 23 centripetal Catmull-Rom rings as Three.js.
    A single oversized rectangular cable box blocked valid low approach poses.
    Overlapping groups cover every rendered tube segment, including its radius.
    """
    pts=[[-.08,-.43,0],[-.09,-.25,.025],[-.09,.25,.025],[-.065,.43,0]]
    rings=[]
    for n in range(23):
        u=n/22*3;k=min(2,int(u));u-=k
        p1,p2=pts[k],pts[k+1]
        p0=pts[k-1] if k else [2*a-b for a,b in zip(p1,p2)]
        p3=pts[k+2] if k<2 else [2*b-a for a,b in zip(p1,p2)]
        dt0=math.sqrt(math.dist(p0,p1));dt1=math.sqrt(math.dist(p1,p2));dt2=math.sqrt(math.dist(p2,p3))
        value=[]
        for i in range(3):
            v1=((p1[i]-p0[i])/dt0-(p2[i]-p0[i])/(dt0+dt1)+(p2[i]-p1[i])/dt1)*dt1
            v2=((p2[i]-p1[i])/dt1-(p3[i]-p1[i])/(dt1+dt2)+(p3[i]-p2[i])/dt2)*dt1
            value.append((2*u**3-3*u*u+1)*p1[i]+(u**3-2*u*u+u)*v1+(-2*u**3+3*u*u)*p2[i]+(u**3-u*u)*v2)
        value[1]*=length;rings.append(value)
    result=[]
    for group in (rings[:9],rings[8:16],rings[15:]):
        lo=[min(p[i] for p in group)-.0091 for i in range(3)]
        hi=[max(p[i] for p in group)+.0091 for i in range(3)]
        result.append((tuple(b-a for a,b in zip(lo,hi)),tuple((a+b)/2 for a,b in zip(lo,hi))))
    return result


def robot_volumes(model, q, base, robot="R1", holding=False):
    frames = [multiply(base, t) for t in forward(model, q)]
    p = [point(t) for t in frames]
    caps = [Capsule("cột robot", point(base, (0, 0, .18)), p[1], .082, 0),
            Capsule("cánh tay dưới", p[1], p[2], .060, 1),
            Capsule("cánh tay trên", p[2], p[3], .050, 2),
            Capsule("cổ tay", p[5], p[5], .048, 3)]
    tool = frames[-1]
    def part(name, size, xyz):
        return Box(name, size, multiply(tool, from_pose([*(v*1000 for v in xyz), 0, 0, 0])), robot)
    tools = [part("mặt bích", (.066, .066, .016), (0, 0, -.113)),
             part('ống cổ tay',(.078,.078,.106),(0,0,-.130))]
    tools.append(Box('vỏ đế',(.25,.22,.040),multiply(base,from_pose([0,0,20,0,0,0])),robot))
    tools.append(Box('vỏ đế',(.210,.210,.045),multiply(base,from_pose([0,0,52,0,0,0])),robot))
    tools.append(Box('vỏ đế',(.184,.184,.171),multiply(base,from_pose([0,0,100,0,0,0])),robot))
    tools.append(Box('vỏ cột',(.12,math.dist(p[0],p[1]),.115),between_transform(p[0],p[1]),robot))
    # The arm housings are boxes, rather than an oversized spherical envelope
    # around a joint: that would incorrectly report a collision at Work Home.
    for i in range(2):
        t = between_transform(p[i+1], p[i+2])
        size = (.125 if i==0 else .105, math.dist(p[i+1],p[i+2]), .115)
        tools.append(Box('vỏ tay '+str(i+1), size, multiply(t, from_pose([0,0,12,0,0,0])), robot))
        for wire_size,wire_center in wire_shapes(size[1]):
            tools.append(Box('vỏ dây '+str(i+1),wire_size,multiply(t,from_pose([*(v*1000 for v in wire_center),0,0,0])),robot))
    for i in range(1,6):
        r = .087 if i==1 else .074 if i==2 else .048
        depth = .153 if i<3 else .101
        tools.append(Box('vỏ khớp '+str(i), (2*r,2*r,depth), multiply(frames[i],from_pose([0,0,13.75 if i<3 else 11,0,0,0])),robot))
        if i<3:
            tools.append(Box('vỏ động cơ '+str(i),(.085,.070,.065),multiply(frames[i],from_pose([0,-60,-75,0,0,0])),robot))
            tools.append(Box('vỏ tản nhiệt '+str(i),(.052,.040,.004),multiply(frames[i],from_pose([0,-58,-111,0,0,0])),robot))
    if robot in ("R2", "R3"):
        tools += [part("cổ nối kẹp", (.070, .070, .080), (0, 0, -.078)),
                  part("thân kẹp", (.13, .065, .035), (0, 0, -.038)),
                  part("thanh ngang kẹp", (.50, .04, .025), (0, 0, -.0375))]
        for sign in (-1, 1):
            x = sign * (.213 if holding else .24)
            tools += [part("má kẹp", (.026, .21, .105), (x, 0, .0075)),
                      part("đệm kẹp", (.008, .19, .035), (x-sign*.017, 0, .041))]
    else:
        tools += [part("đầu vặn", (.049, .049, .10), (0, 0, -.068)),
                  part("mũi dụng cụ", (.022, .022, .032), (0, 0, -.010))]
    payload = part("pin đang giữ", (.40, .316, .092), (0, 0, .034)) if holding else None
    return caps, tools, payload, frames


def robots_touch(a, b, clearance=CLEARANCE):
    """Exact robot-versus-robot test of two volume sets (caps, tools, payload, bounds).

    Returns the first touching part name of ``a`` or None. Each volume set's
    overall bounds prune the test before any capsule or box pair is checked.
    """
    ac, at, ap, abound = a
    bc, bt, bp, bbound = b
    if not bounds_overlap(abound, bbound, clearance):
        return None
    bodies = bt+([bp] if bp else [])
    near = [x for x in bodies if bounds_overlap(abound, x, clearance)]
    near_caps = [c for c in bc if bounds_overlap(abound, c, clearance)]
    for cap in ac:
        if not bounds_overlap(cap, bbound, clearance):
            continue
        if any(segment_distance(cap.a, cap.b, c.a, c.b) < cap.radius+c.radius+clearance for c in near_caps) or any(capsule_box(cap, x, clearance) for x in near):
            return cap.name
    for body in at+([ap] if ap else []):
        if not bounds_overlap(body, bbound, clearance):
            continue
        if any(capsule_box(c, body, clearance) for c in near_caps) or any(boxes_overlap(body, x, clearance) for x in near):
            return body.name
    return None


def cell_obstacles(station):
    """Visible load-bearing geometry. Decorative labels/ghost body are not solids."""
    if hasattr(station, 'line_obstacles'):
        return station.line_obstacles()
    boxes = [Box.at("sàn", (3.65, 2.8, .07), (.65, .1, -.055)),
             Box.at("tường sau", (3.65, .06, 1.55), (.65, 1.5, .74)),
             Box.at("tường trái", (.06, 2.8, .8), (-1.18, .1, .36)),
             Box.at("tủ điện", (.34, .24, .785), (-.65, 1.12, .385))]
    if not station.factory:
        s = station.settings
        center = (s['battery_x']/1000, s['battery_y']/1000)
        yaw = s['battery_yaw']
        for name, size, z in [("bàn gá", (.55, .43, .035), .32), ("pin trên bàn", (.40, .30, .088), .382)]:
            boxes.append(Box.at(name, size, (*center, z), yaw=yaw))
        for dx in (-.22,.22):
            for dy in (-.16,.16):
                angle = math.radians(yaw)
                x,y = center[0]+dx*math.cos(angle)-dy*math.sin(angle),center[1]+dx*math.sin(angle)+dy*math.cos(angle)
                boxes.append(Box.at('chân bàn gá',(.035,.035,.28),(x,y,.16),yaw=yaw))
        return boxes
    for y in (-.275, .275):
        boxes.append(Box.at("dầm dọc khung xe", (1.2, .045, .055), (.61, y, .545+layout.VEHICLE_RAISE)))
    for x in (.12, 1.10):
        boxes.append(Box.at("dầm ngang khung xe", (.055, .56, .05), (x, 0, .545+layout.VEHICLE_RAISE)))
        boxes.append(Box.at("trục bánh xe", (.036, .736, .036), (x, 0, .5+layout.VEHICLE_RAISE)))
        for y in (-.355, .355):
            boxes += [Box.at("bánh xe", (.30, .076, .30), (x, y, .5+layout.VEHICLE_RAISE)),
                      Box.at("chân đỡ xe", (.048, .048, .29+layout.VEHICLE_RAISE), (x, y, .17+layout.VEHICLE_RAISE/2)),
                      Box.at("gối đỡ xe", (.13, .12, .035), (x, y, .32+layout.VEHICLE_RAISE))]
    for x in sorted({b['x']/1000 for b in station.bolts}):
        for y in (-.2, .2):
            boxes.append(Box.at("tai gá pin", (.04, .19, .017), (x, y, layout.BOLT_Z)))
    height=layout.LIFT_LOW+layout.LIFT_STROKE*station.lift
    for part in layout.LIFT_FRAME+layout.LIFT_PADS:
        dx,dy,dz=part['xyz']
        boxes.append(Box.at('gối bàn nâng' if part in layout.LIFT_PADS else 'khung bàn nâng',part['size'],(.61+dx,dy,height+dz)))
    for x,y in layout.LIFT_POSTS:
        boxes.append(Box.at('trụ nâng',(.05,.05,height-.065),(x,y,(height+.065)/2)))
    boxes.append(Box.at("đế bàn nâng", (.54, .48, .035), (.61, .04, .025)))
    for y in (-.65, .65):
        boxes.append(Box.at("mặt giá pin", (.485, .39, .033), (1.4, y, .19)))
        for x in (1.19, 1.61):
            for dy in (-.16, .16):
                boxes.append(Box.at("chân giá pin", (.025, .025, .17), (x, y+dy, .105)))
    boxes += [Box.at(p['name'],p['size'],p['xyz'],owner='mount:R1') for p in layout.R1_SUPPORT]
    for name in ('old', 'new'):
        location = getattr(station, name+'_at')
        if location == 'r2':
            continue
        if location.startswith('rack'):
            xyz = (1.4, -.65 if location == 'rack-old' else .65, .25)
        else:
            xyz = (.61, 0, layout.PACK_CENTER_VEHICLE if location == 'vehicle' else layout.PACK_CENTER_LOW+layout.LIFT_STROKE*station.lift)
        xyz = (*xyz[:2],xyz[2]+.006)
        boxes.append(Box.at("pin "+name, (.40, .316, .092), xyz, owner="pack:"+name))
    return boxes


class CollisionWorld:
    def __init__(self, station):
        self.station = station
        self._other = None

    def base(self, robot):
        if hasattr(self.station, 'line_mount'):
            return self.station.line_mount(robot)
        return layout.mount(robot,self.station.factory)

    def volumes(self, robot, q, holding):
        """Volume set used by robots_touch: capsules, boxes, payload and bounds."""
        caps, tools, payload, _ = robot_volumes(self.station.model, q, self.base(robot), robot, holding)
        return caps, tools, payload, Bounds(caps+tools+([payload] if payload else []))

    @staticmethod
    def digest(value):
        # Stable across JSON round trips; the tolerance is far below geometric clearance.
        def rounded(v):
            if isinstance(v,float):return round(v,10)
            if isinstance(v,(list,tuple)):return [rounded(x) for x in v]
            if isinstance(v,dict):return {k:rounded(x) for k,x in v.items()}
            return v
        return hashlib.sha256(json.dumps(rounded(value),sort_keys=True,separators=(',',':')).encode()).hexdigest()

    def context(self,robot,obstacles):
        s=self.station
        if hasattr(s, 'line_robots'):
            return self.digest([[b.public() for b in obstacles],
                                [(r,e.q,e.tool) for r,e in s.line_robots().items() if r!=robot],
                                s.pack_owner, self.base(robot)])
        other=s.r2.q if robot=='R1' else s.q
        return self.digest([[b.public() for b in obstacles],other,s.carry,s.factory,
                            s.tool,s.r2.tool,self.base(robot),self.base('R2' if robot=='R1' else 'R1')])

    def certify(self,robot,start,target,samples=None,curves=None):
        path=samples or [start,target]
        if max(abs(a-b) for a,b in zip(path[0],start))>1e-8 or max(abs(a-b) for a,b in zip(path[-1],target))>1e-8:
            raise ValueError('Quỹ đạo không liên tục với tư thế bắt đầu/kết thúc.')
        obs=cell_obstacles(self.station)
        if curves:
            if len(curves)!=len(path)-1:raise ValueError('Đường spline không khớp các mẫu IK.')
            for i,curve in enumerate(curves):
                if math.dist(curve[0],path[i])>1e-9 or math.dist(curve[-1],path[i+1])>1e-9:
                    raise ValueError('Spline không liên tục tại điểm IK.')
                issue=self.sweep_curve(robot,curve,obs)
                if issue:raise ValueError('VA CHẠM: '+issue['message'])
        else:
            for a,b in zip(path,path[1:]):
                issue=self.sweep(robot,a,b,obs)
                if issue:raise ValueError('VA CHẠM: '+issue['message'])
        return {'context':self.context(robot,obs),'path':self.digest([path,curves] if curves else path)}

    def guarded_step(self,robot,step,current,proposed,coordinate):
        """Reuse a dense sweep only for the exact path AND unchanged live scene.

        Every tick still checks the live endpoint. A moved obstacle, payload or
        second robot invalidates reuse and triggers a sweep of every traversed
        polyline interval, including intermediate IK samples skipped by the tick.
        """
        obs=cell_obstacles(self.station)
        path=step.get('samples') or [step['from'],step['q']]
        curves=step.get('timing_curves')
        cert=step.get('certificate') or {}
        unchanged=max(abs(a-b) for a,b in zip(current,step.get('last_q',step['from'])))<1e-10
        starts_on_path=max(abs(a-b) for a,b in zip(step['from'],path[0]))<1e-10
        if unchanged and starts_on_path and cert.get('path')==self.digest([path,curves] if curves else path) and cert.get('context')==self.context(robot,obs):
            return self.at(robot,proposed,obs)
        if curves:
            lo=step.get('last_coordinate',0.)
            # An external pose change must also sweep the connection to the
            # actual curve; never reuse a certificate for a different start.
            first=min(int(lo),len(curves)-1)
            expected=timing.bezier(curves[first],lo-first)
            if math.dist(current,expected)>1e-10:
                issue=self.sweep(robot,current,expected,obs)
                if issue:return issue
            for i in range(first,min(int(coordinate)+1,len(curves))):
                a=max(0.,lo-i);b=min(1.,coordinate-i)
                if b<a:continue
                issue=self.sweep_curve(robot,timing.subcurve(curves[i],a,b),obs)
                if issue:return issue
            return None
        points=step.get('samples')
        traversed=[current]
        if points:
            lo=step.get('last_coordinate',0.)
            traversed.extend(points[i] for i in range(math.floor(lo)+1,min(math.floor(coordinate)+1,len(points))))
        traversed.append(proposed)
        for a,b in zip(traversed,traversed[1:]):
            issue=self.sweep(robot,a,b,obs)
            if issue:return issue
        return None

    def sweep_curve(self,robot,control,obstacles=None,holding=None,others=None,collect=None):
        """Probe the actual Bezier, not a shortcut chord or the old polyline.

        A Bezier stays inside its control hull. At each leaf every joint
        stays within the hull ranges, bounding every part's displacement
        from its checked endpoint by <=1.25 mm, and relative self motion
        by <=2.5 mm, below the existing 3 mm collision clearance.
        ``collect`` receives every probed pose in path order; the concurrent
        certifier reuses them for robot-versus-robot checks.
        """
        obs=cell_obstacles(self.station) if obstacles is None else obstacles
        issue=self.at(robot,control[0],obs,holding,others)
        if issue:return issue
        if collect is not None:collect.append(list(control[0]))
        pending=[control];radii=(1.5,1.5,1.,.55,.55,.45)
        while pending:
            c=pending.pop()
            bound=sum((max(p[i] for p in c)-min(p[i] for p in c))*r for i,r in enumerate(radii))
            if bound>SWEEP_STEP/2:
                left,right=timing.split_curve(c);pending.extend((right,left))
            else:
                issue=self.at(robot,c[-1],obs,holding,others)
                if issue:return issue
                if collect is not None:collect.append(list(c[-1]))
        return None

    def contact_allowed(self, robot, part, obstacle, frames):
        """Only the intended working tip/jaws may contact their target workpiece."""
        s = self.station
        if robot == 'R1' and part == 'mũi dụng cụ' and obstacle.name in ('pin trên bàn', 'pin old', 'pin new','tai gá pin','pin trên đồ gá'):
            tip = point(frames[-1])
            for bolt in s.bolts:
                xyz = layout.world_bolt(bolt) if s.factory else (bolt['x']/1000,bolt['y']/1000,bolt['z']/1000)
                if math.dist(tip, xyz) < .018:
                    return True
        if robot in ('R2','R3') and obstacle.owner.startswith('pack:') and part in ('má kẹp', 'đệm kẹp', 'thanh ngang kẹp', 'thân kẹp'):
            tip = point(frames[-1])
            center = point(obstacle.transform)
            # Alignment includes the tool's downward direction and gripping height.
            return math.hypot(tip[0]-center[0], tip[1]-center[1]) < .012 and abs(tip[2]-(center[2]+.04)) < .012 and frames[-1][2][2] < -.98
        return False

    def at(self, robot, q, obstacles=None, holding=None, others=None):
        """Check one pose. ``holding`` overrides the live payload state and
        ``others`` is False (static scene only) or a list of (robot, q, holding)
        to use instead of the live line robots."""
        s = self.station
        if holding is None:
            holding = s.holding(robot) if hasattr(s, 'holding') else s.pack_owner == robot if hasattr(s, 'pack_owner') else robot == 'R2' and bool(s.carry)
        caps, tools, payload, frames = robot_volumes(s.model, q, self.base(robot), robot, holding)
        obs = cell_obstacles(s) if obstacles is None else obstacles
        whole=Bounds(caps+tools+([payload] if payload else []))
        obs=[b for b in obs if bounds_overlap(whole,b)]
        def hit(part, other):
            return {'robot': robot, 'part': part, 'obstacle': other, 'message': f'{robot}: {part} chạm {other}'}
        for cap in caps:
            for obstacle in obs:
                if obstacle.owner == 'mount:'+robot and cap.index == 0:
                    continue
                if capsule_box(cap, obstacle):
                    return hit(cap.name, obstacle.name)
        for body in tools + ([payload] if payload else []):
            for obstacle in obs:
                if obstacle.owner == 'mount:'+robot and body.name in ('vỏ đế','vỏ cột'):
                    continue
                if self.contact_allowed(robot, body.name, obstacle, frames):
                    continue
                if body.name=='pin đang giữ' and obstacle.name in ('gối bàn nâng','mặt giá pin','gối đồ gá','mặt băng tải','đáy thùng thành phẩm','pin trong thùng'):
                    bottom=min(point(body.transform,(x*body.size[0]/2,y*body.size[1]/2,z*body.size[2]/2))[2] for x in (-1,1) for y in (-1,1) for z in (-1,1))
                    if obstacle.center[2]+obstacle.size[2]/2<=bottom+.0005:
                        continue  # permitted resting contact, never penetration
                if boxes_overlap(body, obstacle):
                    return hit(body.name, obstacle.name)
        # Non-adjacent links and tools versus their own proximal arm.
        for i, cap in enumerate(caps):
            for other in caps[i+2:]:
                if segment_distance(cap.a, cap.b, other.a, other.b) < cap.radius+other.radius+CLEARANCE:
                    return hit(cap.name, 'chính '+other.name)
        for body in tools + ([payload] if payload else []):
            if body.name.startswith('vỏ '):
                continue
            for cap in caps[:2]:
                if capsule_box(cap, body):
                    return hit(body.name, 'chính '+cap.name)
        if s.factory:
            if hasattr(s, 'line_robots'):
                if others is False:return None
                if not hasattr(self,'_line_other'):self._line_other={}
                live=others if others is not None else [(r,e.q,s.holding(r) if hasattr(s,'holding') else s.pack_owner==r) for r,e in s.line_robots().items()]
                mine=(caps,tools,payload,whole)
                for other_robot,other_q,other_holding in live:
                    if other_robot==robot:continue
                    key=(tuple(other_q),bool(other_holding))
                    cached=self._line_other.get(other_robot)
                    if not cached or cached[0]!=key:
                        cached=(key,self.volumes(other_robot,other_q,other_holding))
                        self._line_other[other_robot]=cached
                    part=robots_touch(mine,cached[1])
                    if part:return hit(part,other_robot)
                return None
            other_robot = 'R2' if robot == 'R1' else 'R1'
            other_q = s.r2.q if other_robot == 'R2' else s.q
            key=(other_robot,tuple(other_q),bool(s.carry),s.factory)
            if self._other is None or self._other[0]!=key:
                volumes=robot_volumes(s.model,other_q,self.base(other_robot),other_robot,bool(s.carry) and other_robot=='R2')
                oc,ot,op,_=volumes
                self._other=(key,volumes,Bounds(oc+ot+([op] if op else [])))
            if not bounds_overlap(whole,self._other[2]):return None
            oc, ot, op, _ = self._other[1]
            for cap in caps:
                for other in oc:
                    if segment_distance(cap.a, cap.b, other.a, other.b) < cap.radius+other.radius+CLEARANCE:
                        return hit(cap.name, other_robot+' '+other.name)
                for other in ot+([op] if op else []):
                    if capsule_box(cap, other):
                        return hit(cap.name, other_robot+' '+other.name)
            for body in tools+([payload] if payload else []):
                if any(capsule_box(c, body) for c in oc) or any(boxes_overlap(body, b) for b in ot+([op] if op else [])):
                    return hit(body.name, other_robot)
        return None

    def sweep(self, robot, q0, q1, obstacles=None, max_step=SWEEP_STEP, holding=None, others=None):
        radii = (1.5, 1.5, 1.0, .55, .55, .45)
        bound = sum(abs(b-a)*r for a,b,r in zip(q0,q1,radii))
        count = max(1, math.ceil(bound/max_step))
        obs = cell_obstacles(self.station) if obstacles is None else obstacles
        # Include start: an externally moved obstacle cannot be ignored.
        for i in range(count+1):
            u = i/count
            issue = self.at(robot, [a+(b-a)*u for a,b in zip(q0,q1)], obs, holding, others)
            if issue:
                issue['fraction'] = u
                return issue
        return None
