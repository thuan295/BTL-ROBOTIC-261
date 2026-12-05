import React, {useState,useEffect} from 'react';
import {robotData} from './PendantTools';

export default function ManualTeach({state,send,locked}) {
  const p=state.pendant, robot=p.robot, {coordinates:c, joints, positions:points}=robotData(state,robot);
  const [space,setSpace]=useState('joint'),[values,setValues]=useState(joints.map(n=>n.toFixed(2))),[motion,setMotion]=useState('MOVJ');
  const [name,setName]=useState(''),[pointId,setPointId]=useState(null),[form,setForm]=useState(c.form),[user,setUser]=useState(p.user.map(String));
  const moving=p.manual||p.jogging||p.test;
  useEffect(()=>{setValues((space==='joint'?joints:c.tcp).map(n=>n.toFixed(2)));setForm(c.form);setPointId(null);setName('');},[robot,space]);
  function capture(){setValues((space==='joint'?joints:c.tcp).map(n=>n.toFixed(2)));setForm(c.form);}
  function load(point){setPointId(point.id);setName(point.name);setValues((space==='joint'?point.joints:point.base_tcp).map(String));setForm(point.form);}
  const payload={space,values:values.map(Number),motion,...(space==='cartesian'?{form}: {})};
  return <section className="teach-editor">
    <div className="pendant-section-title">TEACH / {robot}<span>{p.frame} · TOOL {String(c.tool).padStart(2,'0')}</span></div>
    <div className="robot-selector">{Object.keys(state.robots||{R1:1,R2:1}).map(id=><button key={id} aria-pressed={robot===id} disabled={locked||p.enable} onClick={()=>{send('pendant_select',{robot:id});setPointId(null);}}>{id} · {{R1:'Đầu vặn',R2:'Kẹp thành phẩm',R3:'Kẹp cấp pin'}[id]}</button>)}</div>
    <p className="pendant-hint">SERVO READY → giữ Space (ENABLE), rồi giữ phím trục để jog. Nhả Space dừng và tắt Servo. INCH: mỗi lần nhấn đi 0.1° / 0.2 mm. Có thể giữ nhiều trục.</p>
    <div className="camera-presets">{['JOINT','BASE','TOOL','USER'].map(frame=><button key={frame} disabled={locked||moving} aria-pressed={p.frame===frame} onClick={()=>send('pendant_setup',{frame})}>{frame}</button>)}<button aria-pressed={p.inch} disabled={locked||moving} onClick={()=>send('pendant_setup',{inch:!p.inch})}>INCH {p.inch?'ON':'OFF'}</button></div>
    {p.frame==='USER'&&<details open><summary>Hệ USER trong BASE (mm / °)</summary><div className="teach-values">{user.map((v,i)=><label key={i}>{['X','Y','Z','Rx','Ry','Rz'][i]}<input aria-label={`USER ${i}`} type="number" value={v} onChange={e=>setUser(a=>a.map((n,k)=>k===i?e.target.value:n))}/></label>)}</div><button disabled={locked||moving} onClick={()=>send('pendant_setup',{user:user.map(Number)})}>Áp dụng USER</button></details>}
    <div className="teach-toolbar"><label>Nhập <select value={space} onChange={e=>{setSpace(e.target.value);setPointId(null);}}><option value="joint">Joint / độ</option><option value="cartesian">ROBOT / BASE · TCP</option></select></label><label>Chuyển động <select value={motion} onChange={e=>setMotion(e.target.value)}><option>MOVJ</option><option>MOVL</option></select></label><button onClick={capture}>Lấy vị trí hiện tại</button></div>
    <div className="teach-values">{values.map((v,i)=><label key={i}>{space==='joint'?['S','L','U','R','B','T'][i]:['X','Y','Z','Rx','Ry','Rz'][i]}<input aria-label={`${robot} nhập ${space} ${i}`} type="number" step="0.1" value={v} onChange={e=>setValues(a=>a.map((n,k)=>k===i?e.target.value:n))}/></label>)}</div>
    {space==='cartesian'&&<div className="teach-form">{[['front',['FRONT','BACK']],['elbow',['UP','DOWN']],['wrist',['FLIP','NOFLIP']]].map(([key,options])=><label key={key}>FORM <select aria-label={`FORM ${key}`} value={form[key]} onChange={e=>setForm(f=>({...f,[key]:e.target.value}))}>{options.map(v=><option key={v}>{v}</option>)}</select></label>)}</div>}
    <button disabled={locked||!p.enable||!p.ready||moving} onClick={()=>send(space==='joint'?'manual_joints':'manual_cartesian',payload)}>Di chuyển tới tọa độ (giữ ENABLE)</button>
    <div className="teach-toolbar"><input aria-label="Tên điểm dạy" maxLength="32" placeholder="Tên điểm" value={name} onChange={e=>setName(e.target.value)}/><button disabled={locked||moving} onClick={()=>send('manual_teach',{name})}>TEACH vị trí hiện tại</button></div>
    <p className="pendant-hint">Điểm lưu riêng cho {robot}, gồm Joint, TCP trong BASE, TOOL và FORM; tự lưu trên trình duyệt. Chọn điểm để xem/sửa, rồi nhấn lưu thay đổi.</p>
    <div className="teach-points">{points.map(point=><div key={point.id} className={pointId===point.id?'selected':''}><button onClick={()=>load(point)}>P{String(point.id).padStart(3,'0')} · {point.name}</button><small>TOOL {point.tool} · {Object.values(point.form||{}).join(' / ')}</small><button disabled={locked||!p.enable||!p.ready||moving} onClick={()=>send('manual_move_point',{id:point.id,motion})}>Đi tới</button><button disabled={locked||moving} onClick={()=>send('manual_delete_point',{id:point.id})}>Xóa</button></div>)}</div>
    {pointId!==null&&<div className="teach-toolbar"><button disabled={locked||moving} onClick={()=>send('manual_update_point',{...payload,id:pointId})}>Lưu tọa độ vào P{String(pointId).padStart(3,'0')}</button><button disabled={locked||moving||!name.trim()} onClick={()=>send('manual_rename_point',{id:pointId,name})}>Đổi tên</button></div>}
  </section>;
}
