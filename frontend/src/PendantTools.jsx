import React, { useEffect, useRef, useState } from 'react';

// Điểm dạy được phân vùng theo DH để không dùng nhầm khi đổi hình học robot.
function storageKey(model,robot='R1') {
  let hash = 2166136261;
  for (const char of JSON.stringify(model.dh)) hash = Math.imul(hash ^ char.charCodeAt(0), 16777619);
  return `edu6r.positions.${hash >>> 0}${robot==='R1'?'':'.'+robot}`;
}
// Joints, coordinates and taught points of one arm (R3 only on the battery line).
export function robotData(state,robot) {
  if (state.robots?.[robot]) return state.robots[robot];
  return robot==='R1' ? {joints:state.joints,coordinates:state.station.r1_coordinates,positions:state.positions}
    : {joints:state.station.r2_joints,coordinates:state.station.r2_coordinates,positions:state.r2_positions};
}

export function loadPositions(model,robot='R1') {
  try { const data = JSON.parse(localStorage.getItem(storageKey(model,robot)) || '[]'); return Array.isArray(data) ? data : []; }
  catch { return []; }
}
export function savePositions(model, positions,robot='R1') {
  try { localStorage.setItem(storageKey(model,robot), JSON.stringify(positions)); return true; }
  catch { return false; }
}

// Khi Python chưa nối, hiện cách chạy thay vì dữ liệu robot giả hoặc spinner vô hạn.
export function ConnectionHelp({ connecting, reconnect }) {
  return <section className="connection-help"><div className="connection-emblem">6R</div><span className="eyebrow">PYTHON CONNECTION</span><h2>{connecting ? 'Đang kết nối trạm robot…' : 'Khởi chạy Python để mở trạm mô phỏng'}</h2><p>Giao diện 3D cần bộ xử lý Python đang chạy trên máy này.</p><ol><li>Mở thư mục dự án chứa file <strong>CHAY_WEBSITE.cmd</strong> (ví dụ <strong>BTL Robot</strong>). Nếu đang có cửa sổ Python cũ, đóng nó trước.</li><li>Nhấp đúp <strong>CHAY_WEBSITE.cmd</strong>. Trình duyệt sẽ mở đúng địa chỉ.</li><li>Giữ cửa sổ server mở trong suốt phiên mô phỏng.</li></ol><div className="launch-command"><span>Hoặc chạy trong terminal</span><code>python tools/launch.py</code></div><p className="connection-note">Live Server chỉ phục vụ giao diện. Khi dùng Live Server, vẫn cần bật Python ở cổng 8765.</p><button className="primary-wide" onClick={reconnect} disabled={connecting}>{connecting ? 'Đang thử kết nối…' : 'Kết nối lại'}</button><small>Trang tự thử lại khi Python sẵn sàng.</small></section>;
}

// Hiển thị bước FSM thực tế; đây không phải bộ thông dịch INFORM đầy đủ.
export function JobProgram({ state, send, locked, motionLocked }) {
  const list = useRef(null);
  useEffect(() => {
    const row = list.current?.querySelector('[aria-current="step"]');
    if (row && list.current) list.current.scrollTop += row.getBoundingClientRect().top - list.current.getBoundingClientRect().top - 65;
  }, [state.current_line]);
  return <section className="job-monitor"><div className="section-kicker">JOB MONITOR <span>{state.program.length} BƯỚC</span></div><div className="program-actions"><button disabled={locked || ['running', 'held'].includes(state.status)} onClick={() => send('preview')}>CHECK IK</button><button disabled={motionLocked || state.status === 'running'} onClick={() => send('step')}>FWD · 1 bước</button></div><div className="program-list" ref={list}>{state.program.length ? state.program.map(row => <div key={row.line} className={state.current_line === row.line ? 'executing' : ''} aria-current={state.current_line === row.line ? 'step' : undefined}><span className="line-number">{String(row.line).padStart(3, '0')}</span><code>{row.kind}</code><span>{row.phase}{row.bolt_id ? ` · B${String(row.bolt_id).padStart(2, '0')}` : ''}</span></div>) : <p>Nhấn CHECK IK để xem chương trình hoặc START để chạy JOB.</p>}</div><p className="field-hint">FWD chạy đến hết một bước rồi HOLD. START chạy liên tục.</p></section>;
}

// Jog BASE/TOOL luôn để Python giải IK và kiểm tra giới hạn.
export function CartesianJog({ send, disabled }) {
  const [frame, setFrame] = useState('BASE');
  const [distance, setDistance] = useState(5);
  return <section className="cartesian-jog"><div className="jog-heading"><span>Jog Cartesian</span><div><select aria-label="Hệ tọa độ Jog" value={frame} onChange={e => setFrame(e.target.value)}><option>BASE</option><option>TOOL</option></select><select aria-label="Bước Jog Cartesian" value={distance} onChange={e => setDistance(Number(e.target.value))}><option value="1">1 mm / 1°</option><option value="5">5 mm / 5°</option><option value="10">10 mm / 10°</option></select></div></div><div className="jog-grid">{['X', 'Y', 'Z', 'Rx', 'Ry', 'Rz'].map((axis, i) => <div key={axis}><span>{axis}</span><button disabled={disabled} aria-label={`Jog ${axis} âm`} onClick={() => send('cartesian_jog', { frame, axis: i, delta: -distance })}>−</button><button disabled={disabled} aria-label={`Jog ${axis} dương`} onClick={() => send('cartesian_jog', { frame, axis: i, delta: distance })}>+</button></div>)}</div></section>;
}

// Lưu đúng tư thế từ Python; FWD tới điểm không sửa JOB pin mặc định.
export function TeachPoints({ state, send, disabled, moveDisabled, stored }) {
  const [name, setName] = useState('');
  return <section className="teach-points"><div className="section-kicker">POSITION REGISTERS <span>{state.positions.length} / 20</span></div><div className="teach-create"><input aria-label="Tên điểm TEACH mới" maxLength={32} value={name} onChange={e => setName(e.target.value)} placeholder="Tên điểm (không bắt buộc)" disabled={disabled}/><button disabled={disabled || state.positions.length >= 20} onClick={async () => { if (await send('teach', { name })) setName(''); }}>＋ TEACH</button></div><p className="field-hint">Bắt đúng TCP và J1–J6 hiện tại. FWD cần MANUAL/TEACH và Servo ON.</p><div className="positions-list">{state.positions.map(point => <div className="position-row" key={point.id}><div className="position-row-top"><code>P{String(point.id).padStart(3, '0')}</code><input aria-label={`Tên điểm P${String(point.id).padStart(3, '0')}`} key={`${point.id}-${point.name}`} defaultValue={point.name} maxLength={32} disabled={disabled} onBlur={e => { if (e.target.value !== point.name) send('rename_point', { id: point.id, name: e.target.value }); }}/></div><div className="point-coordinate">X {(point.base_tcp||point.tcp)[0].toFixed(1)} <span>Y {(point.base_tcp||point.tcp)[1].toFixed(1)}</span> Z {(point.base_tcp||point.tcp)[2].toFixed(1)} mm</div><small className="point-form">BASE · TOOL {String(point.tool??1).padStart(2,'0')} · {point.form?Object.values(point.form).join(' / '):'Điểm cũ'}</small><div className="point-actions"><button disabled={moveDisabled} onClick={() => send('move_point', { id: point.id })}>FWD tới điểm</button><button disabled={disabled} onClick={() => send('delete_point', { id: point.id })} aria-label={`Xóa điểm P${String(point.id).padStart(3, '0')}`}>Xóa</button></div></div>)}{!state.positions.length && <div className="empty-points">Chưa có điểm dạy.<br/>Di chuyển robot rồi nhấn TEACH.</div>}</div><p className={`storage-status ${stored ? '' : 'storage-failed'}`}>{stored ? '● Điểm được lưu tại trình duyệt này theo cấu hình DH.' : '● Không lưu được tại trình duyệt. Điểm chỉ còn trong phiên.'}</p></section>;
}
