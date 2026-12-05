import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import * as THREE from 'three';
import {createIndustrialRobot} from '../src/IndustrialRobot.js';

test('Physical envelopes contain every rendered robot vertex, including motors, wrist and cables',()=>{
  const python=spawnSync('python',['-B','-c',`
import json
from robotics.core.model import RobotModel
from robotics.cell.station import SwapStation
from robotics.cell.collision import robot_volumes
from robotics.core.kinematics import forward,identity
s=SwapStation(RobotModel())
cases=[]
for robot,q,holding in [('R1',s.model.home,False),('R1',s.q,False),('R2',s.r2.q,False),('R2',[0,-.72,.72,0,0,-3.141592653589793],True)]:
 c,t,p,_=robot_volumes(s.model,q,identity(),robot,holding)
 cases.append(dict(robot=robot,q=q,holding=holding,frames=forward(s.model,q),caps=[dict(a=v.a,b=v.b,r=v.radius) for v in c],boxes=[dict(size=b.size,t=b.transform) for b in t]))
print(json.dumps(cases))
`],{cwd:new URL('../../',import.meta.url),encoding:'utf8'});
  assert.equal(python.status,0,python.stderr);
  const cases=JSON.parse(python.stdout),eps=.00015;
  function inside(p,data){
    for(const b of data.boxes){
      const d=p.map((v,i)=>v-b.t[i][3]);
      if(b.size.every((s,j)=>Math.abs(d.reduce((sum,v,i)=>sum+v*b.t[i][j],0))<=s/2+eps))return true;
    }
    for(const c of data.caps){
      const d=c.b.map((v,i)=>v-c.a[i]),v=p.map((x,i)=>x-c.a[i]);
      const length=d.reduce((a,x)=>a+x*x,0),u=length?Math.max(0,Math.min(1,v.reduce((a,x,i)=>a+x*d[i],0)/length)):0;
      if(Math.hypot(...p.map((x,i)=>x-c.a[i]-u*d[i]))<=c.r+eps)return true;
    }
    return false;
  }
  for(const data of cases){
    const scene=new THREE.Scene(),robot=createIndustrialRobot(scene,{gripper:data.robot==='R2'});
    robot.update(data.frames.map(m=>new THREE.Matrix4().set(...m.flat())),{selected:false,holding:data.holding});
    scene.updateMatrixWorld(true);
    const failures=[];let checked=0;
    scene.traverse(mesh=>{
      if(!mesh.isMesh||!mesh.material?.isMeshStandardMaterial)return;
      const pos=mesh.geometry.attributes.position;
      for(let i=0;i<pos.count;i++){
        const p=new THREE.Vector3().fromBufferAttribute(pos,i).applyMatrix4(mesh.matrixWorld).toArray();checked++;
        if(!inside(p,data)){failures.push({name:mesh.name,type:mesh.geometry.type,p});break;}
      }
    });
    assert.ok(checked>1000);
    assert.equal(failures.length,0,JSON.stringify({robot:data.robot,q:data.q,failures:failures.slice(0,8)}));
  }
});
