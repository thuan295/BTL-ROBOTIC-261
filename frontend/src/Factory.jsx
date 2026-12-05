import React, { useEffect, useRef, useState } from 'react';
import FactoryScene from './BatteryLineScene';
import RobotCode from './RobotCode';
import CoordinatePanel from './CoordinatePanel';
import Workcell from './Workcell';
import ManualTeach from './ManualTeach';
import {safety} from './api';
import { PendantIO, PendantRegisters } from './PendantData';
import { LineStatus, LaneMonitor, LineIO, MachineController } from './LinePanel';

const statuses = { alarm:'VA CHẠM / RESET', ready: 'SẴN SÀNG', running: 'ĐANG CHẠY', held: 'HOLD', stopped: 'ĐÃ DỪNG', estop: 'DỪNG KHẨN', completed: 'HOÀN TẤT' };
const locations = { vehicle: 'Trên xe', lift: 'Bàn nâng', r2: 'Đầu kẹp R2', 'rack-old': 'Giá trả pin', 'rack-new': 'Giá cấp pin' };
const fmt = n => Number(n).toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 });

// Icon chức năng thống nhất, không phụ thuộc font biểu tượng hoặc tài nguyên Internet.
function Glyph({ name }) {
  const paths = { play: 'm8 5 11 7-11 7Z', hold: 'M8 5v14M16 5v14', stop: 'M6 6h12v12H6Z', reset: 'M4 10a8 8 0 1 1 2 8M4 4v6h6', step: 'm5 5 10 7-10 7ZM19 5v14', check: 'm5 12 4 4L19 6', power: 'M12 3v9M6 5a9 9 0 1 0 12 0', view: 'm3 8 9-5 9 5v9l-9 5-9-5ZM3 8l9 5 9-5M12 13v9' };
  return <svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name] || paths.view}/></svg>;
}

// HMI gồm status area, màn hình JOB/Position và các phím vận hành theo PDF trang 5–8, 54.
export default function Factory({ state, send, locked, dark, offline = false, onTeach, onTheme, onReference, onReconnect, error, onDismissError }) {
  const f = state.station, benchMode=!f.enabled, manualMode=state.pendant.mode==='teach', codeMode = f.enabled && f.program_mode === 'code';
  const status = manualMode ? (state.pendant.manual||state.pendant.jogging||state.pendant.test||state.pendant.seeking?'running':codeMode&&state.code.status==='held'?'held':'ready') : f.status, active = status === 'running', paused = status === 'held';
  const [selected, select] = useState('R1'), [tab, setTab] = useState('job'), [view, setView] = useState('iso');
  const [grid, setGrid] = useState(false), [axes, setAxes] = useState(false), [dh, setDH] = useState(false);
  const [labels, setLabels] = useState(true);
  const [trail,setTrail]=useState(true),[trailReset,setTrailReset]=useState(0);
  const [expanded,setExpanded]=useState(null),[sceneCollapsed,setSceneCollapsed]=useState(false),[pendantCollapsed,setPendantCollapsed]=useState(false);
  const [sceneHeight,setSceneHeight]=useState(600),[pendantWidth,setPendantWidth]=useState(520);
  const consoleRef=useRef(null),splitDrag=useRef(null),splitFrame=useRef(null);
  const [resizing,setResizing]=useState(false),[consoleWidth,setConsoleWidth]=useState(1200);
  const maxPendantWidth=Math.max(360,consoleWidth-378);
  function resizePendant(value){setPendantWidth(Math.max(360,Math.min(maxPendantWidth,value)));}
  useEffect(()=>{
    const element=consoleRef.current;
    const observer=new ResizeObserver(()=>{
      const width=element.getBoundingClientRect().width;setConsoleWidth(width);
      if(width>1100)setPendantWidth(old=>Math.min(old,Math.max(360,width-378)));
    });
    observer.observe(element);return()=>{observer.disconnect();cancelAnimationFrame(splitFrame.current);};
  },[]);
  const program = useRef(null);
  const [floating, setFloating] = useState(false), [position, setPosition] = useState(null);
  const pendantDrag = useRef(null);
  const coord=state.pendant.frame, step=state.pendant.speed;
  const heldAxes=useRef({});
  const [readoutFrame,setReadoutFrame] = useState('BASE'), [collisionVolumes,setCollisionVolumes] = useState(false);
  const c = benchMode ? state.coordinates : f[selected.toLowerCase()+'_coordinates'];
  const [codeDirty, setCodeDirty] = useState(false);
  const p=state.pendant, panelBlocked=p.remote;
  const editor=useRef(null), registers=useRef(null), screen=useRef(null), pendingKey=useRef(null);
  const enable=useRef(false), testing=useRef(false);
  const [enableHeld,setEnableHeld]=useState(false), [shift,setShift]=useState(false);
  const [guide,setGuide]=useState(true), [hint,setHint]=useState(''), [cursor,setCursor]=useState(0);
  const menus=['job','variables','io','robot','config','display','utility','code'];
  const tcp = readoutFrame==='BASE' ? c.tcp : manualMode ? f.r1_coordinates.world_tcp : c.world_tcp;
  const joints = benchMode || selected === 'R1' ? state.joints : f[selected.toLowerCase()+'_joints'];
    const canStart = !manualMode && !state.collision && !panelBlocked && (!codeMode || (state.code.checked && !codeDirty)) && !locked && state.servo && !state.estop && (manualMode ? (state.mode==='play'||paused)&&!active : ['ready','held'].includes(f.status));
  const owner = codeMode ? state.code.robot : f.zone;
  async function chooseMode(value) {
    if(p.mode!=='play'&&!await send('pendant_mode',{value:'play'}))return false;
    if(await send('program_mode',{value})){setTab(value==='code'?'code':'operation');setCodeDirty(false);return true;}
    return false;
  }
  async function teach(next='manual') {if(p.mode!=='teach'&&!await send('pendant_mode',{value:'teach'}))return;setTab(next==='teach'?'points':'manual');}
  async function navigate(key){setTab(key);}
  function jog(axis,sign){heldAxes.current[axis]=sign;safety('pendant_jog',{axes:Object.entries(heldAxes.current).map(([axis,sign])=>({axis:Number(axis),sign}))}).catch(()=>releaseEnable());}
  function releaseJog(axis){delete heldAxes.current[axis];safety('pendant_jog',{axes:Object.entries(heldAxes.current).map(([axis,sign])=>({axis:Number(axis),sign}))}).catch(()=>{});}
  const jogLocked=offline||panelBlocked||!manualMode||!p.ready||!p.enable||state.estop||p.manual||p.test||p.seeking||paused;
  function holdButton(on,off){return {onPointerDown:e=>{e.preventDefault();e.currentTarget.setPointerCapture(e.pointerId);on();},onPointerUp:off,onPointerCancel:off,onLostPointerCapture:off,onKeyDown:e=>{if(!e.repeat&&e.code==='Enter'){e.preventDefault();on();}},onKeyUp:e=>{if(e.code==='Enter'){e.preventDefault();off();}}};}
  // Điều hướng và chỉnh sửa có chung hành vi giữa LCD và bàn phím của tay dạy.
  async function key(value) {
    if(['DIRECT OPEN','INFORM LIST'].includes(value)){
      if(codeMode&&tab==='code'){editor.current?.key(value==='DIRECT OPEN'&&shift?'BACK OPEN':value);return;}
      if(!codeMode && !await chooseMode('code'))return;
      setTab('code');pendingKey.current=value;return;
    }
    if(tab==='variables'){registers.current?.key(value);return;}
    if(codeMode&&['code','job'].includes(tab)){editor.current?.key(value==='PAGE'&&shift?'PAGE UP':value);return;}
    if(value==='CANCEL'){setHint('');navigate('job');return;}
    if(value==='PAGE'||value==='AREA'){screen.current?.scrollBy({top:(shift?-1:1)*(value==='PAGE'?260:100),behavior:'smooth'});return;}
    if(value==='←'||value==='→'){const index=menus.indexOf(tab);navigate(menus[(index+(value==='←'?-1:1)+menus.length)%menus.length]);return;}
    if(value==='↑'||value==='↓'||value==='BWD'){setCursor(i=>Math.max(0,Math.min(f.stages.length-1,i+(value==='↓'?1:-1))));setHint('Con trỏ chỉ xem làn. FWD chạy tới ranh giới đoạn kế tiếp rồi HOLD.');navigate('job');return;}
    if(value==='SELECT'||value==='ENTER')setHint(`Làn ${cursor+1}: ${f.stages[cursor]}`);
  }
  function releaseEnable(){enable.current=false;heldAxes.current={};testing.current=false;setEnableHeld(false);safety('pendant_release').catch(()=>{});}
  function pressEnable(){if(offline||!manualMode)return;enable.current=true;setEnableHeld(true);safety('pendant_enable',{enabled:true}).catch(()=>releaseEnable());}
  function testStart(){testing.current=true;safety('pendant_test',{enabled:true}).catch(error=>{testing.current=false;setHint(error?.message||'TEST cần CODE đã CHECK + ENABLE + INTER LOCK.');});}
  function testEnd(){testing.current=false;safety('pendant_test',{enabled:false}).catch(()=>{});}
  function seekStart(direction){const selection=editor.current?.seek();if(!selection)return;safety('pendant_seek',{enabled:true,direction,...selection}).catch(error=>setHint(error.message));}
  function seekEnd(){safety('pendant_seek',{enabled:false}).catch(()=>{});}
  const seekLocked=offline||p.remote||!manualMode||!p.enable||!p.ready||!codeMode||codeDirty||!state.code.checked||p.manual||p.jogging||p.test;
  useEffect(()=>{select(p.robot);},[p.robot]);
  useEffect(()=>{if(pendingKey.current&&codeMode&&tab==='code'&&editor.current){editor.current.key(pendingKey.current);pendingKey.current=null;}},[codeMode,tab]);
  useEffect(()=>{
    const blur=()=>{if(manualMode||enable.current)releaseEnable();}, visibility=()=>{if(document.hidden&&(manualMode||enable.current))releaseEnable();};
    const down=e=>{const editing=e.target.tagName==='TEXTAREA'||e.target.isContentEditable||(e.target.tagName==='INPUT'&&['text','search','email','password','url','tel'].includes(e.target.type));if(editing&&e.code==='Space')return;if(e.code==='Space'){e.preventDefault();if(!e.repeat)pressEnable();}if(e.key==='Control'&&!e.repeat)safety('pendant_interlock',{enabled:true}).catch(()=>{});if(e.key==='Shift'&&!e.repeat)safety('pendant_high',{enabled:true}).catch(()=>{});};
    const up=e=>{if(e.code==='Space'&&enable.current){e.preventDefault();releaseEnable();}if(e.key==='Control')safety('pendant_interlock',{enabled:false}).catch(()=>{});if(e.key==='Shift')safety('pendant_high',{enabled:false}).catch(()=>{});};
    window.addEventListener('blur',blur);document.addEventListener('visibilitychange',visibility);window.addEventListener('keydown',down);window.addEventListener('keyup',up);
    const timer=setInterval(()=>{if(enable.current)safety('pendant_heartbeat').catch(()=>releaseEnable());},150);
    if(offline&&enable.current)releaseEnable();
    return()=>{clearInterval(timer);window.removeEventListener('blur',blur);document.removeEventListener('visibilitychange',visibility);window.removeEventListener('keydown',down);window.removeEventListener('keyup',up);};
  },[offline,manualMode]);
  function keyboardButton(label, onClick, disabled=false, className='', title='') {
    return <button key={label} aria-label={`${label} Teach Pendant`} className={className} title={title} disabled={disabled} onMouseDown={e=>e.preventDefault()} onClick={onClick}>{label}</button>;
  }

  useEffect(() => {
    // Cuộn riêng vùng JOB để giữ dòng thực thi trong tầm nhìn, không làm nhảy trang web.
    const current = program.current?.querySelector('[aria-current="step"]');
    if (current) program.current.scrollTop += current.getBoundingClientRect().top-program.current.getBoundingClientRect().top-70;
  }, [f.stage, tab]);
  return <section ref={consoleRef} className={`cell-console ${resizing?'panels-resizing':''}`} style={{'--scene-height':sceneHeight+'px','--pendant-width':pendantWidth+'px'}} aria-label="Bảng điều khiển xưởng thay pin">
    <div className="cell-scene-column">
      <div className={`cell-viewport ${expanded==='scene'?'panel-expanded':''} ${sceneCollapsed?'panel-collapsed':''}`}>
        <div className="cell-view-header"><div><span className="cell-live-dot"/><strong>BATTERY PROCESSING LINE</strong><span className="cell-tag">MÔ PHỎNG 6R</span></div><span className="view-readonly">Góc nhìn: {view.toUpperCase()} · đổi trong DISPLAY</span></div>
        <div className="panel-actions"><button onClick={()=>setSceneCollapsed(v=>!v)}>{sceneCollapsed?'Mở cảnh':'Thu gọn cảnh'}</button><button onClick={()=>{setSceneCollapsed(false);setExpanded(v=>v==='scene'?null:'scene');}}>{expanded==='scene'?'Khôi phục cảnh':'Phóng to cảnh'}</button><label>Chiều cao <input aria-label="Chiều cao cửa sổ 3D" type="range" min="300" max="1000" step="20" value={sceneHeight} onChange={e=>setSceneHeight(Number(e.target.value))}/></label></div>
        <div className="cell-scene-wrap">{benchMode?<div className="pendant-bench"><Workcell state={state} dark={dark} view={view==='robot'?'iso':view} gridVisible={grid} axesVisible={axes} dhVisible={dh} trailVisible={axes} connected={!offline}/></div>:<FactoryScene state={state} dark={dark} selected={selected} view={view} grid={grid} axes={axes} dh={dh} labels={labels} collisionVolumes={collisionVolumes} trail={trail} trailReset={trailReset}/>}
          <div className="scene-id"><span>EV / 01</span><strong>{selected === 'R1' ? 'Fastening robot' : selected==='R2'?'Finished product robot':'Infeed robot'}</strong><small>EDU-6R · {selected === 'R1' ? 'Đầu vặn bu lông' : selected==='R2'?'Gắp thành phẩm':'Cấp pin vào đồ gá'}</small></div>
          <div className="scene-legend"><span><i className="r1-dot"/>R1 · Bu lông</span><span><i className="r2-dot"/>R2 · Thành phẩm</span><span><i className="r3-dot"/>R3 · Cấp pin</span></div>
          {(offline || state.estop) && <div className="cell-scene-alert" role="status">{offline ? 'MẤT KẾT NỐI · TƯ THẾ CUỐI CÙNG' : 'EMERGENCY STOP · SERVO OFF'}</div>}
        </div>
        <div className="cell-view-tools"><span>Quan sát 3D · thao tác trong Teach Pendant</span></div>
      </div>
      {/* Bộ chọn robot và readout nằm sát viewport, dữ liệu WORLD được tính tại Python. */}
      {state.line&&!manualMode&&!codeMode&&<LineStatus line={state.line} send={send} locked={locked} offline={offline} remote={p.remote} running={active}/>}
      <div className="robot-readout"><div className="robot-readout-head"><strong className="readout-robot-name">{benchMode?'R1 / THÍ NGHIỆM':`${selected} / FK READOUT`}</strong><span className="readout-source">FK PYTHON <b>{readoutFrame} · TOOL {String(c.tool).padStart(2,'0')} · mm / °</b></span></div><div className="coordinate-frame-switch" role="group" aria-label="Hệ tọa độ hiển thị">{['BASE','WORLD'].map(frame=><button key={frame} aria-pressed={readoutFrame===frame} onClick={()=>setReadoutFrame(frame)}>{frame==='BASE'?'ROBOT / BASE':'WORLD'}</button>)}</div><div className="cell-tcp">{['X','Y','Z','Roll','Pitch','Yaw'].map((axis,i)=><div key={axis}><span>{axis}</span><strong>{fmt(tcp?.[i] ?? 0)}<small>{i<3?'mm':'°'}</small></strong></div>)}</div><div className="cell-joints">{joints.map((q,i)=><span key={i}><b>J{i+1}</b>{fmt(q)}°</span>)}</div></div>
      <div className="cell-transfer-strip"><div><span className="pack-mark fresh"/><span>{(state.line?.packs||[]).length} PIN TRONG DÂY CHUYỀN<small>{(state.line?.packs||[]).map(x=>'#'+x.id).join(' · ')||'—'}</small></span></div><span className="transfer-arrow">→</span><div><span>R3 ∥ R1 ∥ R2<small>Cấp pin · Bu lông · Thành phẩm — chạy song song</small></span></div></div>
    </div>
    {/* Một vỏ Teach Pendant duy nhất: cụm phím trên, LCD có menu trái, bàn phím dưới. */}
    <div className="panel-splitter" hidden={Boolean(expanded)||floating} role="separator" aria-label="Kéo để đổi chiều rộng cảnh 3D và tay dạy" aria-orientation="vertical" aria-valuemin={360} aria-valuemax={maxPendantWidth} aria-valuenow={pendantWidth} tabIndex={0}
      title="Kéo trái/phải để đổi kích thước hai khung. Nhấp đúp để khôi phục."
      onPointerDown={e=>{if(e.button!==0)return;e.preventDefault();splitDrag.current={start:pendantWidth,width:pendantWidth,right:consoleRef.current.getBoundingClientRect().right,max:maxPendantWidth};e.currentTarget.setPointerCapture(e.pointerId);setResizing(true);}}
      onPointerMove={e=>{if(splitDrag.current===null||!e.currentTarget.hasPointerCapture(e.pointerId))return;const drag=splitDrag.current;drag.width=Math.max(360,Math.min(drag.max,drag.right-e.clientX-9));if(splitFrame.current===null)splitFrame.current=requestAnimationFrame(()=>{splitFrame.current=null;if(splitDrag.current)consoleRef.current.style.setProperty('--pendant-width',splitDrag.current.width+'px');});}}
      onPointerUp={e=>{cancelAnimationFrame(splitFrame.current);splitFrame.current=null;if(splitDrag.current)resizePendant(splitDrag.current.width);splitDrag.current=null;setResizing(false);if(e.currentTarget.hasPointerCapture(e.pointerId))e.currentTarget.releasePointerCapture(e.pointerId);}}
      onPointerCancel={()=>{cancelAnimationFrame(splitFrame.current);splitFrame.current=null;if(splitDrag.current)resizePendant(splitDrag.current.width);splitDrag.current=null;setResizing(false);}}
      onLostPointerCapture={()=>{if(splitDrag.current)resizePendant(splitDrag.current.width);splitDrag.current=null;setResizing(false);}}
      onDoubleClick={()=>resizePendant(520)}
      onKeyDown={e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();resizePendant(pendantWidth+(e.key==='ArrowLeft'?24:-24));}else if(e.key==='Home'){e.preventDefault();resizePendant(520);}else if(e.key==='Escape'&&splitDrag.current!==null){cancelAnimationFrame(splitFrame.current);splitFrame.current=null;consoleRef.current.style.setProperty('--pendant-width',splitDrag.current.start+'px');resizePendant(splitDrag.current.start);splitDrag.current=null;setResizing(false);}}}
    ><span aria-hidden="true">↔</span></div>
    <aside className={`cell-pendant tp-device ${floating?'tp-floating':''} ${expanded==='pendant'?'panel-expanded':''} ${pendantCollapsed?'panel-collapsed':''}`} style={floating&&position?position:undefined} aria-label="Teach Pendant duy nhất">
      {pendantCollapsed&&<div className="panel-actions"><button onClick={()=>setPendantCollapsed(false)}>Mở tay dạy</button></div>}
      <div className="tp-control-dock">
      <div className="tp-title" onPointerDown={e=>{if(!floating||e.target.closest('button'))return;const box=e.currentTarget.closest('aside').getBoundingClientRect();pendantDrag.current={x:e.clientX-box.left,y:e.clientY-box.top,w:box.width};e.currentTarget.setPointerCapture(e.pointerId);}} onPointerMove={e=>{const d=pendantDrag.current;if(d)setPosition({left:Math.max(0,Math.min(innerWidth-d.w,e.clientX-d.x)),top:Math.max(0,Math.min(innerHeight-80,e.clientY-d.y))});}} onPointerUp={()=>{pendantDrag.current=null;}} onPointerCancel={()=>{pendantDrag.current=null;}}><strong>Teach Pendant <span>EDU-6R / {manualMode?p.robot:'CELL'}</span></strong><button className="tp-title-action" onClick={()=>setPendantCollapsed(true)}>Thu gọn</button><button className="tp-title-action" onClick={()=>{setPendantCollapsed(false);setExpanded(v=>v==='pendant'?null:'pendant');}}>{expanded==='pendant'?'Khôi phục':'Phóng to'}</button><button onClick={()=>{setFloating(v=>!v);setPosition(null);}}>{floating?'Ghim':'Thả nổi'}</button><span className={state.servo?'tp-led on':'tp-led'}/></div>
      <div className="tp-top-keys"><button className={p.remote?'mode-active':''} disabled={offline} onClick={()=>send('pendant_mode',{value:'remote'})}>REMOTE</button><button className={p.mode==='play'?'mode-active':''} disabled={offline} onClick={()=>send('pendant_mode',{value:'play'})}>PLAY</button><button className={manualMode?'mode-active':''} disabled={offline} onClick={()=>teach()}>TEACH</button><button className="tp-start" disabled={!canStart} onClick={()=>send('swap_start')}>START</button><button className="tp-hold" disabled={offline||!active} onClick={()=>send('hold')}>HOLD</button><button className="tp-stop" aria-label="STOP chương trình" disabled={offline} onClick={()=>send('stop')}>STOP</button><button className="tp-estop" aria-label="Dừng khẩn Teach Pendant" disabled={offline} onClick={()=>send('estop')}>E-STOP</button></div>
      <div className="tp-speed"><span>{manualMode?`TEACH ${p.level||'MED'}`:'PLAY / AUTO'}<small>{manualMode?'FAST / SLOW: INCH → LOW → MED → HIGH · TCP ≤ 250 mm/s':`Hệ số đang áp dụng ${Math.round(f.speed_effective ?? state.settings.speed)}% · hồ sơ chuyển động giới hạn`}</small></span><label>{manualMode?'PLAY':'SPEED'}<input aria-label="Tốc độ Teach Pendant" type="range" min="10" max="100" step="10" disabled={locked||p.remote} value={state.settings.speed} onChange={e=>send('speed',{value:Number(e.target.value)})}/><output>{state.settings.speed}%</output></label></div>
      </div>
      <div className="tp-lcd">
        <div className="tp-status"><span>{coord}</span><span>{state.settings.speed}%</span><span>{p.remote?'REMOTE / VIEW':manualMode?'TEACH / '+p.robot:codeMode?'CODE / '+state.code.robot:'PLAY / CELL'}</span><span className={active?'is-running':''}>{statuses[status]}</span><span className={state.servo?'':'servo-off'}>{state.servo?'SERVO ON':'SERVO OFF'}</span></div>
        <div className="tp-soft-menu">{[['operation','DATA'],['code','EDIT'],['display','DISPLAY'],['utility','UTILITY']].map(([key,label])=><button key={key} onClick={()=>navigate(key)}>{label}</button>)}</div>
        <div className="tp-screen-layout"><nav className="tp-main-menu" aria-label="Menu Teach Pendant">{[['job','JOB'],['variables','VARIABLE'],['io','IN/OUT'],['robot','ROBOT'],['config','SETUP'],['display','DISPLAY'],['utility','UTILITY']].map(([key,label])=><button key={key} aria-pressed={tab===key} onClick={()=>navigate(key)}>{label}</button>)}<button disabled={locked||panelBlocked||active||paused} onClick={()=>chooseMode('code')}>CODE</button></nav>
        <div className="tp-screen-main"><div className="tp-job-title">{manualMode?`${p.robot} / TEACH`:codeMode?'JOB CONTENT / CUSTOM':'JOB CONTENT / BATTERY-LINE'}</div>
        <div className="pendant-tab-body" ref={screen}>
        {/* Hướng dẫn nằm trong LCD, không tạo thêm bảng điều khiển bên ngoài. */}
        {guide&&['job','operation'].includes(tab)&&<section className="tp-guide"><div><strong>BẮT ĐẦU NHANH</strong><button aria-label="Ẩn hướng dẫn Teach Pendant" onClick={()=>setGuide(false)}>×</button></div><p><b>1.</b> PLAY: SERVO READY để bật Servo. <b>2.</b> CHECK kiểm tra IK và va chạm trước khi START; đường cũ chạm vật sẽ bị chặn. <b>3.</b> TEACH: READY + giữ ENABLE để jog; CODE để lập trình.</p><small>HOLD tạm dừng · E-STOP dừng khẩn · sau RESET cần bật lại Servo.</small></section>}
        {p.remote&&<p className="tp-panel-notice">REMOTE: tay dạy chỉ quan sát. Điều khiển ngoài qua POST /api/remote với X-Session-ID của phiên mô phỏng. Chọn PLAY để trở lại tay dạy.</p>}
        {p.interlock&&<p className="tp-panel-notice">INTER LOCK đang giữ: cho phép kết hợp ENABLE + TEST START chạy thử JOB.</p>}
        {tab==='variables'&&<><PendantRegisters ref={registers} io={p.io} send={send} locked={locked||active||p.remote}/><button disabled={locked||panelBlocked||active||paused} onClick={()=>teach('teach')}>POSITION / Điểm dạy R1–R2</button>{codeMode&&<p className="pendant-hint">Điểm {state.code.robot}: {state.code.points.map(point=>`P${String(point.id).padStart(3,'0')}`).join(', ')||'Chưa có điểm'}</p>}</>}
        {tab==='io'&&<><p className="pendant-hint">IN/OUT của bộ điều khiển {p.io_robot||'R1'} (robot đang dạy ở TEACH, robot của JOB ở CODE). IN#1–8 nhận tín hiệu dây chuyền khi tín hiệu đổi. Ở R2/R3, OT#1 đóng/mở đầu kẹp.</p><PendantIO io={p.io} send={send} locked={locked} active={active} remote={p.remote}/></>}
        {manualMode&&['manual','points','operation','job'].includes(tab)&&<><ManualTeach state={state} send={send} locked={locked||p.remote||paused}/><MachineController line={state.line} robot={p.robot} io={p.io} send={send} locked={locked||p.remote} moving={p.manual||p.jogging||p.test}/></>}
        {tab==='points'&&!manualMode&&<section><h3>POSITION REGISTERS</h3><p>Điểm dạy nằm trong chế độ TEACH.</p><button disabled={locked||panelBlocked||active||paused} onClick={()=>teach('teach')}>TEACH / Điểm R1–R3</button></section>}
        {tab==='manual'&&!manualMode&&<button disabled={locked||panelBlocked||active||paused} onClick={()=>teach()}>Mở điều khiển thủ công R1–R3</button>}
        {tab==='robot'&&<section><h3>ROBOT / POSITION</h3><div className="robot-selector" role="group" aria-label="Robot đang quan sát">{['R1','R2','R3'].map(id=><button key={id} aria-pressed={selected===id} disabled={p.enable} onClick={()=>{select(id);send('pendant_select',{robot:id});}}><i className={id==='R1'?'r1-dot':id==='R2'?'r2-dot':'r3-dot'}/><strong>{id}</strong><span>{id==='R1'?'Bu lông':id==='R2'?'Thành phẩm':'Cấp pin'}</span></button>)}</div><p className="pendant-hint">Cả ba robot đều dạy được trong TEACH. R2/R3 gắp/thả bằng OT#1; băng tải và đồ gá điều khiển ở bảng MACHINE CONTROLLER.</p><button disabled={locked||panelBlocked||active||paused} onClick={()=>teach()}>TEACH / Set Position</button><div className="cell-joints">{joints.map((q,i)=><span key={i}>J{i+1} {fmt(q)}°</span>)}</div>{<CoordinatePanel coordinates={c} robot={selected} send={send} disabled={locked||panelBlocked||active||paused}/>}</section>}
        {tab==='display'&&<section><h3>DISPLAY / KHÔNG GIAN 3D</h3><div className="camera-presets">{[['iso','Phối cảnh'],['front','Mặt trước'],['top','Từ trên'],['robot','Cận robot']].map(([key,label])=><button key={key} aria-pressed={view===key} onClick={()=>setView(key)}>{label}</button>)}</div>        <div className="cell-view-tools"><div>{[[grid,setGrid,'Lưới'],[axes,setAxes,'Trục TCP'],[dh,setDH,'Trục DH'],[labels,setLabels,'Nhãn thiết bị'],[trail,setTrail,'Vệt TCP'],[collisionVolumes,setCollisionVolumes,'Vùng va chạm']].map(([value, setter, label]) => <label key={label}><input type="checkbox" checked={value} onChange={e=>setter(e.target.checked)}/>{label}</label>)}</div><span>Kéo xoay · Cuộn zoom</span></div><button onClick={()=>setTrailReset(v=>v+1)}>Xóa vệt TCP</button><button onClick={onTheme}>{dark?'Giao diện sáng':'Giao diện tối'}</button></section>}
        {tab==='utility'&&<section><h3>UTILITY</h3><button onClick={()=>{setGuide(true);navigate('operation');}}>Hướng dẫn bắt đầu</button><button onClick={onReference}>Tài liệu tham khảo</button><button disabled={locked} onClick={onReconnect}>Kết nối lại Python</button><button onClick={()=>setTrailReset(v=>v+1)}>Xóa vệt TCP</button><button onClick={onTheme}>{dark?'Giao diện sáng':'Giao diện tối'}</button><p className="pendant-hint">JOB code và các file .jbi được quản lý trong menu EDIT / CODE. REMOTE nhận điều khiển ngoài qua API phiên mô phỏng; INTER LOCK dùng cùng ENABLE + TEST START. BWD trong TEACH chạy tới MOV trước con trỏ; ở AUTO chỉ xem công đoạn, không đảo chiều chu kỳ thay pin.</p><button disabled={locked||panelBlocked||active||paused} onClick={()=>chooseMode('code')}>Mở JOB CODE</button></section>}

        {codeMode&&<div hidden={!['code','job'].includes(tab)}><RobotCode ref={editor} state={state} send={send} locked={locked||p.remote} onDirty={setCodeDirty}/><MachineController line={state.line} robot={state.code.robot} io={p.io} send={send} locked={locked||p.remote} moving={active}/></div>}{tab==='code'&&!codeMode&&<button disabled={locked||panelBlocked||active||paused} onClick={()=>chooseMode('code')}>Mở JOB CODE / R1–R3</button>}
        {!manualMode&&tab==='config'&&<section><div className="pendant-section-title">CẤU HÌNH TRẠM</div><label>Số bu lông <select aria-label="Số bu lông toàn trạm" disabled={locked||panelBlocked||codeMode||f.status!=='ready'} value={state.settings.bolt_count} onChange={e=>send('station_config',{bolt_count:Number(e.target.value)})}>{[4,6,8].map(n=><option key={n}>{n}</option>)}</select></label><p className="pendant-hint">DH dùng chung cho R1/R2/R3. Sửa config/robot.json rồi F5; Python tự tải lại.</p><table className="dh-table"><thead><tr><th>J</th><th>a/mm</th><th>d/mm</th><th>α/°</th></tr></thead><tbody>{state.model.dh.map((r,i)=><tr key={i}><td>{i+1}</td><td>{r.a_mm}</td><td>{r.d_mm}</td><td>{r.alpha_deg}</td></tr>)}</tbody></table></section>}
        {!manualMode&&tab==='operation'&&<><div className="pendant-section-title">CHUẨN BỊ CHU KỲ <span>{f.prepared?'ĐÃ KIỂM TRA':'CHƯA KIỂM TRA'}</span></div><button className="pendant-prepare" disabled={locked||panelBlocked||active||paused||state.estop||codeMode} onClick={()=>send('swap_prepare')}><Glyph name="check"/>{locked&&!offline?'ĐANG CHECK…':'CHECK IK + VA CHẠM'}</button><button disabled={locked||active||state.estop} onClick={()=>send('scenario_reset')}>Khôi phục cảnh mô phỏng</button><p className="pendant-hint">CHECK kiểm tra đường chuẩn và giữ nguyên tư thế. Khôi phục cảnh đưa robot về vị trí đỗ, pin về đầu băng tải; giữ các điểm dạy và tắt Servo.</p><div className="pendant-checks"><span><i className={state.line?.sensor_stop?'ok':''}/>IN#1 điểm dừng <b>{state.line?.sensor_stop?'Có pin':'Trống'}</b></span><span><i className={(state.line?.packs||[]).some(x=>x.owner==='fixture')?'ok':''}/>Đồ gá <b>{(state.line?.packs||[]).some(x=>x.owner==='fixture')?'Có pin':'Trống'}</b></span><span>Đồ gá: {state.line?.fixture_clamped?'ĐÃ KẸP':'MỞ KẸP'}</span><span><i className={state.line?.safety?.stop?'':'ok'}/>An toàn <b>{state.line?.safety?.stop?'DỪNG BẢO VỆ':'OK'}</b></span></div>{state.line&&<LineIO line={state.line}/>}</>}
        {!manualMode&&!codeMode&&tab==='job'&&<LaneMonitor line={state.line}/>}
      </div></div></div>
        <div className="tp-message" role={error?'alert':'status'}>{error?<><span>{error}</span><button onClick={onDismissError} aria-label="Đóng thông báo Teach Pendant">×</button></>:offline?'Python chưa kết nối':(state.alarm_latched?'ALARM va chạm · RESET trước khi bật Servo.':state.collision?'VA CHẠM: '+state.collision.message+(state.alarm_latched?' · RESET rồi khôi phục / CHECK lại.':' · Nhả trục và chọn chiều tránh vật.'):hint)||(!state.servo?'SERVO OFF · PLAY: SERVO READY. TEACH: READY + giữ ENABLE.':manualMode?state.phase:codeMode?(state.code.line?`Đang thực thi dòng ${state.code.line}`:'CHECK trước khi START / FWD'):(['R3','R1','R2'].map(k=>state.line?.lanes?.[k]?.phase&&`${k}: ${state.line.lanes[k].phase}`).filter(Boolean).join(' | ')||'CHECK IK + VA CHẠM rồi START'))}</div>
      </div>
      <div className="tp-keyboard">
        {keyboardButton('MAIN MENU',()=>{setHint('');navigate('operation');})}{['AREA','PAGE','DIRECT OPEN','SELECT','CANCEL'].map(label=>keyboardButton(label,()=>key(label),locked))}
        {['←','↑','↓','→'].map(label=>keyboardButton(label,()=>key(label)))}<button aria-pressed={shift} onClick={()=>setShift(value=>!value)}>SHIFT</button><button aria-pressed={p.interlock} className={p.interlock?'tp-key-active':''} disabled={locked} {...holdButton(()=>safety('pendant_interlock',{enabled:true}).catch(()=>{}),()=>safety('pendant_interlock',{enabled:false}).catch(()=>{}))}>INTER LOCK</button>
        <button className="tp-green" aria-label="Servo Teach Pendant" disabled={offline||state.estop||p.remote} onClick={()=>send('pendant_ready',{enabled:!p.ready})}>SERVO READY<br/>{p.ready?'ON':'OFF'}</button>
        <button className={`tp-green ${p.enable?'tp-key-active':''}`} aria-label="ENABLE giữ Teach Pendant" aria-pressed={p.enable} disabled={offline||!manualMode} {...holdButton(pressEnable,releaseEnable)}>ENABLE<br/>(giữ / Space)</button>
        <button className="tp-green" disabled={locked||p.jogging||p.manual} onClick={()=>send('pendant_setup',{frame:['JOINT','BASE','TOOL','USER'][(['JOINT','BASE','TOOL','USER'].indexOf(coord)+1)%4]})}>COORD<br/>{coord}</button><button className="tp-green" disabled={locked||p.jogging||p.manual} onClick={()=>{const level=Math.min(3,(p.inch?0:p.speed+1)+1);send('pendant_setup',level===0?{inch:true}:{inch:false,speed:level-1});}}>FAST</button><button className="tp-green" disabled={locked||p.jogging||p.manual} onClick={()=>{const level=Math.max(0,(p.inch?0:p.speed+1)-1);send('pendant_setup',level===0?{inch:true}:{inch:false,speed:level-1});}}>SLOW</button><button className="tp-green" aria-pressed={p.high} disabled={offline||!p.enable} {...holdButton(()=>safety('pendant_high',{enabled:true}).catch(()=>{}),()=>safety('pendant_high',{enabled:false}).catch(()=>{}))}>HIGH SPEED<br/>(giữ / Shift)</button>
        {/* Sáu hàng trục khớp đặt cạnh phím soạn JOB và bàn phím số như ảnh tham khảo. */}
        {['S','L','U','R','B','T'].map((name,i)=><React.Fragment key={name}><button disabled={jogLocked} {...holdButton(()=>jog(i,-1),()=>releaseJog(i))}>{coord==='JOINT'?name:['X','Y','Z','Rx','Ry','Rz'][i]}−</button><button disabled={jogLocked} {...holdButton(()=>jog(i,1),()=>releaseJog(i))}>{coord==='JOINT'?name:['X','Y','Z','Rx','Ry','Rz'][i]}+</button>
          {i===0?<>{keyboardButton('INFORM LIST',()=>key('INFORM LIST'),locked||panelBlocked||(!codeMode&&(active||paused)))}<button className="tp-blue" aria-label="TEST START Teach Pendant" disabled={offline||!manualMode||!p.enable||!p.interlock||!state.code.checked||codeDirty} {...holdButton(testStart,testEnd)}>TEST START<br/>(giữ)</button></>:i===1?<><button aria-label="BWD Teach Pendant" disabled={manualMode?seekLocked:false} {...(manualMode?holdButton(()=>seekStart(-1),seekEnd):{onClick:()=>key('BWD')})}>BWD</button><button aria-label="FWD Teach Pendant" className="tp-blue" disabled={manualMode?seekLocked:!canStart} {...(manualMode?holdButton(()=>seekStart(1),seekEnd):{onClick:()=>send('swap_step')})}>FWD</button></>:i===2?<>{keyboardButton('DELETE',()=>key('DELETE'),locked||active||paused||p.remote||!(tab==='variables'||codeMode&&['code','job'].includes(tab)))}{keyboardButton('INSERT',()=>key('INSERT'),locked||active||paused||p.remote||!codeMode||!['code','job'].includes(tab))}</>:i===3?<>{keyboardButton('MODIFY',()=>key('MODIFY'),locked||active||paused||p.remote||!(tab==='variables'||codeMode&&['code','job'].includes(tab)))}{keyboardButton('ENTER',()=>key('ENTER'),locked||p.remote)}</>:i===4?<>{keyboardButton('POSITION',()=>navigate('robot'))}{keyboardButton('HOME',()=>send('manual_home'),jogLocked)}</>:<>{keyboardButton('STOP',()=>send('stop'),offline||state.estop)}{keyboardButton('RESET',()=>send('reset'),locked)}</>}
          {[['7','8'],['4','5'],['1','2'],['0','.'],['9','6'],['3','-']][i].map(number=>keyboardButton(number,()=>key(number),locked||active||paused||p.remote||!(tab==='variables'||codeMode&&['code','job'].includes(tab))||(tab==='variables'&&number==='.')))}
        </React.Fragment>)}
      </div>
    </aside>
  </section>;
}
