import test from 'node:test';
import assert from 'node:assert/strict';
import {commitLine} from '../src/jobEditor.js';
test('INSERT commits after the cursor; ENTER with no selected operation keeps the source',()=>{
  const source='NOP\nMOVJ P000 VJ=20\nEND';
  assert.equal(commitLine(source,1,'TIMER T=1',null).source,source);
  assert.deepEqual(commitLine(source,1,'TIMER T=1','INSERT'),{source:'NOP\nTIMER T=1\nMOVJ P000 VJ=20\nEND',line:2});
});
test('MODIFY and DELETE operate on the selected line and leave a valid cursor',()=>{
  assert.deepEqual(commitLine('NOP\nEND',2,'RET','MODIFY'),{source:'NOP\nRET',line:2});
  assert.deepEqual(commitLine('NOP\nEND',2,'ignored','DELETE'),{source:'NOP',line:1});
});
import {typeLineDigit,nextPointId,needsPoint,withPoint} from '../src/jobEditor.js';
test('INSERT after END is rejected (TN p.14) and the source is unchanged',()=>{
  const r=commitLine('NOP\nEND',2,'NOP','INSERT');
  assert.equal(r.source,'NOP\nEND');assert.ok(r.error);
  assert.equal(commitLine('NOP\nEND',1,'TIMER T=1','INSERT').source,'NOP\nTIMER T=1\nEND');
});
test('line-number digits replace after focus and restart when out of range',()=>{
  assert.equal(typeLineDigit(1,'3',20,true),3);
  assert.equal(typeLineDigit(1,'2',20,false),12);
  assert.equal(typeLineDigit(12,'5',20,false),5);
  assert.equal(typeLineDigit(4,'x',20,false),4);
});
test('P* records the next free position variable',()=>{
  assert.equal(nextPointId([{id:0},{id:2}]),1);
  assert.ok(needsPoint('MOVJ P* VJ=20'));assert.ok(!needsPoint('MOVJ P001 VJ=20'));
  assert.equal(withPoint('MOVL P* V=100',7),'MOVL P007 V=100');
});
