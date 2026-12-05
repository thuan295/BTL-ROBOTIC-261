import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {createIndustrialRobot} from '../src/IndustrialRobot.js';

test('R2 adapter bridges flange and palm, and jaws stay attached when open or closed',()=>{
  const scene=new THREE.Scene(),robot=createIndustrialRobot(scene,{gripper:true});
  const frames=Array.from({length:7},()=>new THREE.Matrix4());
  frames[6].makeTranslation(0,0,.18);
  for(const holding of [false,true]){
    robot.update(frames,{holding});scene.updateMatrixWorld(true);
    const bounds=name=>new THREE.Box3().setFromObject(scene.getObjectByName(name));
    const adapter=bounds('gripper-adapter'),flange=bounds('tool-flange'),palm=bounds('gripper-palm'),rail=bounds('gripper-rail');
    assert.ok(adapter.intersectsBox(flange));
    assert.ok(adapter.intersectsBox(palm));
    const fingers=[];scene.traverse(o=>{if(o.name==='gripper-finger')fingers.push(new THREE.Box3().setFromObject(o));});
    assert.equal(fingers.length,2);
    fingers.forEach(box=>assert.ok(box.intersectsBox(rail),'floating jaw'));
  }
});
