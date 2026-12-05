"""Cell routes: open fork support, bolt-axis approach and flat battery transport."""
import copy
import json
import hashlib
from pathlib import Path
from . import layout
from ..core import timing
from ..core.kinematics import forward, to_pose
from .planning import line, pose_solutions, duration

OUT = [(.61,0,.40,0),(.8,0,.42,0),(1.,0,.60,0),(1.1,0,.60,0),
       (1.1,0,.60,90),(1.3,0,.60,90),(1.3,0,.80,90),(1.415,0,.95,90),(1.47,-.15,.92,90),
       (1.47,-.25,.92,90),(1.47,-.5,.80,90),(1.47,-.65,.65,90),
       (1.4,-.65,.50,0),(1.4,-.65,.29,0)]
_CACHE = {}


def signature(model,count):
    base=Path(__file__).resolve().parents[1]
    files=(
        base/'cell'/'cell_plan.py',base/'cell'/'collision.py',base/'core'/'coordinates.py',
        base/'core'/'kinematics.py',base/'cell'/'layout.py',base/'core'/'model.py',
        base/'cell'/'planning.py',base/'core'/'simulation.py',base/'cell'/'station.py',
        base/'core'/'timing.py',
    )
    source={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    return hashlib.sha256(json.dumps([source,model.config,layout.public(),count],sort_keys=True).encode()).hexdigest()


def compiled(model,count):
    path=Path(__file__).resolve().parents[2]/'config'/'cell_routes.json'
    if not path.exists():return None
    try:
        entry=json.loads(path.read_text(encoding='utf-8')).get(signature(model,count))
        if not entry:return None
        raw=json.dumps(entry['plan'],sort_keys=True,separators=(',',':'))
        if hashlib.sha256(raw.encode()).hexdigest()!=entry['sha256']:return None
        plan=entry['plan'];plan['r2']={int(k):v for k,v in plan['r2'].items()}
        return plan
    except (ValueError,KeyError,TypeError):return None


def step(start,target,phase,kind='MOVJ',samples=None,bolt=None,action=None,event=None):
    return {'q':target.copy(),'phase':phase,'kind':kind,'samples':samples,'bolt_id':bolt,
            'action':action,'duration':1.3 if action=='bolt' else .3 if event else duration(start,target,samples),
            'line':0,'event':event}


def reverse(steps,start):
    result=[]
    for i in range(len(steps)-1,-1,-1):
        target=steps[i-1]['q'] if i else start
        samples=list(reversed(steps[i]['samples'])) if steps[i]['samples'] else None
        result.append(step(steps[i]['q'],target,'R2 chuyển vùng / tiếp cận','MOVL' if samples else 'MOVJ',samples))
    return result


def build(s,validate=True,force=False):
    key=json.dumps([s.model.config,layout.public(),s.settings['bolt_count']],sort_keys=True)
    if validate and not force:
        if key in _CACHE:return copy.deepcopy(_CACHE[key])
        ready=compiled(s.model,s.settings['bolt_count'])
        if ready:
            _CACHE[key]=ready
            return copy.deepcopy(ready)
    w=s.collision_world
    r1park,r2park=s.q.copy(),s.r2.q.copy()
    result={'park1':r1park,'park2':r2park}
    s.lift=1
    route=[];seed=r1park
    for bolt in s.bolts:
        x,y,z=layout.world_bolt(bolt)
        motions=[]
        for pose,phase in [([x*1000,-350,815,0,0,0],'R1 chuyển vùng'),
                           ([x*1000,y*1000,815,0,0,0],'R1 tiếp cận trục bu lông'),
                           ([x*1000,y*1000,z*1000,0,0,0],'R1 định vị đầu vặn')]:
            samples=line(w,'R1',seed,pose);target=samples[-1]
            # MOVJ in the clear front corridor, MOVL under the pack and at contact.
            kind='MOVJ' if not motions else 'MOVL'
            if kind=='MOVJ' and w.sweep('R1',seed,target,max_step=.02):kind='MOVL'
            item=step(seed,target,phase,kind,samples if kind=='MOVL' else None,bolt['id'])
            motions.append(item);seed=target
        route.extend(motions)
        route.append(step(seed,seed,'R1 xử lý bu lông',bolt=bolt['id'],action='bolt'))
        back=reverse(motions,r1park)
        # Every bolt starts from the same park; no cross-lane shortcuts through forks.
        for item in back:item['bolt_id']=bolt['id'];item['phase']='R1 rút / về vùng trống'
        route.extend(back);seed=r1park
    result['remove']=route
    result['install']=copy.deepcopy(route)
    for item in result['install']:
        if item['action']=='bolt':item['phase']='R1 lắp bu lông'
    for item in result['remove']:
        if item['action']=='bolt':item['phase']='R1 tháo bu lông'
    s.q=r1park.copy();s.lift=0;s.old_at='lift'
    root=pose_solutions(w,'R2',[610,0,290,180,0,0],[0,-.72,.72,0,0,-3.141592653589793])[0]
    outgoing=[]
    for side in (1,-1):
        s.carry='old' if side==1 else 'new'
        s.old_at='r2' if side==1 else 'rack-old'
        s.new_at='rack-new' if side==1 else 'r2'
        seed=root.copy();steps=[]
        for x,y,z,yaw in OUT:
            samples=line(w,'R2',seed,[x*1000,y*side*1000,z*1000,180,0,yaw*side])
            target=samples[-1];steps.append(step(seed,target,'R2 chuyển pin / MOVL','MOVL',samples));seed=target
        outgoing.append(steps)
    old,new=outgoing
    high=max(i for i,p in enumerate(OUT) if p[1]==0)
    # The last centreline waypoint joins the two routes. Empty wrist rotation
    # occurs there, above and behind the rear crossbeam.
    result['r2']={
        4:reverse(old[:-1],root),
        5:old,
        6:reverse(old,root)[:len(old)-high-1]+[step(old[high]['q'],new[high]['q'],'R2 đổi hướng trong vùng trống')]+copy.deepcopy(new[high+1:]),
        7:reverse(new,root)+[step(root,root,'R2 đặt pin lên bàn nâng',event=['new','lift'])]+copy.deepcopy(old[:-1]),
    }
    # Exact endpoint continuity is required; never snap between stages.
    if max(abs(a-b) for a,b in zip(old[-2]['q'],r2park))>1e-5:
        raise ValueError('R2: tư thế đỗ không khớp đầu quỹ đạo.')
    s.old_at,s.new_at,s.carry='vehicle','rack-new',None;s.lift=1
    def check(robot,initial,steps):
        q=initial.copy()
        for item in steps:
            samples=item['samples'] or [q,item['q']]
            if max(abs(a-b) for a,b in zip(samples[0],q))>1e-5:raise ValueError(robot+': quỹ đạo không liên tục.')
            timing.prepare(item,q,s.model,1)
            if validate:
                item['certificate']=w.certify(robot,q,item['q'],item.get('samples'),item.get('timing_curves'))
            q=item['q'].copy()
            if robot=='R2':s.r2.q=q
            else:s.q=q
            if item.get('event'):
                name,where=item['event'];setattr(s,name+'_at',where);s.carry=None
        return q
    check('R1',r1park,result['remove']);s.lift=0;s.old_at='lift'
    for stage in (4,5,6,7):
        check('R2',s.r2.q,result['r2'][stage])
        if stage==4:s.old_at,s.carry='r2','old'
        if stage==5:s.old_at,s.carry='rack-old',None
        if stage==6:s.new_at,s.carry='r2','new'
    s.lift=1;s.new_at='vehicle'
    check('R1',r1park,result['install'])
    for steps in [result['remove'],result['install'],*result['r2'].values()]:
        for i,item in enumerate(steps):item['line']=i
    if validate:_CACHE[key]=copy.deepcopy(result)
    return result
