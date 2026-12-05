import ControlHelp from './ControlHelp.jsx';
import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import Workcell from './Workcell';
import Factory from './Factory';
import { connect, connectionAddress, request } from './api';
import { CartesianJog, ConnectionHelp, JobProgram, TeachPoints, loadPositions, savePositions } from './PendantTools';
import './styles.css';
import './factory.css';

// Icon SVG nội bộ giúp giao diện chạy offline và giữ thống nhất nét vẽ.
function Icon({ name, size = 18 }) {
  const paths = {
    robot: <><path d="M5 20h14M7 20v-4l5-4-4-5 3-4 6 4-3 4 4 5v4M8 7l-4 4 3 3M11 3l3 1"/><circle cx="12" cy="12" r="2"/></>,
    play: <path d="m8 5 11 7-11 7z"/>, pause: <><path d="M8 5v14M16 5v14"/></>, stop: <rect x="6" y="6" width="12" height="12" rx="1"/>,
    home: <><path d="m3 11 9-8 9 8M6 9v11h12V9M10 20v-7h4v7"/></>, reset: <><path d="M4 10a8 8 0 1 1 1 8M4 4v6h6"/></>,
    power: <><path d="M12 3v9M6 5a9 9 0 1 0 12 0"/></>, settings: <><path d="M4 7h16M4 17h16"/><circle cx="9" cy="7" r="3"/><circle cx="15" cy="17" r="3"/></>,
    hand: <><path d="M8 13V6a2 2 0 0 1 4 0v6-8a2 2 0 0 1 4 0v9-6a2 2 0 0 1 4 0v10c0 4-3 6-7 6-3 0-4-2-6-4l-3-4a2 2 0 0 1 3-2l3 3"/></>,
    cube: <><path d="m12 3 9 5v9l-9 5-9-5V8zM3 8l9 5 9-5M12 13v9M7 5l9 5"/></>,
    book: <><path d="M12 5v16M3 4h5l4 2 4-2h5v15h-5l-4 2-4-2H3z"/></>,
    arrow: <path d="M5 12h14m-5-5 5 5-5 5"/>, chevron: <path d="m9 5 7 7-7 7"/>,
    check: <path d="m5 12 4 4L19 6"/>, close: <path d="m6 6 12 12M6 18 18 6"/>,
    refresh: <><path d="M20 7v5h-5M4 17v-5h5M5 7a8 8 0 0 1 13-2l2 3M4 16l2 3a8 8 0 0 0 13-2"/></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name] || paths.cube}</svg>;
}

const statusNames = { ready: 'Sẵn sàng', running: 'Đang hoạt động', held: 'Tạm dừng', stopped: 'Đã dừng', completed: 'Hoàn thành', estop: 'Dừng khẩn cấp' };
const fmt = (n, digits = 1) => Number(n).toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits });

// Giá trị nhập giữ ở local state; dữ liệu cập nhật từ robot không ghi đè bản nháp đang sửa.
function NumberField({ label, value, unit, onChange, min, max, disabled, step = 1 }) {
  return <label className="number-field"><span>{label}</span><div><input type="number" value={value} min={min} max={max} step={step} disabled={disabled} onChange={e => onChange(e.target.value)} /><span>{unit}</span></div></label>;
}

function App() {
  const [state, setState] = useState(null);
  const [tab, setTab] = useState('auto');
  const [manualType, setManualType] = useState('joint');
  const [joints, setJoints] = useState(Array(6).fill('0'));
  const [pose, setPose] = useState(Array(6).fill('0'));
  const [settings, setSettings] = useState(null);
  const [view, setView] = useState('iso');
  const [grid, setGrid] = useState(true);
  const [axes, setAxes] = useState(true);
  const [trail, setTrail] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const [disconnected, setDisconnected] = useState(false);
  const [referenceOpen, setReferenceOpen] = useState(false);
  const [jogStep, setJogStep] = useState(5);
  const [reconnect, setReconnect] = useState(0);
  const [connecting, setConnecting] = useState(true);
  const [dark, setDark] = useState(() => { try { return localStorage.getItem('edu6r.theme') !== 'light'; } catch { return true; } });
  const [floating, setFloating] = useState(false);
  const [dhVisible, setDhVisible] = useState(false);
  const [motion, setMotion] = useState('MOVJ');
  const [stored, setStored] = useState(true);
  const [floatPosition, setFloatPosition] = useState(null);
  const drag = useRef(null);
  const lastSaved = useRef('');
  const commandBusy = useRef(false);
  const commandCount = useRef(0);

  useEffect(() => {
    let alive = true, timer;
    // Mỗi lần tải trang mở một phiên độc lập; không tự chạy lại chuyển động cũ.
    async function initialize(recovered = false) {
      if (!alive) return;
      setConnecting(true);
      try {
        let initial = await connect();
        const saved = loadPositions(initial.model);
        if (saved.length) initial = await request('control', { command: 'restore_points', positions: saved });
        for(const robot of ['R2','R3']){const points=loadPositions(initial.model,robot);if(points.length&&initial[robot.toLowerCase()+'_positions'])initial=await request('control',{command:'restore_points',robot,positions:points});}
        if (!alive) return;
        setState(initial);
        setSettings({ ...initial.settings });
        setPose((initial.coordinates?.tcp||initial.tcp).map(v => v.toFixed(1)));
        setJoints(initial.joints.map(v => v.toFixed(1)));
        setTab(initial.mode === 'play' ? 'auto' : 'manual');
        setDisconnected(false);
        setConnecting(false);
        setError(recovered ? 'Đã kết nối lại bằng phiên mô phỏng mới. Servo ON; nhấn START khi sẵn sàng.' : '');
        poll();
      } catch (err) {
        if (alive) {
          setError(err.message); setDisconnected(true); setConnecting(false);
          timer = setTimeout(() => initialize(recovered), 2500);
        }
      }
    }
    async function poll() {
      if (!alive) return;
      try {
        const next = await request('tick');
        if (alive) { setState(next); setDisconnected(false); }
      } catch (err) {
        if (alive) {
          setDisconnected(true); setError(err.message);
          timer = setTimeout(() => initialize(true), 1500);
        }
        return;
      }
      if (alive) timer = setTimeout(poll, 40);
    }
    initialize();
    return () => { alive = false; clearTimeout(timer); };
  }, [reconnect]);

  useEffect(() => {
    // Chỉ ghi localStorage khi điểm thay đổi, không ghi ở mỗi tick.
    if (!state) return;
    const signature = JSON.stringify([state.model.dh, state.positions,state.r2_positions,state.r3_positions]);
    if (signature !== lastSaved.current) {
      const r1Saved=savePositions(state.model,state.positions);
      const r2Saved=savePositions(state.model,state.r2_positions||[],'R2');
      const r3Saved=!state.r3_positions||savePositions(state.model,state.r3_positions,'R3');
      setStored(r1Saved&&r2Saved&&r3Saved);
      lastSaved.current = signature;
    }
  }, [state]);
  useEffect(() => { try { localStorage.setItem('edu6r.theme', dark ? 'dark' : 'light'); } catch {} }, [dark]);

  async function send(command, values = {}) {
    // Ref khóa ngay trong event, ngăn double click trước khi React kịp render pending.
    if (commandBusy.current && !['estop','hold','stop','pendant_test_end'].includes(command)) return false;
    commandCount.current += 1;
    commandBusy.current = true;
    setPending(true);
    try {
      const next = await request('control', { command, ...values });
      setState(next);
      setError('');
      return true;
    } catch (err) {
      setError(err.name === 'AbortError' ? 'Yêu cầu quá thời gian. Kiểm tra trạng thái trước khi gửi lại.' : err.message);
      return false;
    } finally {
      commandCount.current -= 1;
      commandBusy.current = commandCount.current > 0;
      setPending(commandBusy.current);
    }
  }

  async function changeTab(nextTab) {
    if (nextTab === 'settings') return setTab(nextTab);
    const mode = nextTab === 'auto' ? 'play' : 'teach';
    if (state.mode !== mode && !await send('mode', { value: mode })) return;
    setTab(nextTab);
  }

  // Mọi ô số đều được kiểm tra trước khi JSON.stringify biến NaN thành null.
  function numericValues(values) {
    if (values.some(v => v === '' || !Number.isFinite(Number(v)))) throw new Error('Nhập đầy đủ giá trị số hợp lệ.');
    return values.map(Number);
  }
  function moveDraft(kind) {
    try { send(kind === 'joint' ? 'joints' : 'cartesian', { values: numericValues(kind === 'joint' ? joints : pose), pose_frame:'BASE', motion: kind === 'joint' ? 'MOVJ' : motion }); }
    catch (err) { setError(err.message); }
  }
  async function saveSettings() {
    try {
      // Speed Override là thiết lập tức thời riêng, không lấy lại giá trị cũ từ bản nháp.
      const keys = ['bolt_count', 'battery_x', 'battery_y', 'battery_yaw'];
      const values = numericValues(keys.map(k => settings[k]));
      await send('settings', Object.fromEntries(keys.map((k, i) => [k, values[i]])));
    } catch (err) { setError(err.message); }
  }

  const running = state?.status === 'running';
  const held = state?.status === 'held';
  const locked = pending || disconnected;
  const editLocked = locked || running || held;
  const motionLocked = locked || !state?.servo || state?.estop;
  const percent = state ? Math.round(state.completed / state.bolts.length * 100) : 0;

  // Kéo tay cầm nổi bằng tiêu đề; các nút không bị bắt pointer để kéo.
  function beginDrag(event) {
    if (!floating || event.target.closest('button')) return;
    const bounds = event.currentTarget.closest('.control-panel').getBoundingClientRect();
    drag.current = { dx: event.clientX - bounds.left, dy: event.clientY - bounds.top, width: bounds.width };
    event.currentTarget.setPointerCapture(event.pointerId);
  }
  function movePendant(event) {
    if (!drag.current) return;
    setFloatPosition({ left: Math.max(0, Math.min(innerWidth - drag.current.width, event.clientX - drag.current.dx)), top: Math.max(0, Math.min(innerHeight - 100, event.clientY - drag.current.dy)) });
  }


  return <div className={`app-shell ${dark ? 'theme-dark' : ''} factory-mode`}>
    {/* Thanh nhận diện và công cụ tài liệu: không điều hướng ra khỏi mô phỏng. */}
    <aside className="rail"><a href="#main" className="brand-mark" aria-label="Đến mô phỏng"><Icon name="robot" size={28}/></a><span className="rail-divider"/><div className="rail-item active" title="Trạm mô phỏng"><Icon name="cube" size={22}/></div><span className="rail-item" title="Tài liệu trong Teach Pendant"><Icon name="book" size={22}/></span><span className="rail-bottom">6R</span></aside>
    <div className="app-body">
      <header className="topbar"><div className="breadcrumb">ROBOTICS LAB <span>/</span> <strong>EV Battery Workcell</strong></div><div className="top-actions"><span className={`connection-dot ${disconnected || !state ? 'offline' : ''}`}/><span title={connectionAddress()}>{disconnected || !state ? 'Python chưa kết nối' : 'Python online'}</span></div></header>
      <main id="main">
        <div className="page-heading"><div><div className="eyebrow">WORKCELL 01 <span>·</span> ELECTRIC VEHICLE</div><h1>Dây chuyền robot xử lý pin<span className="version-tag">6 DOF</span></h1><p>Băng tải kiểm tra pin · R3 cấp phôi · R1 siết bu lông · R2 thu thành phẩm — ba robot chạy song song.</p></div><div className="model-tag"><span className="model-dot"/><div><strong>{state?.model.name || 'EDU-6R'}</strong><span>Robot 6R giả lập</span></div></div></div>

        {/* Thông báo lỗi giữ nguyên cho tới khi xử lý hoặc người dùng đóng. */}
        {error && !state && <div className="alert" role="alert"><span>{error}</span>{disconnected && <button onClick={() => setReconnect(v => v + 1)}>Kết nối lại</button>}<button aria-label="Đóng thông báo" onClick={() => setError('')}><Icon name="close"/></button></div>}
        {!state ? <ConnectionHelp connecting={connecting} reconnect={() => setReconnect(v => v + 1)}/> : <>
          <Factory state={state} send={send} locked={locked} dark={dark} offline={disconnected}
            error={error} onDismissError={() => setError('')}
            onTheme={() => setDark(v => !v)} onReference={() => setReferenceOpen(true)} onReconnect={() => setReconnect(v => v + 1)}
            onTeach={async(nextTab='manual')=>{if(state.station.program_mode==='code'&&!await send('program_mode',{value:'sequence'}))return false;if(state.station.enabled&&!await send('station_mode',{enabled:false}))return false;if(!await send('mode',{value:nextTab==='auto'?'play':'teach'}))return false;setTab(nextTab);return true;}}/>

          {/* Nhật ký giúp theo dõi START/HOLD/STOP và bu lông đã hoàn thành. */}
          <section className="activity-card"><div className="activity-title"><h2>Nhật ký vận hành</h2><span>SESSION LOG</span></div><div className="log-list" aria-live="polite">{state.logs.slice(0, 4).map((item, i) => <div key={`${item.time}-${i}`}><time>{item.time}</time><span className="log-dot"/><span>{item.message}</span></div>)}</div></section>
          <footer className="page-footer"><span>EDU-6R <b>·</b> EV Battery Robot Simulator</span><span>Mô phỏng học tập <b>·</b> {state.station?.enabled ? '3 robot / 2 băng tải' : 'Thí nghiệm R1'} / {state.bolts.length} bu lông</span></footer>
        </>}
      </main>
    </div>

    <ControlHelp state={state} offline={disconnected} busy={pending}/>
    {/* Hộp tham khảo nêu nguồn và giới hạn mô hình, không chạy lệnh từ tài liệu PDF. */}
    {referenceOpen && <div className="modal-backdrop" onClick={() => setReferenceOpen(false)}><section className="reference-modal" role="dialog" aria-modal="true" aria-label="Tài liệu và mô hình" onClick={e => e.stopPropagation()}><button className="modal-close" aria-label="Đóng tài liệu" onClick={() => setReferenceOpen(false)}><Icon name="close"/></button><div className="eyebrow">TÀI LIỆU & MÔ HÌNH</div><h2>Từ thí nghiệm đến mô phỏng</h2><p>Tài liệu chính: <strong>All_TN-Robot.pdf</strong> — Thí nghiệm Kỹ thuật robot, Bộ môn Điều khiển Tự Động, ĐHBK TP.HCM, T8/2023.</p><dl><dt>PDF trang 5–6 · Bài 1</dt><dd>TEACH/PLAY, START, HOLD, Servo, Emergency Stop, chọn hệ tọa độ và phím trục.</dd><dt>PDF trang 54, 56–57 · Bài 4</dt><dd>Giao diện điều khiển, Set/Get Position, Home, đọc góc khớp và xây dựng động học thuận.</dd><dt>HUONG_DAN_SU_DUNG · dự án tham khảo</dt><dd>SERVO READY + ENABLE giữ, jog JOINT/BASE/TOOL/USER, INCH và điểm ROBOT lưu TOOL/FORM. TEACH dùng được cho cả R1 và R2 trong cảnh xưởng.</dd><dt>Mô hình EDU-6R</dt><dd>Sáu khớp quay theo DH tiêu chuẩn, thông số giả lập. Có thể sửa kích thước, offset và giới hạn trong config/robot.json.</dd></dl><p className="reference-note">Mô phỏng MOVJ/MOVL, ba robot và dây chuyền phân loại pin. Đã kiểm tra va chạm hình học cho tay robot, dụng cụ, pin và khung đỡ. Chưa tính lực, mô-men, tải trọng hoặc điều khiển robot thật.</p><button className="primary-wide" onClick={() => setReferenceOpen(false)}>Trở lại trạm mô phỏng<Icon name="arrow"/></button></section></div>}
  </div>;
}

// Mount duy nhất; cleanup trong Workcell và polling đảm bảo có thể bật StrictMode khi phát triển.
createRoot(document.getElementById('root')).render(<App/>);
