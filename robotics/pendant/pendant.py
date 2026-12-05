"""Held controls and teaching for either arm, in the actual collision checked cell."""
import math
import time
from ..core import coordinates, timing
from ..core.kinematics import from_pose, multiply, inverse, linear_path, to_pose, analytic_solutions, forward, rotation_error, interpolate_transform
from ..core.simulation import Simulation, number


def tool_linear_path(model,start_q,target_q,tool=1):
    if tool==1:return linear_path(model,start_q,forward(model,target_q)[-1])
    start,end=coordinates.tool_frame(model,start_q,0),coordinates.tool_frame(model,target_q,0)
    distance=math.dist([r[3] for r in start[:3]],[r[3] for r in end[:3]])
    angle=math.dist(rotation_error(end,start),[0,0,0])
    count=max(2,math.ceil(distance/.005),math.ceil(angle/math.radians(2)))
    if count>500:raise ValueError('MOVL quá dài; thêm điểm trung gian.')
    samples=[start_q.copy()]
    for i in range(1,count+1):
        tcp=interpolate_transform(start,end,i/count)
        tip=multiply(tcp,from_pose([0,0,coordinates.FLANGE_TO_TIP_MM,0,0,0]))
        samples.append(inverse(model,tip,samples[-1]))
    return samples


class Pendant:
    TIMEOUT = .6
    def __init__(self, station):
        self.s = station
        self.mode, self.robot, self.frame = 'play', 'R1', 'JOINT'
        self.ready, self.enable, self.interlock, self.test, self.high = True, False, False, False, False
        self.inch, self.speed = False, 1
        self.axes, self.manual = {}, False
        self.user = [0., 0., 0., 0., 0., 0.]
        self.heartbeat = time.monotonic()
        self.input_seq=-1
        self.seek=None;self.seeking=False;self.job_cursor=None

    @property
    def engine(self): return self.s.robot_engine(self.robot)

    def hold(self):
        for e in self.s.engines():
            if e.status == 'running': e.status = 'held'
        if self.s.swap_status == 'running': self.s.swap_status = 'held'
        self.axes.clear()
        if self.manual:
            self.engine.clear_motion()
            self.engine.status = 'stopped'
        self.manual = self.test = False
        self.seeking=False

    def release(self, force=False):
        # Releasing the enabling switch (or losing the window) stops TEACH
        # motion only. PLAY/REMOTE keep running; HOLD/STOP/E-STOP use force.
        if force or self.mode == 'teach': self.hold()
        self.enable = self.high = self.interlock = False
        if self.mode == 'teach': self.s.set_servo(False)

    def level(self):
        """Manual speed level per TN p.6: 0 INCH, 1 LOW, 2 MED, 3 HIGH; 4 = HIGH SPEED held."""
        if self.high and self.enable: return 4
        return 0 if self.inch else self.speed+1

    def level_limits(self, level=None):
        m=self.s.model.motion_limits.manual
        level=self.level() if level is None else level
        if level==4:
            return m['high_speed_joint_deg_s'],m['high_speed_cartesian_mm_s'],m['high_speed_rotation_deg_s']
        level=max(1,level)
        return m['joint_deg_s'][level],m['cartesian_mm_s'][level],m['rotation_deg_s'][level]

    def allowed(self):
        if self.mode != 'teach': raise ValueError('Chọn TEACH trước khi điều khiển thủ công.')
        if self.s.estop: raise ValueError('RESET trước khi bật SERVO READY.')
        if self.s.collision_alarm:raise ValueError('RESET báo va chạm trước khi điều khiển.')
        if not self.ready or not self.enable: raise ValueError('Nhấn SERVO READY rồi giữ ENABLE.')
        if self.test: raise ValueError('Nhả TEST START trước khi jog.')
        if self.s.carry: raise ValueError('STOP và hoàn tất bàn giao pin trước khi dạy điểm thủ công.')

    def invalidate_job_for_manual(self):
        if not self.s.code_checked:return
        e=self.s.robot_engine(self.s.code_robot)
        if e.status in ('held','running'):
            raise ValueError('STOP JOB đang HOLD trước khi jog hoặc nhập vị trí.')
        e.clear_motion();e.status='stopped';self.s.code_checked=False

    def transform(self, delta):
        e = self.engine
        current = coordinates.tool_frame(e.model, e.q, e.tool)
        axes = current if self.frame == 'TOOL' else from_pose(self.user if self.frame == 'USER' else [0]*6)
        # Rotate around the TCP, never around the BASE/USER origin.
        inc = from_pose([0,0,0,*delta[3:]])
        r = [[sum(axes[i][k]*inc[k][l]*axes[j][l] for k in range(3) for l in range(3)) for j in range(3)] for i in range(3)]
        target = [[sum(r[i][k]*current[k][j] for k in range(3)) for j in range(3)]+[current[i][3]+sum(axes[i][k]*delta[k]/1000 for k in range(3))] for i in range(3)]+[[0,0,0,1]]
        return multiply(target,from_pose([0,0,coordinates.FLANGE_TO_TIP_MM if e.tool==0 else 0,0,0,0]))

    def jog(self, dt):
        e = self.engine
        m = e.model.motion_limits.manual
        inch = self.inch and not (self.high and self.enable)
        joint, cart, rot = self.level_limits()
        target = e.q.copy()
        if self.frame == 'JOINT':
            amount = m['inch_deg'] if inch else joint*dt
            for axis,sign in self.axes.items(): target[axis] += math.radians(sign*amount)
        else:
            delta=[0.]*6
            for axis,sign in self.axes.items():
                delta[axis]=sign*(m['inch_mm'] if inch else (cart if axis<3 else rot)*dt)
            target = inverse(e.model,self.transform(delta),e.q)
        if not e.model.valid(target): raise ValueError('Đã tới giới hạn khớp.')
        if not inch and dt>0:
            # TEACH reduced speed: the tool point never exceeds teach_tcp_max (250 mm/s).
            a=coordinates.tool_frame(e.model,e.q,e.tool)
            cap=e.model.motion_limits.teach_tcp*1000*.999
            for _ in range(4):
                b=coordinates.tool_frame(e.model,target,e.tool)
                speed=math.dist([r[3] for r in a[:3]],[r[3] for r in b[:3]])/dt*1000
                if speed<=cap:break
                f=cap/speed
                target=[x+(y-x)*f for x,y in zip(e.q,target)]
        # A manual step may retreat after a prior blocked proposal. No teleport.
        guard = e.motion_guard
        issue = guard(e.q,target) if guard else None
        if issue:
            e.collision=issue
            raise ValueError(issue['message'])
        e.q=target;e.collision=None;e.phase='Jog '+self.frame

    def tick(self, dt):
        if self.enable and time.monotonic()-self.heartbeat>self.TIMEOUT:
            self.release();self.s.log('WATCHDOG: mất tín hiệu giữ phím, Servo OFF / HOLD.')
        if self.mode != 'teach': return False
        if self.axes and self.enable and self.ready:
            # Jog distance follows real time, not the poll rate: split long
            # ticks into <= 50 ms sub-steps (bounded at 0.5 s after a stall).
            remaining=min(.5,max(0.,dt))
            try:
                while remaining>1e-9 and self.axes:
                    step=min(.05,remaining);remaining-=step
                    self.jog(step)
            except ValueError as exc:
                self.axes.clear();self.s.log('JOG: '+str(exc))
        if self.manual:
            previous=self.engine.settings['speed']
            self.engine.settings['speed']=100
            try: Simulation.tick(self.engine,dt)
            finally: self.engine.settings['speed']=previous
            if self.engine.status != 'running': self.manual=False
        elif self.seeking and self.enable:
            e=self.s.robot_engine(self.s.code_robot)
            if not e.active and e.steps and e.steps[0].get('deferred'):
                from ..inform.jobs import truth
                n=e.steps[0]['deferred']
                try:
                    item=self.s.code_vm.data_step(e,n) if not n['condition'] or truth(n['condition'],e.io) else self.s.code_vm.data_step(e,{'op':'label','text':'NOP'})
                    e.steps.popleft();e.steps.appendleft(item)
                except ValueError as exc:
                    e.status='held';e.phase=str(exc);self.seeking=False;return True
            speed=self.test_speed(e)
            previous=e.settings['speed'];e.settings['speed']=speed
            try:Simulation.tick(e,dt)
            finally:e.settings['speed']=previous
            if e.collision:self.s.alarm(e.collision)
            elif not e.active and not e.steps:
                e.status='ready';self.seeking=False
                self.job_cursor={'filename':self.seek['filename'],'line':self.seek['next_line']}
                vm=self.s.code_vm;vm.job=self.seek['filename'];vm.pc=self.seek['next_pc'];vm.stack=();vm.pending=False;vm.finished=False
                self.seek=None
        elif self.test and self.enable and self.interlock:
            # Same JOB engine and collision guard as PLAY; release preserves progress.
            self.s.tick_job(dt,teach=True)
        return True

    def test_speed(self,e):
        # TN p.7: FWD/BWD/TEST run at the slower of the programmed speed and
        # the selected manual level (INCH runs at LOW), TCP <= 250 mm/s. The
        # profile is fixed per move; a new level applies from the next move.
        level=max(1,self.level())
        joint,cart,rot=self.level_limits(level)
        limits=dict(joint=(math.radians(joint),)*6,linear=cart/1000,angular=math.radians(rot),teach=True)
        previous=e.active['from'] if e.active else e.q
        for item in ([e.active] if e.active else [])+list(e.steps):
            fixed=item is e.active and item.get('test_profile')
            if not fixed and item.get('test_profile')!=level and not item.get('io') and item['kind'] in ('MOVJ','MOVL'):
                if item is e.active:timing.change_active(item,previous,e.model,e.tool,**limits)
                else:timing.prepare(item,previous,e.model,e.tool,**limits)
                try:item['certificate']=e.validate_step(previous,item)
                except ValueError as exc:
                    self.s.alarm({'message':str(exc),'robot':self.s.code_robot});return 100
                item['test_profile']=level
            previous=item['q']
        e.override_input=e.override_rate=1.
        return 100

    def command(self, data):
        name=data.get('command','')
        if name in ('pendant_enable','pendant_release','pendant_heartbeat','pendant_jog','pendant_high','pendant_interlock','pendant_seek') and 'seq' in data:
            seq=data['seq']
            if type(seq)!=int or not 0<=seq<=9007199254740991:raise ValueError('Số thứ tự phím không hợp lệ.')
            if seq<=self.input_seq:return True
            self.input_seq=seq
        if name=='mode':return self.command({'command':'pendant_mode','value':data.get('value')})
        if name=='servo':return self.command({'command':'pendant_ready','enabled':data.get('enabled')})
        if name=='pendant_control':
            kind,enabled=data.get('kind'),data.get('enabled')
            if kind not in ('remote','interlock') or not isinstance(enabled,bool):raise ValueError('remote/interlock và enabled boolean.')
            return self.command({'command':'pendant_mode','value':'remote' if enabled else 'play'} if kind=='remote' else {'command':'pendant_interlock','enabled':enabled})
        if name in ('home','joints','cartesian','move_point'):
            self.point_command(name,{**data,'space':'cartesian' if name=='cartesian' else 'joint'});return True
        if name=='jog':
            self.allowed()
            axis=data.get('axis')
            if type(axis)!=int or not 0<=axis<6:raise ValueError('Trục jog không hợp lệ.')
            values=list(map(math.degrees,self.engine.q))
            values[axis]+=number(data.get('delta'),-10,10,'Bước khớp')
            self.point_command('joints',{'space':'joint','values':values});return True
        if name=='cartesian_jog':raise ValueError('Dùng pendant_setup và pendant_jog trong TEACH, giữ ENABLE.')
        if name == 'pendant_mode':
            mode=data.get('value')
            if mode not in ('teach','play','remote'): raise ValueError('Chế độ TEACH / PLAY / REMOTE.')
            was_running=any(e.status in ('running','held') for e in self.s.engines()) or self.s.swap_status in ('running','held')
            self.release(True)
            if mode!=self.mode and was_running:
                for e in self.s.engines():e.clear_motion();e.status='stopped'
                self.s.swap_status='stopped';self.s.code_checked=False
            self.ready=False;self.mode=mode
            self.s.set_servo(False)
            self.s.pendant_remote=mode=='remote'
            for e in self.s.engines(): e.mode='teach' if mode=='teach' else 'play'
            return True
        if name == 'pendant_select':
            if data.get('robot') not in self.s.robot_names(): raise ValueError('Chọn '+' / '.join(self.s.robot_names())+'.')
            if self.enable: raise ValueError('Nhả ENABLE trước khi đổi robot.')
            self.robot=data['robot'];return True
        if name == 'pendant_ready':
            if not isinstance(data.get('enabled',True),bool):raise ValueError('enabled phải là boolean.')
            if self.mode=='remote': raise ValueError('REMOTE nhận lệnh qua /api/remote của phiên mô phỏng.')
            if self.s.estop: raise ValueError('Nhấn RESET trước.')
            if self.s.collision_alarm:raise ValueError('Nhấn RESET để nhả báo va chạm trước.')
            self.ready=bool(data.get('enabled',True))
            if not self.ready: self.hold()
            self.s.set_servo(self.ready and (self.enable or self.mode=='play'))
            return True
        if name in ('pendant_enable','pendant_release','pendant_heartbeat'):
            if name=='pendant_release' or name=='pendant_enable' and data.get('enabled') is False:
                self.release();return True
            if name=='pendant_enable':
                if self.mode!='teach': raise ValueError('ENABLE dùng trong TEACH.')
                self.enable=True
                self.s.set_servo(self.ready and not self.s.estop)
            self.heartbeat=time.monotonic();return True
        if name=='pendant_setup':
            if self.axes or self.manual: raise ValueError('Nhả trục trước khi đổi hệ hoặc tốc độ.')
            if 'frame' in data:
                if data['frame'] not in ('JOINT','BASE','TOOL','USER'): raise ValueError('Hệ JOINT / BASE / TOOL / USER.')
                self.frame=data['frame']
            if 'speed' in data: self.speed=int(number(data['speed'],0,2,'Cấp tốc độ'))
            if 'inch' in data:
                if not isinstance(data['inch'],bool): raise ValueError('INCH cần boolean.')
                self.inch=data['inch']
            if 'user' in data:
                p=data['user']
                if not isinstance(p,list) or len(p)!=6: raise ValueError('USER cần XYZ, Rx, Ry, Rz.')
                self.user=[number(v,-2000,2000,'USER') for v in p]
            return True
        if name=='pendant_high':
            if self.manual and (data.get('enabled') is True)!=self.high:
                raise ValueError('HIGH SPEED áp dụng cho jog; nhả trước khi di chuyển tới điểm.')
            self.high=data.get('enabled') is True and self.enable
            return True
        if name=='pendant_interlock':
            self.interlock=data.get('enabled') is True
            self.s.pendant_interlock=False  # modifier, not a global motion lock
            if not self.interlock and self.test: self.hold()
            return True
        if name=='pendant_jog':
            axes=data.get('axes',[])
            if not isinstance(axes,list) or len(axes)>6: raise ValueError('Tối đa sáu trục jog.')
            parsed={}
            for a in axes:
                axis=a.get('axis');sign=a.get('sign')
                if type(axis)!=int or not 0<=axis<6 or type(sign)!=int or sign not in (-1,1): raise ValueError('Trục hoặc chiều jog không hợp lệ.')
                parsed[axis]=sign
            if parsed:
                self.allowed()
                if self.manual: raise ValueError('STOP chuyển động điểm trước khi jog.')
                self.invalidate_job_for_manual()
            self.axes=parsed;self.heartbeat=time.monotonic()
            if parsed and self.inch:
                try: self.jog(0)
                finally: self.axes.clear()
            return True
        if name=='pendant_test':
            if data.get('enabled') is not True:
                if self.test:self.hold()
                return True
            self.allowed()
            if self.seeking or self.seek and self.engine.status=='held':raise ValueError('Hoàn thành FWD/BWD hoặc STOP rồi CHECK trước khi TEST.')
            if not self.interlock: raise ValueError('Giữ INTER LOCK + ENABLE + TEST START.')
            if self.s.program_mode!='code' or not self.s.code_checked: raise ValueError('Mở CODE và CHECK JOB trước TEST START.')
            e=self.s.robot_engine(self.s.code_robot)
            if e.collision: raise ValueError('STOP và CHECK lại JOB sau va chạm.')
            if e.status not in ('ready','held'): raise ValueError('CHECK lại JOB trước khi TEST.')
            e.servo=True;e.single_step=False;e.status='running';self.test=True
            return True
        if name=='pendant_seek':
            if data.get('enabled') is not True:
                if self.seeking:self.hold()
                return True
            self.allowed()
            if self.manual or self.axes or self.test:raise ValueError('Nhả chuyển động khác trước FWD/BWD.')
            if self.s.program_mode!='code' or not self.s.code_checked or not self.s.code_vm:raise ValueError('CODE: CHECK JOB trước FWD/BWD.')
            vm=self.s.code_vm;e=self.s.robot_engine(self.s.code_robot)
            direction=data.get('direction')
            if direction not in (-1,1):raise ValueError('Chiều FWD/BWD không hợp lệ.')
            job=data.get('filename',vm.root);cursor=data.get('line',1)
            if job not in vm.jobs or type(cursor)!=int:raise ValueError('Chọn JOB/dòng đã CHECK.')
            if self.seek and e.status=='held' and self.seek['direction']==direction and self.seek['filename']==job and cursor in (self.seek['cursor'],self.seek['target_line']):
                self.seeking=True;e.status='running';return True
            if e.status in ('running','held'):raise ValueError('Hoàn thành bước đang giữ hoặc STOP rồi CHECK trước khi chọn bước khác.')
            rows=vm.jobs[job]['rows']
            choices=[i for i,n in enumerate(rows) if n['op']=='motion' and (n['line']>=cursor if direction>0 else n['line']<cursor)]
            if not choices:raise ValueError('Không còn dòng MOV theo chiều đã chọn.')
            pc=choices[0] if direction>0 else choices[-1];item=vm.motion(job,pc,e.q)
            e.clear_motion()
            if self.interlock and direction>0:
                for n in rows:
                    if cursor<=n['line']<rows[pc]['line'] and n['op'] in ('arith','din','pulse','simple','output','wait_register'):
                        # Data values are resolved when that line starts, never at CHECK.
                        e.steps.append({'deferred':n,'q':e.q.copy(),'phase':n['text'],'kind':'DATA','duration':.05,'samples':None,'action':None,'bolt_id':None,'line':n['line']-1})
            e.steps.append(item);e.status='running';e.single_step=False;e.servo=True
            self.seek={'filename':job,'direction':direction,'cursor':cursor,'target_line':rows[pc]['line'],'next_line':rows[pc]['line']+1 if direction>0 else rows[pc]['line'],'next_pc':pc+1 if direction>0 else pc}
            self.job_cursor={'filename':job,'line':rows[pc]['line']};self.seeking=True
            return True
        if name.startswith('manual_'):
            self.point_command(name[7:],data);return True
        if name == 'hold':
            self.release(True);return True
        if name in ('stop','reset','estop'):
            self.release(True)
            self.seek=None;self.seeking=False
            if name in ('stop','estop'):self.job_cursor=None
            if name in ('reset','estop'): self.ready=False
        # API callers cannot bypass the TEACH enabling switch using legacy motion.
        if name in ('joints','cartesian','cartesian_jog','jog','home','move_point','start','step','swap_start','swap_step'):
            if self.mode=='teach': raise ValueError('Dùng điều khiển TEACH và giữ ENABLE; START chỉ dùng trong PLAY.')
        return False

    def point_command(self, name, data):
        e=self.engine
        if self.mode!='teach': raise ValueError('Chọn TEACH để sửa điểm.')
        if name in ('teach','rename_point','delete_point'):
            if self.axes or self.manual or self.test: raise ValueError('Dừng chuyển động trước khi sửa điểm.')
            Simulation.command(e,{**data,'command':name});self.s.code_checked=False;return
        if name=='update_point':
            if self.axes or self.manual or self.test: raise ValueError('Dừng chuyển động trước khi sửa điểm.')
            p=next((p for p in e.positions if p['id']==data.get('id')),None)
            if p is None: raise ValueError('Điểm không tồn tại.')
            q=self.target(data)
            metadata=coordinates.point_metadata(e.model,q,e.tool)
            if data.get('form') and data['form']!=metadata['form']: raise ValueError('FORM không khớp tư thế đã chọn.')
            p.update(joints=list(map(math.degrees,q)),tcp=to_pose(coordinates.tool_frame(e.model,q,1)),**metadata)
            self.s.code_checked=False;return
        self.allowed()
        if self.manual or self.axes: raise ValueError('Nhả trục hoặc STOP trước khi đặt vị trí.')
        self.invalidate_job_for_manual()
        kind=data.get('motion','MOVJ')
        if kind not in ('MOVJ','MOVL'): raise ValueError('Chọn MOVJ hoặc MOVL.')
        target=self.target(data) if name in ('joints','cartesian') else e.model.home.copy() if name=='home' else None
        if name=='move_point':
            p=next((p for p in e.positions if p['id']==data.get('id')),None)
            if p is None: raise ValueError('Điểm không tồn tại.')
            if p.get('tool',1)!=e.tool: raise ValueError('Chọn đúng TOOL của điểm trước khi di chuyển.')
            target=list(map(math.radians,p['joints']))
        if target is None: raise ValueError('Lệnh TEACH không hợp lệ.')
        samples=self.linear_to(target) if kind=='MOVL' else None
        if samples and any(max(abs(a-b) for a,b in zip(x,y))>math.radians(20) for x,y in zip(samples,samples[1:])):
            raise ValueError('MOVL đi qua điểm kỳ dị / đổi nhánh IK; thêm điểm trung gian hoặc dùng MOVJ.')
        if samples and max(abs(a-b) for a,b in zip(samples[-1],target))>math.radians(.1):
            raise ValueError('MOVL không đạt đúng FORM / góc khớp đã chọn; dùng MOVJ hoặc thêm điểm trung gian.')
        e.validate_motion(e.q,target,samples)
        e.clear_motion();e.program=[]
        e.queue_motion(target,'TEACH '+kind,kind=kind,samples=samples)
        joint,cart,rot=self.level_limits(max(1,self.speed+1))
        timing.prepare(e.steps[-1],e.q,e.model,e.tool,joint=(math.radians(joint),)*6,linear=cart/1000,angular=math.radians(rot),teach=True)
        e.steps[-1]['certificate']=e.validate_step(e.q,e.steps[-1])
        e.status='running';e.servo=True;self.manual=True

    def linear_to(self,target):
        e=self.engine
        return tool_linear_path(e.model,e.q,target,e.tool)

    def remote(self,data):
        if self.mode!='remote': raise ValueError('Chọn REMOTE trước khi gửi lệnh từ ngoài.')
        if data.get('command') not in ('servo','swap_start','hold','stop','reset','estop'):
            raise ValueError('REMOTE hỗ trợ servo, swap_start, hold, stop, reset, estop trong phiên mô phỏng.')
        self.mode='play';self.s.pendant_remote=False
        try:self.s.command(data)
        finally:self.mode='remote';self.s.pendant_remote=True

    def target(self,data):
        e=self.engine;values=data.get('values')
        if not isinstance(values,list) or len(values)!=6: raise ValueError('Nhập đủ sáu giá trị.')
        if data.get('space','joint')=='joint':
            q=[math.radians(number(v,r['min_deg'],r['max_deg'],'Góc khớp')) for v,r in zip(values,e.model.rows)]
            return q
        pose=[number(v,-2000,2000,'Tọa độ') for v in values]
        target=coordinates.mount_target(e.model,pose,e.tool,'BASE')
        choices=analytic_solutions(e.model,target,e.q)
        form=data.get('form')
        if form: choices=[q for q in choices if coordinates.posture(e.model,q)==form]
        if not choices: raise ValueError('Không có nghiệm IK hợp lệ cho tọa độ / FORM này.')
        return choices[0]

    def snapshot(self):
        return {'mode':self.mode,'robot':self.robot,'frame':self.frame,'ready':self.ready,'enable':self.enable,
                'interlock':self.interlock,'test':self.test,'high':self.high,'speed':self.speed,'inch':self.inch,
                'user':self.user,'level':('INCH','LOW','MED','HIGH','HIGH SPEED')[self.level()],'jogging':bool(self.axes),'manual':self.manual,'seeking':self.seeking,'timeout':self.TIMEOUT}
