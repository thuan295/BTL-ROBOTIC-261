import React, {forwardRef,useEffect,useImperativeHandle,useRef,useState} from 'react';
import {connectionAddress} from './api';
import {robotData} from './PendantTools';
import {commitLine,templates,typeLineDigit,nextPointId,needsPoint,withPoint} from './jobEditor';

const RobotCode=forwardRef(function RobotCode({state,send,locked,onDirty},ref){
  const [source,setSource]=useState(state.code.source),[robot,setRobot]=useState(state.code.robot);
  const [filename,setFilename]=useState(state.code.filename||'MAIN.jbi'),[files,setFiles]=useState([]),[message,setMessage]=useState('');
  const [line,setLine]=useState(1),[instruction,setInstruction]=useState('NOP'),[pending,setPending]=useState(null),[dirty,setDirty]=useState(false);
  const [history,setHistory]=useState([]),[point,setPoint]=useState(null);
  const freshLine=useRef(true);
  const editing=['running','held'].includes(state.code.status)||locked;
  const instructionRef=useRef(null),sourceRef=useRef(null),lineRef=useRef(null),syntaxRef=useRef(null),field=useRef('instruction'),invalidated=useRef(false);
  async function refresh(){try{const r=await fetch(`${connectionAddress()}/api/programs`);if(!r.ok)throw new Error('Không đọc được thư mục JOB.');const data=await r.json();setFiles(data.programs);return data.programs;}catch(e){setMessage(e.message);return [];}}
  useEffect(()=>{refresh();},[]);
  useEffect(()=>{const c=state.code.cursor;if(c?.filename===filename&&c.line){setLine(c.line);setInstruction(source.split('\n')[c.line-1]||'');}},[state.code.cursor?.filename,state.code.cursor?.line]);
  function markDirty(){setDirty(true);onDirty(true);if(state.code.checked&&!invalidated.current){invalidated.current=true;send('code_invalidate');}}
  function edit(value){setSource(value);markDirty();}
  function selectLine(next){const rows=source.split('\n'),selected=Math.max(1,Math.min(rows.length,next));setLine(selected);setInstruction(rows[selected-1]);setPending(null);setPoint(null);}
  function action(value){if(editing)return;setPending(value);setMessage(`${value} dòng ${value==='INSERT'?line+1:line}: kiểm tra buffer rồi ENTER để xác nhận, CANCEL để bỏ.`);}
  async function enter(){if(editing||!pending){if(!pending)setMessage('Chọn INSERT / MODIFY / DELETE trước ENTER.');return;}let text=instruction;
    if(pending!=='DELETE'&&needsPoint(text)){const points=robotData(state,robot).positions,id=nextPointId(points);if(state.pendant?.mode!=='teach'||state.pendant?.robot!==robot||id===null){setMessage(id===null?'Đã đủ 20 điểm P000–P019.':'P* ghi tư thế hiện tại: chọn TEACH và robot '+robot+' trên pendant.');return;}if(!await send('teach',{name:'P'+String(id).padStart(3,'0')}))return;text=withPoint(text,id);}
    const result=commitLine(source,line,text,pending);if(result.error){setMessage(result.error);return;}if(result.source.length>12000){setMessage('JOB tối đa 12000 ký tự.');return;}edit(result.source);setLine(result.line);setInstruction(result.source.split('\n')[result.line-1]||'');setMessage(`Đã ${pending} dòng. CHECK lại trước khi chạy.`);setPending(null);}
  function load(file,navigation=false){if(!navigation){markDirty();setHistory([]);}else setHistory(items=>[...items,{filename,source,line,dirty}]);setSource(file.source);setFilename(file.name);setLine(1);setInstruction(file.source.split('\n')[0]||'');setPending(null);setPoint(null);}
  async function directOpen(back=false){
    if(back){const prev=history.at(-1);if(prev){setFilename(prev.filename);setSource(prev.source);setLine(prev.line);setInstruction(prev.source.split('\n')[prev.line-1]||'');setDirty(prev.dirty);setHistory(h=>h.slice(0,-1));setPoint(null);}return;}
    const text=source.split('\n')[line-1]||'',call=text.match(/(?:CALL|JUMP) JOB:\s*([A-Z][A-Z0-9_-]*)/i),p=text.match(/\bP(\d{3})\b/);
    if(call){const list=await refresh(),file=list.find(f=>f.name===call[1].toUpperCase()+'.jbi');if(file)load(file,true);else setMessage('Không có JOB '+call[1]);}
    else if(p){const points=robotData(state,robot).positions,found=points.find(item=>item.id===Number(p[1]));setPoint(found||null);setMessage(found?`P${p[1]} · TOOL ${String(found.tool??1).padStart(2,'0')}`:`P${p[1]} chưa được TEACH cho ${robot}.`);}
    else setMessage('Chọn CALL/JUMP JOB hoặc MOV Pxxx rồi DIRECT OPEN. SHIFT + DIRECT OPEN quay lại.');
  }
  useImperativeHandle(ref,()=>({seek(){return {filename,line};},key(key){
    if(key==='DIRECT OPEN'||key==='BACK OPEN'){directOpen(key==='BACK OPEN');return;}
    if(key==='INFORM LIST'){if(syntaxRef.current)syntaxRef.current.open=true;syntaxRef.current?.scrollIntoView({block:'nearest'});return;}
    if(['↑','↓','BWD','PAGE','PAGE UP'].includes(key)){selectLine(line+(['↑','BWD'].includes(key)?-1:key==='PAGE'?10:key==='PAGE UP'?-10:1));return;}
    if(key==='SELECT'){selectLine(line);instructionRef.current?.focus();return;}
    if(key==='CANCEL'){setPending(null);setInstruction(source.split('\n')[line-1]||'');setMessage('Đã bỏ thao tác buffer; JOB giữ nguyên.');return;}
    if(key==='AREA'){const order=['instruction','source','line'];field.current=order[(order.indexOf(field.current)+1)%3];({instruction:instructionRef,source:sourceRef,line:lineRef})[field.current].current?.focus();return;}
    if(key==='ENTER'){enter();return;}if(['INSERT','MODIFY','DELETE'].includes(key)){action(key);return;}
    const input=({instruction:instructionRef,source:sourceRef,line:lineRef})[field.current]?.current;
    if(key==='←'||key==='→'){input?.focus();if(input?.type!=='number'){const pos=Math.max(0,Math.min(input.value.length,(input.selectionStart||0)+(key==='←'?-1:1)));input?.setSelectionRange(pos,pos);}return;}
    if(editing)return;if(/^[0-9.\-]$/.test(key)){if(field.current==='line'){selectLine(typeLineDigit(line,key,source.split('\n').length,freshLine.current));freshLine.current=false;return;}const old=field.current==='source'?source:instruction,start=input?.selectionStart??old.length,end=input?.selectionEnd??start,value=old.slice(0,start)+key+old.slice(end);if(field.current==='source')edit(value.slice(0,12000));else setInstruction(value);input?.focus();requestAnimationFrame(()=>input?.setSelectionRange(start+1,start+1));}
  }}));
  async function check(){if(await send('code_check',{robot,source,filename})){setDirty(false);onDirty(false);invalidated.current=false;setHistory([]);setMessage('CHECK đạt. PLAY: READY + START. TEACH: READY + ENABLE + giữ FWD/BWD; TEST thêm INTER LOCK.');}}
  return <section className="robot-code">
    <div className="pendant-section-title">JOB / {filename}<span>{state.code.checked&&!dirty?'CHECK OK':'CẦN CHECK'}</span></div>
    <div className="code-job-status" role="status">{state.code.line?`${state.code.job} · dòng ${state.code.line}`:'Chưa chạy'}{state.code.stack?.length>0&&` · CALL ${state.code.stack.length} mức`}</div>
    <label>Robot đích<select aria-label="Robot chạy JOB code" value={robot} disabled={editing} onChange={e=>{setRobot(e.target.value);markDirty();}}>{Object.keys(state.robots||{R1:1,R2:1}).map(id=><option key={id}>{id}</option>)}</select></label>
    <div className="code-files"><select aria-label="JOB trong thư mục" value="" disabled={editing} onChange={e=>{const file=files.find(f=>f.name===e.target.value);if(file)load(file);}}><option value="">Nạp JOB…</option>{files.map(f=><option key={f.name}>{f.name}</option>)}</select><button disabled={editing} onClick={()=>{edit('NOP\nEND');setFilename('NEW_JOB.jbi');setLine(1);setInstruction('NOP');setPending(null);setHistory([]);}}>JOB mới</button></div>
    <textarea ref={sourceRef} aria-label="Mã điều khiển robot" onFocus={()=>{field.current='source';}} spellCheck={false} maxLength={12000} value={source} disabled={editing} onChange={e=>{setPending(null);edit(e.target.value);}}/>
    <div className="code-buffer-label">BUFFER {pending&&<strong>{pending} → ENTER</strong>}</div>
    <div className="code-files"><input ref={lineRef} aria-label="Số dòng chỉnh sửa" type="number" min="1" max={source.split('\n').length} value={line} disabled={editing} onFocus={()=>{field.current='line';freshLine.current=true;}} onChange={e=>selectLine(Number(e.target.value)||1)}/><input ref={instructionRef} aria-label="Lệnh chỉnh sửa" value={instruction} disabled={editing} onFocus={()=>{field.current='instruction';}} onChange={e=>setInstruction(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'){e.preventDefault();enter();}}}/></div>
    <div className="code-actions">{['INSERT','MODIFY','DELETE'].map(a=><button key={a} aria-pressed={pending===a} disabled={editing} onClick={()=>action(a)}>{a}</button>)}<button disabled={editing||!pending} onClick={enter}>ENTER</button><button disabled={editing||!pending} onClick={()=>{setPending(null);setInstruction(source.split('\n')[line-1]||'');}}>CANCEL</button></div>
    <div className="code-actions"><button disabled={editing} onClick={check}>CHECK / Biên dịch</button><button disabled={editing} onClick={()=>directOpen()}>DIRECT OPEN</button>{history.length>0&&<button onClick={()=>directOpen(true)}>← JOB trước</button>}</div>
    <div className="code-files"><input aria-label="Tên file JOB" value={filename} disabled={editing} onChange={e=>{setFilename(e.target.value);markDirty();}} maxLength={36}/><button disabled={editing} onClick={async()=>{if(await send('code_save',{filename,source})){await refresh();setMessage(`Đã lưu robot_programs/${filename}; CHECK lại trước khi chạy.`);}}}>Lưu .jbi</button></div>
    <p className="pendant-hint" role="status">{message}</p>
    {point&&<div className="code-point">P{String(point.id).padStart(3,'0')} · {point.name}<br/>J: {point.joints.map(v=>v.toFixed(2)).join(', ')}<br/>TOOL {String(point.tool??1).padStart(2,'0')} · {Object.values(point.form||{}).join(' / ')}</div>}
    <details ref={syntaxRef}><summary>INFORM LIST / Chọn lệnh vào buffer</summary><div className="code-templates">{['MOTION','IN/OUT','CONTROL','ARITH'].map(group=><div key={group}><strong>{group}</strong>{templates.filter(t=>t[0]===group).map(([,text])=><button key={text} disabled={editing} onClick={()=>{setInstruction(text);field.current='instruction';instructionRef.current?.focus();setMessage('Lệnh đã vào buffer. Chọn INSERT/MODIFY rồi ENTER.');}}>{text}</button>)}</div>)}</div><p className="pendant-hint">I000–I007, B000–B031, IN/OUT 1–8 là dữ liệu mô phỏng. MOVJ/MOVL dừng chính xác (PL=0). MOVC/MOVS, PL khác 0, UNTIL và phép tính với biến D/R/P chưa hỗ trợ; CHECK báo lỗi.</p></details>
    <div className="code-monitor" aria-label="Dòng code thực thi">{source.split('\n').map((text,i)=><button type="button" key={i} className={line===i+1?'code-selected':''} onClick={()=>selectLine(i+1)} aria-current={state.code.job===filename&&state.code.line===i+1?'step':undefined}><code>{String(i+1).padStart(4,'0')}</code><span>{text||' '}</span></button>)}</div>
    <p className="pendant-hint">FWD: MOV kế tiếp. BWD: MOV trước con trỏ. Nhả phím hoặc ENABLE để HOLD; giữ lại cùng phím để tiếp tục. Mặc định bỏ qua I/O; INTER LOCK + FWD thực thi dữ liệu trước điểm. CODE không đổi chủ sở hữu pin hoặc điều khiển bàn nâng.</p>
  </section>;
});
export default RobotCode;
