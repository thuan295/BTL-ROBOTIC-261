// API nhận diện Python; hỗ trợ cùng origin hoặc Python cổng mặc định khi dùng Live Server.
let sessionId = '';
let apiBase = '';
let queue = Promise.resolve();
let safetySequence=0;
const REQUIRED_VERSION='4.3.0';

export class ApiError extends Error {
  constructor(message, status = 0) { super(message); this.status = status; }
}

// Serialize tick/lệnh; response cũ không được ghi đè kết quả mới.
function enqueue(action) {
  const result = queue.catch(() => {}).then(action);
  queue = result;
  return result;
}

async function fetchJson(url, options = {}, timeoutMs = 4000) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(url, { ...options, signal: controller.signal, cache: 'no-store' });
    const type = response.headers.get('content-type') || '';
    if (!type.includes('application/json')) throw new ApiError('Địa chỉ này đang phục vụ file tĩnh, không phải API Python.', response.status);
    const result = await response.json();
    if (!response.ok) throw new ApiError(result.error || `HTTP ${response.status}`, response.status);
    return result;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    throw new ApiError(error.name === 'AbortError' ? 'Python chưa phản hồi. Kiểm tra cửa sổ chạy server.' : 'Chưa kết nối được Python. Nhấp đúp CHAY_WEBSITE.cmd ở thư mục project và giữ cửa sổ đó mở.');
  } finally { clearTimeout(timeout); }
}

export function connectionAddress() { return apiBase.replace(/\/api$/, ''); }

export function connect() {
  return enqueue(async () => {
    if (location.protocol === 'file:') throw new ApiError('Bạn đang mở file HTML trực tiếp. Hãy nhấp đúp CHAY_WEBSITE.cmd ở thư mục project.');
    const candidates = [`${location.origin}/api`];
    if (['localhost', '127.0.0.1', '[::1]'].includes(location.hostname) && location.port !== '8765') candidates.push('http://127.0.0.1:8765/api');
    let lastError;
    for (const base of candidates) {
      try {
        const health = await fetchJson(`${base}/health`, {}, 1500);
        if (health.app_id !== 'edu6r-ev-workcell') throw new ApiError('Server không phải EDU-6R. Mở website bằng CHAY_WEBSITE.cmd.');
        if (health.version !== REQUIRED_VERSION) throw new ApiError(`Python đang chạy bản ${health.version || 'cũ'}, chưa khớp bản ${REQUIRED_VERSION}. Đóng cửa sổ Python cũ, chạy lại CHAY_WEBSITE.cmd và mở đúng địa chỉ mới; chỉ F5 chưa cập nhật backend.`,409);
        const result = await fetchJson(`${base}/session`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
        apiBase = base;
        sessionId = result.session;
        return result.state;
      } catch (error) { lastError = error; }
    }
    throw lastError;
  });
}

export function request(path, body = {}) {
  return enqueue(async () => {
    if (!apiBase) throw new ApiError('Chưa kết nối Python. Mở CHAY_WEBSITE.cmd rồi nhấn Kết nối lại.');
    const result = await fetchJson(`${apiBase}/${path}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Session-ID': sessionId }, body: JSON.stringify(body),
    }, path === 'control' ? 180000 : 4000);
    return result.state;
  });
}

// Held-key releases/heartbeats must not wait behind a slow CHECK request.
export async function safety(command, values={}) {
  if(!apiBase)return;
  await fetchJson(`${apiBase}/control`, {method:'POST',headers:{'Content-Type':'application/json','X-Session-ID':sessionId},body:JSON.stringify({command,...values,seq:++safetySequence})},2000);
}
