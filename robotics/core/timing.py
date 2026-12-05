"""C2, monotone joint splines with bounded physical-time derivatives.

Limits come from config/robot.json (see robotics/core/limits.py). Every
profile is certified on Bezier derivative control hulls:
  * |qdot_i| <= joint_v_i
  * |qddot_i| + rdot_max*|qdot_i| <= joint_a_i, so a live SPEED override change
    (rate derivative <= rdot_max) still respects the acceleration limit;
  * sum(lever_i*|qdot_i|) <= TCP cap (MOVJ in AUTO, every move in TEACH).
"""
import bisect
import math
from . import coordinates
from .kinematics import rotation_error
from .limits import LIMITS

VERSION = 5
PLAY_JOINT = LIMITS.joint_v
PLAY_ACCEL = LIMITS.joint_a
PLAY_LINEAR = LIMITS.movl
PLAY_ANGULAR = LIMITS.angular
RDOT_MAX = LIMITS.rdot_max
HULL_DEPTH = 4


def blend(u):return u*u*u*(10-15*u+6*u*u)


def inverse_blend(value):
    lo,hi=0.,1.
    for _ in range(48):
        mid=(lo+hi)/2
        if blend(mid)<value:lo=mid
        else:hi=mid
    return (lo+hi)/2


def split_curve(control,u=.5):
    rows=[control]
    while len(rows[-1])>1:
        rows.append([[a+(b-a)*u for a,b in zip(x,y)] for x,y in zip(rows[-1],rows[-1][1:])])
    return [row[0] for row in rows],[row[-1] for row in reversed(rows)]


def bezier(control,u):
    if u<=0:return control[0].copy()
    if u>=1:return control[-1].copy()
    while len(control)>1:
        control=[[a+(b-a)*u for a,b in zip(x,y)] for x,y in zip(control,control[1:])]
    return control[0]


def subcurve(control,lo,hi):
    if hi<1:control=split_curve(control,hi)[0]
    if lo>0:control=split_curve(control,lo/max(hi,1e-15))[1]
    return control


def derivative_bounds(control,depth=HULL_DEPTH):
    # The Bezier convex hull is a conservative bound. Subdivision tightens it
    # without relying on numerical samples missing a narrow derivative peak.
    pieces=[control]
    for _ in range(depth):pieces=[p for c in pieces for p in split_curve(c)]
    return [max(abs(v[i]) for piece in pieces for v in piece) for i in range(6)]


def controls(path,h):
    slopes=[[(b-a)/dt for a,b in zip(x,y)] for x,y,dt in zip(path,path[1:],h)]
    velocities=[[0.]*6]
    for a,b in zip(slopes,slopes[1:]):
        # Same tangent on both sides; component-wise monotonicity prevents
        # overshoot beyond the interval's joint range, including reversals.
        velocities.append([math.copysign(min(abs(x),abs(y)),x) if x*y>0 else 0. for x,y in zip(a,b)])
    velocities.append([0.]*6)
    result=[]
    for i,(a,b,dt) in enumerate(zip(path,path[1:],h)):
        v,w=velocities[i:i+2]
        result.append([a,[x+y*dt/5 for x,y in zip(a,v)],
                       [x+2*y*dt/5 for x,y in zip(a,v)],
                       [x-2*y*dt/5 for x,y in zip(b,w)],
                       [x-y*dt/5 for x,y in zip(b,w)],b])
    return result


def bounds(control,dt):
    velocity=[[5*(b-a)/dt for a,b in zip(x,y)] for x,y in zip(control,control[1:])]
    acceleration=[[4*(b-a)/dt for a,b in zip(x,y)] for x,y in zip(velocity,velocity[1:])]
    return derivative_bounds(velocity),derivative_bounds(acceleration)


def stretch(v,a,joint,accel,rdot=RDOT_MAX,levers=None,tcp=None):
    """Smallest uniform time factor f making one segment's bounds admissible.

    Velocity scales 1/f and acceleration 1/f^2, so per joint
    a/f^2 + rdot*v/f <= A  gives  f >= (rdot*v + sqrt((rdot*v)^2 + 4*A*a))/(2*A).
    """
    f=max(x/y for x,y in zip(v,joint))
    for x,y,limit in zip(v,a,accel):
        f=max(f,(rdot*x+math.sqrt((rdot*x)**2+4*limit*y))/(2*limit))
    if tcp and levers:f=max(f,sum(r*x for r,x in zip(levers,v))/tcp)
    return f


def store_profile(step,curves,h,linear,angular,joint=None,accel=None,tcp=None):
    segments=[];elapsed=0.
    for i,(c,dt) in enumerate(zip(curves,h)):
        segments.append({'lo':i,'hi':i+1,'start':elapsed,'duration':dt,'control':c})
        elapsed+=dt
    step['timing_segments']=segments
    step['timing_starts']=[s['start'] for s in segments]
    step['timing_curves']=curves
    step['duration']=max(elapsed,.05)
    step['timing_limits']={'linear':linear,'angular':angular,'joint':list(joint or PLAY_JOINT),
                           'accel':list(accel or PLAY_ACCEL),'tcp':tcp}
    step['timing_version']=VERSION
    step.pop('path_times',None)
    return step


def _limits(model):
    return getattr(model,'motion_limits',None) or LIMITS


def prepare(step,start,model=None,tool=1,joint=None,accel=None,linear=None,angular=None,path_profile=False,tcp=None,teach=False):
    if step.get('action') or step.get('event') or step.get('io'):return step
    path=step.get('samples') or [start,step['q']]
    if len(path)<2:return step
    if not any(abs(a-b)>1e-12 for a,b in zip(start,step['q'])) and not step.get('samples'):
        step['duration']=step.get('duration') or .05;return step
    lim=_limits(model)
    joint=tuple(joint or lim.joint_v);accel=tuple(accel or lim.joint_a)
    linear=lim.movl if linear is None else linear
    angular=lim.angular if angular is None else angular
    if teach:
        # Reduced speed for every TEACH motion (ISO 10218-1 T1 style limit).
        tcp=min(tcp or lim.teach_tcp,lim.teach_tcp);linear=min(linear,lim.teach_tcp)
    elif tcp is None:tcp=lim.movj_tcp
    vj=step.get('requested_vj',100)/100
    jv=[min(cap,nominal*vj) for cap,nominal in zip(joint,lim.joint_v)]
    lv=min(linear,step.get('requested_linear',linear))
    levers=lim.levers
    tcp_frames=[coordinates.tool_frame(model,q,tool) for q in path] if model is not None and step['kind']=='MOVL' else None
    h=[]
    for i,(a,b) in enumerate(zip(path,path[1:])):
        cost=max(abs(y-x)/v for x,y,v in zip(a,b,jv))
        cost=max(cost,sum(r*abs(y-x) for r,x,y in zip(levers,a,b))/tcp)
        if tcp_frames:
            ta,tb=tcp_frames[i:i+2]
            cost=max(cost,math.dist([r[3] for r in ta[:3]],[r[3] for r in tb[:3]])/lv,
                     math.dist(rotation_error(tb,ta),[0,0,0])/angular)
        h.append(max(cost,1e-6))
    costs=h
    certify=lambda curves,h:max(stretch(*bounds(c,dt),jv,accel,RDOT_MAX,levers,tcp) for c,dt in zip(curves,h))
    if path_profile:
        # Global quintic path clock avoids braking at every sampled IK point.
        total=sum(costs)
        fractions=[0.];elapsed=0.
        for cost in costs:
            elapsed+=cost;fractions.append(elapsed/total)
        parameters=[inverse_blend(f) for f in fractions];parameters[0]=0.;parameters[-1]=1.
        h=[max(1e-9,b-a) for a,b in zip(parameters,parameters[1:])]
        curves=controls(path,h)
        factor=max(.05,certify(curves,h),*(1.875*c/dt for c,dt in zip(costs,h)))
        h=[dt*factor*1.000001 for dt in h]
        return store_profile(step,curves,h,lv,angular,jv,accel,tcp)
    delta=[b-a for a,b in zip(path[0],path[-1])]
    axis=max(range(6),key=lambda i:abs(delta[i]))
    if abs(delta[axis])>1e-12:
        fractions=[(q[axis]-path[0][axis])/delta[axis] for q in path]
        collinear=all(abs(x-a-f*d)<1e-10 for q,f in zip(path,fractions) for x,a,d in zip(q,path[0],delta))
        if collinear and all(b>a+1e-12 for a,b in zip(fractions,fractions[1:])):
            worst=max(c/(b-a) for c,a,b in zip(costs,fractions,fractions[1:]))
            parameters=[inverse_blend(f) for f in fractions];parameters[0]=0.;parameters[-1]=1.
            whole=[path[0]]*3+[path[-1]]*3
            curves=[subcurve(whole,a,b) for a,b in zip(parameters,parameters[1:])]
            unit=[b-a for a,b in zip(parameters,parameters[1:])]
            duration=max(1.875*worst,certify(curves,unit))*1.000001
            h=[dt*duration for dt in unit]
            return store_profile(step,curves,h,lv,angular,jv,accel,tcp)
    caps=[1.]*(len(path));caps[0]=caps[-1]=0.
    slopes=[[(b-a)/dt for a,b in zip(x,y)] for x,y,dt in zip(path,path[1:],costs)]
    for i in range(1,len(path)-1):
        for a,b,limit in zip(slopes[i-1],slopes[i],accel):
            change=abs(b-a)
            if change>1e-10:caps[i]=min(caps[i],math.sqrt(limit*.5*min(costs[i-1],costs[i])/change))
    path_accel=min(a*.25/v for a,v in zip(accel,jv))
    for i,dt in enumerate(costs):caps[i+1]=min(caps[i+1],math.sqrt(caps[i]**2+2*path_accel*dt))
    for i in range(len(costs)-1,-1,-1):caps[i]=min(caps[i],math.sqrt(caps[i+1]**2+2*path_accel*costs[i]))
    h=[2*dt/(caps[i]+caps[i+1]) if caps[i]+caps[i+1]>1e-10 else math.sqrt(8*dt/path_accel) for i,dt in enumerate(costs)]
    # Forward/backward path-speed caps distribute acceleration and braking
    # around the ends and curvature changes. One final uniform stretch
    # preserves the C2 controls while certifying all derivative bounds.
    curves=controls(path,h)
    factor=max(1.,certify(curves,h))
    h=[dt*factor*1.000001 for dt in h]
    return store_profile(step,curves,h,lv,angular,jv,accel,tcp)


def certified(step,model=None,rdot=RDOT_MAX):
    """Worst ratio of any derivative bound to its limit (<=1 means admissible)."""
    lim=_limits(model);stored=step.get('timing_limits',{})
    joint=stored.get('joint') or lim.joint_v;accel=stored.get('accel') or lim.joint_a;tcp=stored.get('tcp')
    worst=0.
    for seg in step.get('timing_segments',[]):
        v,a=bounds(seg['control'],seg['duration'])
        worst=max(worst,*(x/y for x,y in zip(v,joint)),*((y+rdot*x)/limit for x,y,limit in zip(v,a,accel)))
        if tcp:worst=max(worst,lim.tcp_bound(v)/tcp)
    return worst


def sample(step,progress):
    segments=step.get('timing_segments')
    if not segments:
        u=blend(min(1.,max(0.,progress)))
        return [a+(b-a)*u for a,b in zip(step['from'],step['q'])],u
    elapsed=min(1.,max(0.,progress))*step['duration']
    i=max(0,min(bisect.bisect_right(step['timing_starts'],elapsed)-1,len(segments)-1))
    seg=segments[i];u=min(1.,max(0.,(elapsed-seg['start'])/seg['duration']))
    return bezier(seg['control'],u),i+u if step.get('samples') else u


def change_active(step,start,model,tool,**limits):
    # Retiming a live move must preserve its geometric curve and every
    # position/derivative relationship. Uniform stretching keeps C2 joins.
    lim=_limits(model)
    teach=limits.get('teach',False)
    joint=tuple(limits.get('joint') or lim.joint_v);accel=tuple(limits.get('accel') or lim.joint_a)
    linear=limits.get('linear',lim.movl);angular=limits.get('angular',lim.angular)
    tcp=limits.get('tcp') or (lim.teach_tcp if teach else lim.movj_tcp)
    if teach:linear=min(linear,lim.teach_tcp)
    old=step.get('timing_limits',{})
    factor=max(old.get('linear',linear)/linear,old.get('angular',angular)/angular,1e-8)
    for seg in step['timing_segments']:
        v,a=bounds(seg['control'],seg['duration'])
        factor=max(factor,stretch(v,a,joint,accel,RDOT_MAX,lim.levers,tcp))
    for seg in step['timing_segments']:seg['start']*=factor;seg['duration']*=factor
    step['timing_starts']=[seg['start'] for seg in step['timing_segments']]
    step['duration']*=factor;step['time']=step.get('time',0)*factor
    step['timing_limits']={'linear':linear,'angular':angular,'joint':list(joint),'accel':list(accel),'tcp':tcp}


def override_increment(engine,dt):
    """Positive low-pass cascade: continuous rate and derivative, no overshoot."""
    target=min(1.,max(.001,engine.settings['speed']/100))
    if not hasattr(engine,'override_rate'):
        engine.override_input=engine.override_rate=target
    x,r=engine.override_input,engine.override_rate
    k=LIMITS.k;decay=math.exp(-k*dt)
    increment=target*dt+(r-target)*(1-decay)/k+(x-target)*((1-decay)/k-dt*decay)
    engine.override_input=target+(x-target)*decay
    engine.override_rate=target+((r-target)+k*(x-target)*dt)*decay
    return max(0.,increment)
