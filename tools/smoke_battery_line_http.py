"""Smoke test v4.3 using a temporary loopback server without external hardware."""
import json
import time
import urllib.request
import threading
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import RobotServer, Handler

BASE='http://127.0.0.1:8766'

def call(path,data=None,session=None):
    headers={'Content-Type':'application/json'}
    if session:headers['X-Session-ID']=session
    request=urllib.request.Request(BASE+path,data=json.dumps(data).encode() if data is not None else None,headers=headers)
    with urllib.request.urlopen(request,timeout=15) as response:return json.load(response)

def run_checks():
    assert call('/api/health')['version']=='4.3.0'
    session=call('/api/session',{})['session']
    def command(name,**values):return call('/api/control',{'command':name,**values},session)['state']
    state=command('swap_prepare');assert state['station']['prepared']
    command('line_inspection',value='fail');command('speed',value=100)
    command('pendant_ready');command('swap_start')
    started=time.monotonic()
    while time.monotonic()-started<15:
        time.sleep(.1);state=call('/api/tick',{},session)['state']
        if state['line']['rejected']>=1:break
    assert state['line']['rejected']==1 and len(state['line']['reject_items'])==1,state['station']['status']
    assert 'WARNING W01' in state['line']['warning']
    assert state['line']['certificate'] and state['line']['io_map'][0]['input']==1
    print('HTTP API v4.3: session / CHECK (parallel certificate) / fail / servo / START / Warning / reject bin: PASS')
    teach=call('/api/session',{})['session']
    def manual(name,**values):return call('/api/control',{'command':name,**values},teach)['state']
    manual('pendant_mode',value='teach');state=manual('pendant_select',robot='R3')
    assert state['pendant']['io_robot']=='R3' and state['line']['mc']['available'] and 'R3' in state['robots']
    manual('mc_conveyor',value=True)
    started=time.monotonic()
    while time.monotonic()-started<20:
        time.sleep(.1);state=call('/api/tick',{},teach)['state']
        if state['line']['sensor_stop']:break
    assert state['line']['sensor_stop'] and state['pendant']['io']['inputs'][0],'TEACH conveyor must stop at IN#1'
    state=manual('io_set',bank='outputs',index=0,value=True)
    assert state['line']['mc']['ot1']['R3'] and state['robots']['R3']['io']['outputs'][0]
    print('HTTP TEACH: R3 selectable / MC conveyor to IN#1 / OT#1 on R3 controller: PASS')
    with urllib.request.urlopen(BASE) as response:
        assert 'Dây chuyền robot xử lý pin' in response.read().decode()
    print('Served frontend v4 title: PASS')

def main():
    global BASE
    with RobotServer(('127.0.0.1',0),Handler) as server:
        BASE='http://127.0.0.1:'+str(server.server_port)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:run_checks()
        finally:server.shutdown();thread.join()

if __name__=='__main__':main()
