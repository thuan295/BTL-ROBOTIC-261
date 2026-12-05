import test from 'node:test';
import assert from 'node:assert/strict';
import {describeControl} from '../src/controlHelp.js';

const state={servo:true,pendant:{mode:'play',robot:'R1',ready:true},station:{program_mode:'sequence',status:'running',stage:4,stages:['','','','','R2 nhận pin cũ']},code:{checked:true,robot:'R2',filename:'MAIN.jbi'}};
const help=(label,patch={},info={})=>describeControl({label,...info},{...state,...patch});

test('FWD and BWD explain AUTO versus held TEACH movement, not a generic label',()=>{
  assert.match(help('FWD').description,/trọn một công đoạn/);
  assert.match(help('BWD').description,/Không chạy lùi/);
  const teach={pendant:{mode:'teach',robot:'R2'},station:{program_mode:'code'}};
  assert.match(help('FWD',teach).description,/giữ ENABLE.*giữ FWD/);
  assert.match(help('BWD',teach).description,/MOV trước con trỏ/);
  assert.match(help('BWD',teach).description,/Không hoàn tác I\/O/);
});
test('Disabled controls retain instructions and explain the actual blocking state',()=>{
  const result=help('START',{estop:true},{disabled:true});
  assert.match(result.description,/Bắt đầu/);
  assert.match(result.disabledReason,/E-STOP.*RESET/);
  assert.match(help('START',{servo:false},{disabled:true}).disabledReason,/Servo.*OFF/);
  assert.match(help('TEST START',{pendant:{mode:'teach',enable:false,interlock:false}},{disabled:true}).disabledReason,/ENABLE.*INTER LOCK/);
});
test('Context follows the running stage or selected JOB and line',()=>{
  assert.match(help('STOP').context,/Công đoạn 5: R2 nhận pin cũ/);
  assert.match(help('STOP',{station:{program_mode:'code'},code:{robot:'R2',job:'SUB.jbi',line:8}}).context,/R2.*SUB.jbi, dòng 8/);
});
test('Emergency and reset help do not imply restoring the scene or releasing the pack',()=>{
  assert.match(help('E-STOP').description,/trạng thái pin/);
  assert.match(help('RESET').description,/Không tự bật Servo/);
  assert.match(help('Khôi phục cảnh mô phỏng').description,/pin về đầu băng tải/);
});
test('Editing a JOB and editing a variable have different ENTER semantics',()=>{
  assert.match(help('ENTER',{}, {inCode:true}).description,/INSERT\/MODIFY\/DELETE/);
  assert.match(help('ENTER',{}, {inRegisters:true}).description,/giá trị nháp vào biến/);
  assert.match(help('MOVJ P000 VJ=20').description,/chưa thực thi/);
});
test('Speed help distinguishes command override from TEACH speed and timers',()=>{
  assert.match(help('Tốc độ Teach Pendant',{}, {type:'range'}).description,/100%.*TIMER\/PULSE/);
  assert.match(help('Tốc độ Teach Pendant',{pendant:{mode:'teach'}},{type:'range'}).description,/FAST\/SLOW/);
});
