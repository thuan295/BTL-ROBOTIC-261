import React from 'react';

// Operator panel of the parallel battery line: inspection input, safety,
// bin exchange, takt and device I/O. All values come from the Python snapshot.
const ownerText = {belt:'Băng tải',R3:'Đầu kẹp R3',fixture:'Đồ gá',R2:'Đầu kẹp R2'};
const laneOrder = ['CONV','R3','FIX','R1','R2'];
const tokenText = {at_stop:'pin tại điểm dừng',pick_clear:'R3 nhấc pin',fixture_free:'đồ gá trống',part_placed:'pin đã đặt',
  clamped:'đã kẹp',bolted:'siết xong',unclamped:'đã mở kẹp','?bin_ok':'thùng còn chỗ',FEED:'bộ cấp bu lông'};

export function laneRows(line) {
  return laneOrder.filter(k=>line?.lanes?.[k]).map(k=>({key:k,...line.lanes[k]}));
}

export function LineStatus({ line, send, locked, offline, remote, running }) {
  if (!line) return null;
  const safety = line.safety || {}, takt = line.takt || {};
  return <section className="line-inspection" aria-label="Dây chuyền pin song song">
    <div><strong>DÂY CHUYỀN SONG SONG</strong><small>Thành phẩm {line.accepted} · Loại {line.rejected} · Thùng {line.bin_items?.length ?? 0}/{line.bin_capacity}</small></div>
    <div className="line-quality"><span>Kết quả cảm biến kiểm tra (mô phỏng) cho pin kế tiếp:</span>
      <button aria-pressed={line.next_inspection==='pass'} disabled={offline||remote} onClick={()=>send('line_next_quality',{value:'pass'})}>Đạt</button>
      <button aria-pressed={line.next_inspection==='fail'} disabled={offline||remote} onClick={()=>send('line_next_quality',{value:'fail'})}>Lỗi</button></div>
    <div className="line-counts"><span>Takt TB <b>{takt.average ?? '—'} s</b></span><span>Lý thuyết <b>{takt.nominal ?? '—'} s</b></span><span>Năng suất <b>{takt.per_hour ?? '—'} pin/h</b></span></div>
    <div className="line-quality">
      <button aria-pressed={safety.door_closed===false} disabled={offline} onClick={()=>send('safety_input',{name:'door',value:safety.door_closed===false})}>{safety.door_closed===false?'Đóng cửa an toàn':'Mở cửa an toàn'}</button>
      <button aria-pressed={safety.curtain_clear===false} disabled={offline} onClick={()=>send('safety_input',{name:'curtain',value:safety.curtain_clear===false})}>{safety.curtain_clear===false?'Giải phóng màn sáng':'Che màn sáng'}</button>
      <button disabled={offline||!safety.stop} onClick={()=>send('safety_reset')}>XÁC NHẬN AN TOÀN</button></div>
    <div className="line-quality">
      <button disabled={offline||line.bin_exchange!==null} onClick={()=>send('bin_exchange')}>{line.bin_exchange!==null?`Đang đổi thùng ${line.bin_exchange}s`:'Đổi thùng thành phẩm'}</button>
      <label><input type="checkbox" checked={Boolean(line.auto_bin_exchange)} disabled={offline||locked} onChange={e=>send('line_option',{auto_bin:e.target.checked})}/>Tự đổi thùng</label>
      <button disabled={offline||!running} onClick={()=>send('torque_ng')} title="Bu lông kế tiếp báo lực siết NG → HOLD, START để siết lại">Mô phỏng lực siết NG</button></div>
    {line.warning&&<p className="line-warning" role="alert">{line.warning}</p>}
    <div className="line-counts">{(line.packs||[]).map(p=><span key={p.id}>#{p.id} <b>{ownerText[p.owner]||p.owner}</b>{p.owner==='fixture'?` · ${p.bolts.filter(Boolean).length}/${p.bolts.length} bu lông`:''}</span>)}</div>
  </section>;
}

export function LaneMonitor({ line }) {
  const rows = laneRows(line);
  return <><div className="pendant-section-title">SEQUENCE MONITOR <span>{rows.length} LÀN SONG SONG</span></div>
    <ol className="pendant-job">{rows.map(r=><li key={r.key} aria-current={r.state==='run'?'step':undefined} className={r.state==='run'?'':'done'}>
      <code>{r.key}</code><span>{r.label}: {r.phase||'—'}{r.waiting?` · CHỜ ${tokenText[r.waiting]||r.waiting}`:''}{r.cycle!==undefined?` · chu kỳ ${r.cycle+1}`:''}</span></li>)}</ol>
    <p className="pendant-hint">Mỗi làn chạy song song và chỉ đi tiếp khi nhận tín hiệu liên động (token). CHECK đã chứng nhận mọi cặp đoạn có thể chạy cùng lúc không va chạm. FWD chạy tới ranh giới đoạn kế tiếp của bất kỳ làn nào rồi HOLD.</p></>;
}

export function LineIO({ line }) {
  if (!line?.io_map) return null;
  return <section><div className="pendant-section-title">I/O THIẾT BỊ <span>IN#1–8 (sequence)</span></div>
    <table className="dh-table"><thead><tr><th>IN</th><th>Tín hiệu</th><th>Mức</th><th>Tham chiếu</th></tr></thead>
      <tbody>{line.io_map.map(r=><tr key={r.input}><td>#{r.input}</td><td>{r.label}</td><td>{r.value?'ON':'OFF'}</td><td>{r.ref}</td></tr>)}</tbody></table></section>;
}

// TEACH / JOB CODE only: the machine controller runs the conveyor on its own
// Start/Stop (All_TN-Robot.pdf p.26) and OT#1 opens/closes the selected arm's
// gripper (huong_dan_thi_nghiem_robot.pdf p.3, p.6).
export function MachineController({ line, robot, io, send, locked, moving }) {
  const mc = line?.mc;
  if (!mc?.available) return null;
  const gripper = robot === 'R2' || robot === 'R3';
  const ot1 = Boolean(io?.outputs?.[0]), held = Boolean(io?.inputs?.[5]);
  const fixturePack = (line.packs || []).some(x => x.owner === 'fixture');
  return <section className="machine-controller" aria-label="Machine Controller thủ công">
    <div className="pendant-section-title">MACHINE CONTROLLER <span>TEACH / JOB CODE</span></div>
    {gripper && <div className="line-quality">
      <button aria-pressed={ot1} disabled={locked || moving} onClick={() => send('io_set', { bank: 'outputs', index: 0, value: !ot1 })}>OT#1 kẹp {robot}: {ot1 ? 'ĐÓNG → bấm để MỞ' : 'MỞ → bấm để ĐÓNG'}</button>
      <span><i className={held ? 'ok' : ''} />IN#6 {held ? 'đang giữ pin' : 'không có pin'}</span></div>}
    {gripper && <p className="pendant-hint">Gắp: đưa đầu kẹp chúc thẳng xuống ngay trên pin (lệch ngang &lt; 13 mm, cao −2..+4 mm so với điểm gắp, xoay ≤ 5°), rồi bật OT#1. Thả: hạ pin xuống đồ gá (đang mở), điểm dừng băng tải hoặc ô thùng kế tiếp, rồi tắt OT#1. Ở chỗ khác kẹp không mở (W05) để pin không rơi.</p>}
    <div className="line-quality">
      <button aria-pressed={mc.conveyor} disabled={locked} onClick={() => send('mc_conveyor', { value: !mc.conveyor })}>{mc.conveyor ? 'STOP băng tải (DI_1)' : 'START băng tải (DI_0)'}</button>
      <button aria-pressed={mc.clamp} disabled={locked} onClick={() => send('mc_clamp', { value: !mc.clamp })}>{mc.clamp ? 'MỞ KẸP đồ gá' : 'KẸP đồ gá'}</button></div>
    <div className="pendant-checks">
      <span><i className={line.conveyor_running ? 'ok' : ''} />Băng tải <b>{line.conveyor_running ? 'Đang chạy' : mc.conveyor ? 'Dừng tại cảm biến' : 'Dừng'}</b></span>
      <span><i className={line.sensor_stop ? 'ok' : ''} />IN#1 điểm dừng <b>{line.sensor_stop ? 'Có pin' : 'Trống'}</b></span>
      <span><i className={fixturePack ? 'ok' : ''} />IN#3 đồ gá <b>{fixturePack ? 'Có pin' : 'Trống'}</b></span>
      <span>Đồ gá <b>{line.fixture_clamped ? 'ĐÃ KẸP' : line.fixture_progress > 0 ? 'Đang chạy' : 'MỞ'}</b></span></div>
    <p className="pendant-hint">START băng tải: pin mới vào, qua cảm biến kiểm tra (chọn Đạt/Lỗi ở bảng dưới cảnh 3D) rồi dừng ở chặn cuối, bật IN#1. Khi robot nhấc pin khỏi cảm biến, băng tải tự đưa pin kế tiếp. Băng tải dừng nếu pin sắp chạm R3 đang hạ thấp. Sau khi tập, vào DATA → Khôi phục cảnh trước khi CHECK AUTO.</p>
  </section>;
}
