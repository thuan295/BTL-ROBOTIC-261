// Kiểm thử đường kết nối thực của client: cùng origin, Live Server và lỗi mạng.
import { test } from 'node:test';
import assert from 'node:assert/strict';

const reply = (data, status = 200, type = 'application/json') => new Response(JSON.stringify(data), { status, headers: { 'content-type': type } });
let sequence = 0;
async function freshClient(location) {
  globalThis.location = location;
  return import(`../src/api.js?test=${sequence++}`);
}

test('Live Server tự tìm API Python sau khi origin hiện tại trả HTML', async () => {
  const calls = [];
  globalThis.fetch = async (url, options) => {
    calls.push([url, options]);
    if (url.startsWith('http://127.0.0.1:5500')) return reply({}, 404, 'text/html');
    if (url.endsWith('/health')) return reply({ app_id: 'edu6r-ev-workcell', version:'4.3.0' });
    if (url.endsWith('/session')) return reply({ session: 'session-test', state: { servo: false } });
    return reply({ state: { servo: true } });
  };
  const client = await freshClient({ protocol: 'http:', origin: 'http://127.0.0.1:5500', hostname: '127.0.0.1', port: '5500' });
  assert.deepEqual(await client.connect(), { servo: false });
  assert.equal(client.connectionAddress(), 'http://127.0.0.1:8765');
  await client.request('control', { command: 'servo', enabled: true });
  assert.equal(calls.at(-1)[1].headers['X-Session-ID'], 'session-test');
});

test('file:// được giải thích bằng cách khởi chạy thay vì Failed to fetch', async () => {
  let fetched = false;
  globalThis.fetch = async () => { fetched = true; };
  const client = await freshClient({ protocol: 'file:' });
  await assert.rejects(client.connect(), /CHAY_WEBSITE.cmd/);
  assert.equal(fetched, false);
});

test('Mất Python trả thông báo có hành động cụ thể', async () => {
  globalThis.fetch = async () => { throw new TypeError('Failed to fetch'); };
  const client = await freshClient({ protocol: 'http:', origin: 'http://127.0.0.1:8765', hostname: '127.0.0.1', port: '8765' });
  await assert.rejects(client.connect(), error => error.message.includes('CHAY_WEBSITE.cmd') && !error.message.includes('Failed to fetch'));
});

test('Lỗi nghiệp vụ 400 không biến thành lỗi mất kết nối', async () => {
  globalThis.fetch = async url => url.endsWith('/health') ? reply({ app_id: 'edu6r-ev-workcell', version:'4.3.0' }) : url.endsWith('/session') ? reply({ session: 'x', state: {} }) : reply({ error: 'Góc khớp vượt giới hạn.' }, 400);
  const client = await freshClient({ protocol: 'http:', origin: 'http://localhost:8765', hostname: 'localhost', port: '8765' });
  await client.connect();
  await assert.rejects(client.request('control'), error => error.status === 400 && /giới hạn/.test(error.message));
});

test('Server cũ không được dùng với giao diện mới rồi khiến SPEED vẫn chậm',async()=>{
  let sessionCreated=false;
  globalThis.fetch=async url=>{
    if(url.endsWith('/session'))sessionCreated=true;
    return reply({app_id:'edu6r-ev-workcell',version:'3.4.0'});
  };
  const client=await freshClient({protocol:'http:',origin:'http://127.0.0.1:8765',hostname:'127.0.0.1',port:'8765'});
  await assert.rejects(client.connect(),error=>error.status===409&&/Python cũ.*CHAY_WEBSITE.cmd/.test(error.message));
  assert.equal(sessionCreated,false);
});
