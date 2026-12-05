import React from 'react';

export default function CoordinatePanel({ coordinates, robot, send, disabled }) {
  if (!coordinates) return null;
  const c = coordinates;
  const pose = values => values.map(v => Number(v).toFixed(1)).join(' · ');
  return <section className="coordinate-panel" aria-label={`Hệ tọa độ ${robot}`}>
    <label>TCP đang chọn<select aria-label={`Dụng cụ ${robot}`} value={c.tool} disabled={disabled} onChange={e=>send('tool_select',{robot,tool:Number(e.target.value)})}>
      {c.tools.map(t=><option key={t.id} value={t.id}>TOOL {String(t.id).padStart(2,'0')} · {t.name}</option>)}
    </select></label>
    <p><b>ROBOT / BASE:</b> gốc trên trục S, cao {c.origin_height_mm} mm so với mặt lắp đế EDU-6R. Z hướng lên trong hệ đế robot. WORLD dùng để bố trí trạm; R1 trong trạm được gá ngược.</p>
    <dl><dt>BASE · X Y Z / mm</dt><dd>{pose(c.tcp.slice(0,3))}</dd>
      <dt>Rx Ry Rz / °</dt><dd>{pose(c.tcp.slice(3))}</dd>
      <dt>FORM</dt><dd>{Object.values(c.form).join(' / ')}</dd>
      <dt>Work Home · q = 0</dt><dd>{pose(c.home.slice(0,3))} mm</dd>
      <dt>Hướng tại Home</dt><dd>{pose(c.home.slice(3))} °</dd></dl>
    <p>R = Rz · Ry · Rx. TOOL: Z ra khỏi mặt bích, gốc tại TCP. TOOL 01 của EDU-6R cách mặt bích {c.tools[1].offset_mm} mm; TOOL 00 ở mặt bích.</p>
    <p>Điểm ROBOT lưu cả TOOL, FORM và sáu góc khớp. Home, kích thước và chiều khớp giữ theo DH EDU-6R; không áp số liệu MotoMINI.</p>
  </section>;
}
