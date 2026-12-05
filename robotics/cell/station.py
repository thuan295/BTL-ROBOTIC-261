"""Điều phối trạm thay pin: R1 bu lông, bàn nâng và R2 vận chuyển pin."""
import math
import re
import copy
from types import SimpleNamespace

from ..core.simulation import Simulation
from ..inform.robot_program import compile_job
from ..inform.jobs import JobProgram, filename as job_filename
from pathlib import Path
from ..core.kinematics import forward, from_pose, inverse, multiply, to_pose
from .collision import CollisionWorld, cell_obstacles
from ..core import coordinates, timing
from . import layout, cell_plan
from ..pendant.pendant import Pendant
from .planning import pose_solutions
from .cell_plan import build as build_cell_plan


STAGES = ['Kiểm tra điều kiện', 'Đỡ pin cũ', 'R1 tháo bu lông', 'Hạ pin cũ',
          'R2 nhận pin cũ', 'R2 cất pin cũ', 'R2 lấy pin mới', 'R2 cấp pin mới',
          'Nâng và căn chỉnh', 'R1 lắp bu lông', 'Rút bàn nâng', 'Hoàn tất']


class SwapStation(Simulation):
    """Tách trạng thái trạm khỏi chế độ thí nghiệm R1; chặn lệnh vượt liên động."""

    def __init__(self, model, check_collisions=True):
        super().__init__(model)
        self.factory = True
        self.swap_status = 'ready'
        self.stage = 0
        self.clock = 0.0
        self.lift_timing=SimpleNamespace(settings=self.settings)
        self.lift = 0.0
        self.r2 = Simulation(model)
        # Website là mô phỏng: phiên mới sẵn Servo, nhưng luôn chờ START của người dùng.
        self.servo = self.r2.servo = True
        self.r2.io = self.io
        self.pendant_remote = self.pendant_interlock = False
        self.log('Servo ON mặc định. Nhấn START chạy trạm, TEACH để jog, CODE để soạn JOB.')
        # R2 đỗ quay sang phía giá pin, tránh tư thế nghỉ vươn qua khung xe.
        self.r2_home = [math.radians(-90), 0.0, 0.0, 0.0, 0.0, 0.0]
        if not model.valid(self.r2_home):
            self.r2_home = model.home.copy()
        self.r2.q = self.r2_home.copy()
        self.carry = None
        self.old_at, self.new_at = 'vehicle', 'rack-new'
        self.verified = False
        self.plans = {}
        self.program_mode = 'sequence'
        self.code_robot = 'R1'
        self.code_source = (Path(__file__).resolve().parents[2]/'robot_programs'/'MAIN.jbi').read_text(encoding='utf-8')
        self.code_mapping = []
        self.code_checked = False
        self.code_vm=None
        self.code_filename='MAIN.jbi'
        self.swap_step = False
        self.swap_elapsed = 0.0
        self.pendant = Pendant(self)
        self.check_collisions = check_collisions
        self.collision_world = CollisionWorld(self)
        self.collision = self.r2.collision = None
        self.collision_alarm=False
        self.motion_guard = self.guard_r1
        self.r2.motion_guard = self.guard_r2
        self.bind_guards()
        # A parking pose is not Work Home. q=0 remains the unchanged DH Home,
        # but the inverted robot's old startup pose intersected the car axle.
        if check_collisions:
            self.q = pose_solutions(self.collision_world,'R1',[610,-350,815,0,0,0],self.q)[0]
            seed=[0,-.72,.72,0,0,-math.pi]
            self.r2_home=pose_solutions(self.collision_world,'R2',[1400,-650,500,180,0,0],seed)[0]
            self.r2.q=self.r2_home.copy()
            self.r1_park=self.q.copy()
            self.r2.motion_event=lambda event:self.handover(*event)
            issue = self.collision_world.at('R1',self.q) or self.collision_world.at('R2',self.r2.q)
            if issue:
                raise ValueError('Tư thế đỗ không hợp lệ: '+issue['message'])

    # ----- robot / controller lookup (R3 is added by the battery line) -----
    def robot_names(self):
        return ('R1', 'R2')

    def robot_engine(self, name):
        return {'R1': self, 'R2': self.r2}[name]

    def engines(self):
        return [self.robot_engine(r) for r in self.robot_names()]

    def set_servo(self, on):
        for e in self.engines():
            e.servo = on

    def io_engine(self):
        """Controller whose IN/OT page the pendant shows and edits."""
        return self

    def guard_r1(self, start, end):
        return self.collision_world.sweep('R1',start,end) if self.check_collisions else None

    def bind_guards(self):
        for robot in self.robot_names():
            e=self.robot_engine(robot)
            e.motion_certifier=(lambda a,b,p=None,r=robot:self.collision_world.certify(r,a,b,p)) if self.check_collisions else None
            e.motion_step_certifier=(lambda a,step,r=robot:self.collision_world.certify(r,a,step['q'],step.get('samples'),step.get('timing_curves'))) if self.check_collisions else None
            e.motion_guard_step=(lambda step,a,b,c,r=robot,engine=e:self.guarded_engine(r,engine,step,a,b,c)) if self.check_collisions else None

    def guarded_engine(self,robot,engine,step,start,target,coordinate):
        default=getattr(self,'guard_'+robot.lower())
        if engine.motion_guard!=default:
            issue=engine.motion_guard(start,target) if engine.motion_guard else None
            if issue:return issue
        return self.collision_world.guarded_step(robot,step,start,target,coordinate)

    def guard_r2(self, start, end):
        return self.collision_world.sweep('R2',start,end) if self.check_collisions else None

    def alarm(self,issue):
        self.collision=issue;self.collision_alarm=True
        self.pendant.release(True);self.pendant.ready=False
        self.set_servo(False)
        self.status=self.r2.status=self.swap_status='alarm'
        self.log('ALARM: '+issue['message']+' · RESET trước khi bật Servo.')

    def handover(self, name, destination):
        """Validate the physical contact and resulting payload before ownership changes."""
        if not self.check_collisions:
            self.carry = name if destination=='r2' else None
            setattr(self,name+'_at',destination)
            return True
        tcp = multiply(self.collision_world.base('R2'),forward(self.model,self.r2.q)[-1])
        tip = [tcp[i][3] for i in range(3)]
        if destination=='r2':
            box = next((b for b in cell_obstacles(self) if b.owner=='pack:'+name),None)
            center = box.center if box else [float('inf')]*3
            expected = [center[0],center[1],center[2]+.034]
        else:
            expected = [1.4,-.65,.29] if destination=='rack-old' else [.61,0,.29+layout.LIFT_STROKE*self.lift]
        issue = None
        if math.dist(tip,expected)>.012 or tcp[2][2]>-.98:
            issue = {'robot':'R2','part':'bộ kẹp','obstacle':'vị trí bàn giao pin',
                     'message':'R2: chưa đúng vị trí/hướng tiếp xúc pin; không đổi chủ sở hữu'}
        else:
            previous = (self.carry,getattr(self,name+'_at'))
            self.carry = name if destination=='r2' else None
            setattr(self,name+'_at',destination)
            try:
                issue = self.collision_world.at('R1',self.q) or self.collision_world.at('R2',self.r2.q)
            finally:
                self.carry,location = previous
                setattr(self,name+'_at',location)
        if issue:
            self.alarm(issue)
            return False
        self.carry = name if destination=='r2' else None
        setattr(self,name+'_at',destination)
        return True

    def plan_transfer(self, start, end, seed):
        """Giải IK đủ 6D trước khi chạy; điểm kho dùng hệ đế R2 quay 180°."""
        result = []
        for world, height in [(start, .48), (start, .29), (start, .48),
                              (end, .48), (end, .29), (end, .48)]:
            pose = [1000 * (1.4-world[0]), -1000*world[1], height*1000, 180, 0, 180]
            seed = inverse(self.model, from_pose(pose), seed)
            result.append(seed.copy())
        return result

    def prepare_swap(self):
        """Chuẩn bị nguyên tử: IK cả hai robot đạt mới thay đổi trạng thái phiên."""
        if self.check_collisions:
            return self.prepare_checked_swap()
        probe = Simulation(self.model)
        # Bố trí xưởng cố định; bản nháp vị trí ở thí nghiệm R1 không làm lệch xe/bàn nâng.
        settings = {**self.settings, 'battery_x': 610, 'battery_y': 0, 'battery_yaw': 0}
        probe.settings = settings
        probe.bolts = probe.make_bolts()
        probe.build_job()
        remove = list(probe.steps)
        probe.q = self.model.home.copy()
        probe.job = 'INSTALL-BOLT'
        probe.bolts = probe.make_bolts()
        probe.build_job()
        install = list(probe.steps)
        pickup = (settings['battery_x']/1000, -settings['battery_y']/1000)
        old = self.plan_transfer(pickup, (1.4, -.65), self.r2_home)
        new = self.plan_transfer((1.4, .65), pickup, old[-1])
        # Rút R2 khỏi vùng nâng trước khi đưa pin mới lên xe.
        new.append(self.r2_home.copy())
        # No pose/ownership is reset until the full preflight succeeds. Unsafe
        # legacy trajectories are rejected, rather than made to look successful.
        if self.check_collisions:
            for route in (remove,install):
                start = self.q.copy() if route is remove else self.model.home.copy()
                for step in route:
                    self.validate_motion(start,step['q'],step.get('samples'))
                    start = step['q']
            start = self.r2.q.copy()
            for q in old+new:
                self.r2.validate_motion(start,q)
                start = q
        self.settings = settings
        self.plans = {'remove': remove, 'install': install, 'old': old, 'new': new}
        self.q = self.model.home.copy()
        self.r2.q = self.r2_home.copy()
        self.clear_motion()
        self.stage, self.clock, self.lift = 0, 0.0, 0.0
        self.old_at, self.new_at, self.carry = 'vehicle', 'rack-new', None
        self.job, self.completed = 'REMOVE-BOLT', 0
        self.bolts = self.make_bolts()
        self.verified = False
        self.swap_step, self.swap_elapsed = False, 0.0
        self.swap_status = 'ready'
        self.status, self.phase, self.mode = 'ready', 'Sẵn sàng', 'play'
        self.program, self.elapsed, self.single_step = [], 0.0, False
        self.log('CHECK: IK R1/R2 đạt. Chu kỳ mô phỏng đã chuẩn bị; chưa chạy.')

    def prepare_checked_swap(self):
        if self.carry or self.old_at!='vehicle' or self.new_at!='rack-new' or self.lift!=0:
            raise ValueError('Khôi phục cảnh trước khi CHECK chu kỳ mới; phôi hiện tại được giữ nguyên.')
        if max(abs(a-b) for a,b in zip(self.q,self.r1_park))>.001 or max(abs(a-b) for a,b in zip(self.r2.q,self.r2_home))>.001:
            raise ValueError('Robot đã rời tư thế đỗ. Khôi phục cảnh trước khi CHECK AUTO.')
        probe=SwapStation(self.model,check_collisions=True)
        probe.settings={**self.settings,'battery_x':610,'battery_y':0,'battery_yaw':0}
        probe.bolts=probe.make_bolts()
        plans=build_cell_plan(probe)
        self.settings=probe.settings.copy();self.plans=plans
        self.clear_motion();self.r2.clear_motion()
        self.bolts=self.make_bolts();self.job='REMOVE-BOLT';self.completed=0
        self.tool=self.r2.tool=1
        self.stage,self.clock,self.swap_elapsed=0,0.,0.
        self.verified=False;self.swap_step=False
        self.swap_status=self.status=self.r2.status='ready'
        self.collision=self.r2.collision=None
        self.log('CHECK đạt: quỹ đạo liên tục R1/R2, dụng cụ, pin đang giữ và bàn nâng; chưa chạy.')

    def motion_allowed(self):
        """Liên động tay dạy được kiểm tra ở Python, kể cả gọi API trực tiếp."""
        super().motion_allowed()
        if self.pendant_remote or self.pendant_interlock:
            raise ValueError('Chọn PLAY/TEACH để rời REMOTE hoặc nhả INTER LOCK trước khi chạy.')

    def command(self, data):
        """Các nút dừng áp dụng cả trạm; không cho điều khiển riêng khi trạm giữ phôi."""
        if self.pendant.command(data): return
        name = data.get('command')
        if name=='scenario_reset':
            if self.pendant.mode=='remote':raise ValueError('Rời REMOTE trước khi khôi phục cảnh.')
            if self.estop:raise ValueError('RESET dừng khẩn trước khi khôi phục cảnh.')
            if self.collision_alarm:raise ValueError('RESET báo va chạm trước khi khôi phục cảnh.')
            if any(x=='running' for x in (self.status,self.r2.status,self.swap_status)):raise ValueError('STOP trước khi khôi phục cảnh.')
            fresh=SwapStation(self.model,self.check_collisions)
            points,points2=self.positions,self.r2.positions
            settings=self.settings.copy()
            self.__dict__.update(fresh.__dict__)
            self.pendant.s=self;self.collision_world.station=self
            self.motion_guard=self.guard_r1;self.r2.motion_guard=self.guard_r2
            self.bind_guards()
            self.r2.motion_event=lambda event:self.handover(*event)
            self.positions,self.r2.positions=points,points2;self.settings=settings
            self.bolts=self.make_bolts();self.set_servo(False);self.pendant.ready=False
            self.log('Đã khôi phục cảnh mô phỏng; Servo OFF. Điểm dạy giữ nguyên.')
            return
        if name == 'restore_points' and data.get('robot') in self.robot_names()[1:]:
            Simulation.command(self.robot_engine(data['robot']),data)
            self.code_checked = False
            return
        if name in ('stop','reset','estop'):
            for e in self.engines():e.collision=None
            if name=='reset':self.collision_alarm=False
        if name == 'tool_select':
            if self.pendant_remote or self.pendant_interlock:
                raise ValueError('Nhả REMOTE / INTER LOCK trước khi đổi TOOL.')
            robot = data.get('robot','R1')
            if robot not in self.robot_names():
                raise ValueError('Robot phải là '+' / '.join(self.robot_names())+'.')
            if any(status in ('running','held') for status in [e.status for e in self.engines()]+[self.swap_status]):
                raise ValueError('STOP trước khi chọn TOOL.')
            Simulation.command(self.robot_engine(robot),data)
            self.code_checked=False
            return
        if name == 'pendant_test_end':
            # Nhả ENABLE là yêu cầu HOLD có tính lặp an toàn, kể cả bước vừa kết thúc.
            status = self.status if not self.factory else self.robot_engine(self.code_robot).status if self.program_mode == 'code' else self.swap_status
            if status == 'running':
                self.command({'command':'hold'})
            return
        if name == 'pendant_control':
            kind, enabled = data.get('kind'), data.get('enabled')
            if kind not in ('remote', 'interlock') or not isinstance(enabled, bool):
                raise ValueError('Chọn remote/interlock và enabled boolean.')
            # Khóa khi đang chạy đưa trạm về HOLD; không hủy tiến độ hoặc bật lại Servo.
            running = self.status == 'running' if not self.factory else self.robot_engine(self.code_robot).status == 'running' if self.program_mode == 'code' else self.swap_status == 'running'
            if enabled and running:
                self.command({'command':'hold'})
            setattr(self, 'pendant_'+kind, enabled)
            return
        if name in ('io_set', 'integer_set','byte_set'):
            index = data.get('index')
            count=32 if name=='byte_set' else 8
            if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < count:
                raise ValueError(f'Chỉ số dữ liệu từ 0 đến {count-1}.')
            if self.pendant_remote:
                raise ValueError('REMOTE chỉ quan sát. Chọn PLAY/TEACH để sửa dữ liệu.')
            value = data.get('value')
            if name in ('integer_set','byte_set'):
                lo,hi=(0,255) if name=='byte_set' else (-999999999,999999999)
                if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
                    raise ValueError('Thanh ghi cần số nguyên trong ±999999999.')
                bank = 'bytes' if name=='byte_set' else 'integers'
            else:
                bank = data.get('bank')
                if bank not in ('inputs','outputs') or not isinstance(value, bool):
                    raise ValueError('I/O cần bank inputs/outputs và giá trị boolean.')
            # Input cho phép đổi trong lúc WAIT; output/thanh ghi chỉ đổi khi đã dừng.
            if bank != 'inputs' and any(s == 'running' for s in [e.status for e in self.engines()]+[self.swap_status]):
                raise ValueError('HOLD trước khi sửa output hoặc thanh ghi.')
            self.io_engine().io[bank][index] = value
            self.log(f'{bank}[{index}] = {value} (mô phỏng)')
            return
        if self.pendant_remote and name not in ('hold','stop','reset','estop'):
            raise ValueError('REMOTE chỉ quan sát. Nhấn PLAY để trở về điều khiển tại tay dạy.')
        if (self.pendant_remote or self.pendant_interlock) and name in ('program_mode','station_mode','swap_prepare','station_config'):
            raise ValueError('Nhả REMOTE / INTER LOCK trước khi thay đổi chế độ hoặc chuẩn bị trạm.')
        if name == 'station_config':
            if self.program_mode != 'sequence' or self.swap_status != 'ready':
                raise ValueError('Cấu hình trạm chỉ đổi khi AUTO sẵn sàng.')
            Simulation.command(self, {'command':'settings','bolt_count':data.get('bolt_count')})
            self.plans = {}
            self.set_servo(False)
            self.pendant.ready=False
            return
        if name == 'code_save':
            filename, source = data.get('filename',''), data.get('source')
            job_filename(filename)
            if not isinstance(source,str) or len(source)>12000:
                raise ValueError('Code tối đa 12000 ký tự.')
            folder = (Path(__file__).resolve().parents[2]/'robot_programs').resolve()
            destination = (folder/filename).resolve()
            if not destination.is_relative_to(folder): raise ValueError('Đường dẫn không hợp lệ.')
            destination.write_text(source,encoding='utf-8')
            self.log('Đã lưu robot_programs/'+filename)
            return
        if name=='code_invalidate':
            engine=self.robot_engine(self.code_robot)
            if engine.status in ('running','held'):raise ValueError('STOP trước khi sửa JOB.')
            self.code_checked=False;self.code_vm=None;engine.clear_motion();engine.status='ready'
            return
        if name == 'program_mode':
            if self.estop:
                raise ValueError('RESET trước khi đổi chế độ.')
            if self.swap_status in ('running', 'held') or any(e.status in ('running','held') for e in self.engines()):
                raise ValueError('STOP trước khi đổi chế độ.')
            if data.get('value') not in ('sequence','code'):
                raise ValueError('Chế độ không hợp lệ.')
            if self.swap_status != 'ready' and self.program_mode == 'sequence':
                raise ValueError('Chuẩn bị lại trạm trước khi mở JOB code.')
            if data['value'] == 'sequence' and self.program_mode == 'code':
                self.prepare_swap()
            self.program_mode = data['value']
            self.code_checked = False
            self.clear_motion()
            self.r2.clear_motion()
            self.status = self.r2.status = 'ready'
            self.r2.servo = self.servo
            return
        if name == 'code_check':
            if self.program_mode != 'code' or not self.factory:
                raise ValueError('Chọn JOB CODE ở Teach Pendant toàn trạm.')
            engine = self.robot_engine(self.code_robot)
            if engine.status in ('running','held'):
                raise ValueError('STOP trước khi sửa JOB.')
            robot = data.get('robot', 'R1')
            if robot not in self.robot_names():
                raise ValueError('Robot phải là '+' / '.join(self.robot_names())+'.')
            engine = self.robot_engine(robot)
            self.code_checked = False
            vm=JobProgram(self.model,data.get('source'),engine.q,engine.positions,tool=engine.tool,
                          name=data.get('filename','MAIN.jbi'),step_validator=engine.validate_step)
            engine.clear_motion()
            engine.program = []
            engine.status = 'ready'
            self.code_robot, self.code_source, self.code_mapping = robot, data['source'], []
            self.code_vm=vm;self.code_filename=vm.root
            self.code_checked = True
            self.log('CHECK JOB code đạt; chưa chạy chuyển động.')
            return
        if self.program_mode == 'code' and self.factory:
            engine = self.robot_engine(self.code_robot)
            if name in ('swap_start','swap_step'):
                self.motion_allowed()
                if engine.collision:
                    raise ValueError('VA CHẠM: STOP rồi CHECK lại đường đi.')
                if not self.code_checked or engine.status not in ('ready','held'):
                    raise ValueError('CHECK lại JOB trước khi chạy.')
                engine.servo, engine.estop = True, False
                if engine.active and engine.active.get('io',{}).get('kind') == 'wait':
                    engine.active['wait_elapsed'] = 0
                engine.single_step = name == 'swap_step'
                engine.status = 'running'
                return
            if name == 'code_teach':
                engine.command({'command':'teach','name':data.get('name','')}) if engine is not self else Simulation.command(self, {'command':'teach','name':data.get('name','')})
                self.code_checked = False
                return
            if name in ('servo','hold','stop','reset','estop','speed'):
                if name == 'servo':
                    Simulation.command(self,data)
                    self.r2.servo = self.servo
                    if not self.servo and self.r2.status == 'running': self.r2.status = 'held'
                elif name in ('stop','reset','estop'):
                    Simulation.command(self,data)
                    self.r2.command(data)
                    self.code_checked = False
                elif name == 'hold':
                    Simulation.command(engine,data)
                else:
                    Simulation.command(self,data)
                return
            if name != 'restore_points':
                raise ValueError('Dùng các nút JOB CODE hoặc chuyển về AUTO SEQUENCE.')
        if name == 'station_mode':
            if self.swap_status not in ('ready','stopped') or self.status in ('running', 'held'):
                raise ValueError('Chuẩn bị lại trạm trước khi đổi chế độ.')
            if not isinstance(data.get('enabled'), bool):
                raise ValueError('enabled phải là boolean.')
            if self.carry or self.old_at!='vehicle' or self.new_at!='rack-new':
                raise ValueError('Không đổi cảnh khi đang bàn giao pin. Hoàn tất hoặc chuẩn bị lại kịch bản.')
            if data['enabled'] and self.check_collisions:
                prior = (self.factory,self.q.copy(),self.r2.q.copy())
                self.factory = True
                self.q = self.r1_park.copy()
                self.r2.q = self.r2_home.copy()
                issue = self.collision_world.at('R1',self.q) or self.collision_world.at('R2',self.r2.q)
                if issue:
                    self.factory,self.q,self.r2.q = prior
                    raise ValueError('Tư thế đỗ không hợp lệ: '+issue['message'])
                self.swap_status = self.status = self.r2.status = 'ready'
                self.collision = self.r2.collision = None
                self.plans = {}
                self.program_mode = 'sequence'
            elif data['enabled']:
                self.prepare_swap()
            elif self.check_collisions:
                # The bench is a different scenario, not a moving pedestal.
                # Enter it at its independently checked Work Home pose.
                prior = self.factory
                self.factory = False
                issue = self.collision_world.at('R1',self.model.home)
                self.factory = prior
                if issue:
                    raise ValueError('Không mở được bàn thí nghiệm: '+issue['message'])
                self.q = self.model.home.copy()
                self.collision = None
            self.factory = data['enabled']
            self.r2.servo = self.servo
            return
        if not self.factory:
            return super().command(data)
        if name == 'swap_prepare':
            if self.swap_status in ('running', 'held'):
                raise ValueError('STOP trước khi chuẩn bị lại.')
            if self.estop:
                raise ValueError('RESET trước khi chuẩn bị lại.')
            self.prepare_swap()
            self.set_servo(False)
            self.pendant.ready=False
        elif name in ('swap_start', 'swap_step'):
            self.motion_allowed()
            if self.collision or self.r2.collision:
                raise ValueError('VA CHẠM: STOP rồi chọn đường đi khác trước khi START.')
            if self.swap_status not in ('ready', 'held'):
                raise ValueError('Chuẩn bị chu kỳ mới sau STOP hoặc hoàn tất.')
            if not self.plans:
                self.prepare_swap()
            self.swap_status = 'running'
            self.swap_step = name == 'swap_step'
            if self.status == 'held':
                self.status = 'running'
            if self.r2.status == 'held':self.r2.status='running'
            self.log('FWD: chạy một công đoạn.' if self.swap_step else 'START trạm thay pin.')
        elif name == 'hold':
            if self.swap_status != 'running':
                raise ValueError('Trạm chưa chạy.')
            self.swap_status = 'held'
            if self.status == 'running':
                self.status = 'held'
        elif name in ('stop', 'estop', 'reset'):
            super().command(data)
            self.r2.command(data)
            self.swap_status = 'estop' if self.estop else 'stopped'
            self.log('Đã dừng toàn trạm; phôi giữ nguyên. Chuẩn bị lại để chạy chu kỳ mới.')
        elif name == 'servo':
            super().command(data)
            if not self.servo and self.swap_status == 'running':
                self.swap_status = 'held'
        elif name in ('restore_points', 'speed'):
            super().command(data)
        else:
            raise ValueError('Chuyển sang Thí nghiệm R1 để dùng lệnh riêng của robot.')

    def advance(self):
        """Chỉ gọi sau khi hoàn tất bàn giao vật hoặc chuyển động của bước hiện tại."""
        self.stage += 1
        self.clock = 0.0
        self.log(STAGES[self.stage])
        if self.stage in (2, 9):
            self.clear_motion()
            self.job = 'REMOVE-BOLT' if self.stage == 2 else 'INSTALL-BOLT'
            self.completed = 0
            self.steps.extend(dict(step) for step in self.plans['remove' if self.stage == 2 else 'install'])
            self.status = 'running'
        if self.check_collisions and self.stage==3:
            self.old_at='lift'
        if self.check_collisions and self.stage in (4,5,6,7):
            self.r2.clear_motion();self.r2.steps.extend(copy.deepcopy(self.plans['r2'][self.stage]))
            self.r2.status='running';self.r2.servo=self.servo
        if self.stage == 11:
            self.swap_status = 'completed'
        elif self.swap_step:
            self.swap_status = 'held'
            if self.status == 'running':
                self.status = 'held'
            self.log('FWD: đã xong công đoạn, HOLD trước bước tiếp theo.')

    def tick(self, dt):
        """Quintic cho bàn nâng/R2; JOB R1 dùng FSM và MOVL đã kiểm thử."""
        if self.pendant.tick(dt): return
        if self.factory and self.program_mode == 'code':
            self.tick_job(dt)
            return
        if not self.factory:
            return super().tick(dt)
        if self.swap_status != 'running' or not self.servo or self.estop:
            return
        dt = min(max(dt, 0), .15)
        self.swap_elapsed += dt
        self.lift_timing.settings=self.settings
        clock_increment=timing.override_increment(self.lift_timing,dt) if self.stage in (1,3,8,10) else dt
        scale=clock_increment/dt if dt else 0.
        self.clock += clock_increment
        if self.stage in (2, 9):
            speed=self.settings['speed']
            try:super().tick(dt)
            finally:self.settings['speed']=speed
            if self.collision and self.status == 'held':
                self.alarm(self.collision)
                return
            if self.status == 'completed':
                expected = self.stage == 9
                if not all(b['installed'] == expected for b in self.bolts):
                    raise ValueError('Liên động: trạng thái bu lông không đúng.')
                self.advance()
            return
        t = min(1, self.clock/2)
        blend = t**3*(10-15*t+6*t*t)
        if self.stage == 0:
            # Điều kiện xe/cách ly điện là giả định mô phỏng, không phải cảm biến thật.
            if t == 1:
                self.verified = True
                self.advance()
        elif self.stage in (1, 3, 8, 10):
            proposed = blend if self.stage in (1, 8) else 1-blend
            previous = self.lift
            if self.check_collisions:
                count = max(1,math.ceil(abs(proposed-previous)*layout.LIFT_STROKE/.001))
                for k in range(1,count+1):
                    self.lift = previous+(proposed-previous)*k/count
                    issue = self.collision_world.at('R1',self.q) or self.collision_world.at('R2',self.r2.q)
                    if issue:
                        self.lift = previous
                        self.alarm(issue)
                        self.clock -= dt*scale
                        self.log('VA CHẠM: '+issue['message'])
                        return
            self.lift = proposed
            if t == 1:
                if self.stage == 3:
                    self.old_at = 'lift'
                if self.stage == 8:
                    self.new_at = 'vehicle'
                self.advance()
        elif self.stage in (4, 5, 6, 7):
            if self.check_collisions:
                self.r2.settings['speed']=self.settings['speed']
                Simulation.tick(self.r2,dt)
                if self.r2.collision:
                    self.alarm(self.r2.collision);return
                if self.r2.status=='completed':
                    event={4:('old','r2'),5:('old','rack-old'),6:('new','r2')}.get(self.stage)
                    if event and not self.handover(*event):return
                    self.advance()
                return
            old = self.stage in (4, 5)
            route = self.plans['old' if old else 'new']
            offset = 0 if self.stage in (4, 6) else 3
            last_segment = 3 if self.stage == 7 else 2
            segment = min(int(self.clock/2), last_segment)
            index = offset+segment
            start = self.r2_home if index == 0 and old else self.plans['old'][-1] if index == 0 else route[index-1]
            u = min(1, (self.clock-segment*2)/2)
            f = u**3*(10-15*u+6*u*u)
            proposed = [a+(b-a)*f for a, b in zip(start, route[index])]
            issue = self.guard_r2(self.r2.q,proposed)
            if issue:
                self.collision = issue
                self.swap_status = 'held'
                self.clock -= dt*scale
                self.log('VA CHẠM: '+issue['message'])
                return
            self.r2.q = proposed
            name = 'old' if old else 'new'
            if offset == 0 and self.clock >= 4 and getattr(self,name+'_at')!='r2':
                if not self.handover(name,'r2'):
                    return
            if offset == 3 and self.clock >= 4 and getattr(self,name+'_at')=='r2':
                if not self.handover(name,'rack-old' if old else 'lift'):
                    return
            if self.clock >= (8 if self.stage == 7 else 6):
                self.advance()

    def tick_job(self,dt,teach=False):
        e=self.robot_engine(self.code_robot)
        if not self.code_checked or not self.code_vm:return
        self.code_vm.drive(e)
        teach_speed=self.pendant.test_speed(e) if teach else None
        previous=e.settings['speed']
        e.settings['speed']=teach_speed if teach else self.settings['speed']
        try:Simulation.tick(e,dt)
        finally:e.settings['speed']=previous
        if e.collision and e.status=='held':self.alarm(e.collision)

    def snapshot(self):
        """Gửi ma trận thế giới của R2 và trạng thái sở hữu pin duy nhất cho Three.js."""
        data = super().snapshot()
        data['pendant'] = {**self.pendant.snapshot(),'remote':self.pendant.mode=='remote','io':self.io}
        data['layout'] = layout.public()
        data['collision'] = self.collision or self.r2.collision
        data['alarm_latched']=self.collision_alarm
        data['collision_geometry'] = [b.public() for b in cell_obstacles(self)] if self.check_collisions else []
        data['geometry_checked'] = self.check_collisions
        base = layout.mount('R2')
        frames = [multiply(base, frame) for frame in forward(self.model, self.r2.q)]
        r1base = layout.mount('R1')
        r1frames = [multiply(r1base, frame) for frame in data['frames']]
        c1 = coordinates.snapshot(self.model,self.q,self.tool,'R1')
        c2 = coordinates.snapshot(self.model,self.r2.q,self.r2.tool,'R2')
        c1['world_tcp'] = to_pose(multiply(r1base if self.factory else from_pose([0,0,0,0,0,0]),coordinates.tool_frame(self.model,self.q,self.tool)))
        c2['world_tcp'] = to_pose(multiply(base,coordinates.tool_frame(self.model,self.r2.q,self.r2.tool)))
        data['r2_positions'] = self.r2.positions
        engine = self.robot_engine(self.code_robot)
        vm=self.code_vm
        job=engine.active.get('job') if engine.active else vm.job if vm else self.code_filename
        line=engine.active.get('job_line') if engine.active else vm.line if vm and engine.status in ('running','held') else None
        data['code'] = {'robot':self.code_robot,'source':self.code_source,'checked':self.code_checked,
                        'filename':self.code_filename,'job':job,'error':vm.error if vm else None,
                        'stack':[{'job':j,'line':vm.jobs[j]['rows'][min(pc,len(vm.jobs[j]['rows'])-1)]['line']} for j,pc in vm.stack] if vm else [],
                        'cursor':getattr(self.pendant,'job_cursor',None),
                        'status':engine.status,'motion_kind':engine.motion_kind,'total':len(self.code_source.splitlines()),'line':line,
                        'points':engine.positions}
        rate_engine=engine if self.program_mode=='code' else self.r2 if self.stage in (4,5,6,7) else self if self.stage in (2,9) else self.lift_timing
        data['station'] = {'enabled': self.factory, 'status': engine.status if self.program_mode == 'code' else self.swap_status, 'program_mode': self.program_mode,
                           'r1_coordinates': c1, 'r2_coordinates': c2,
                           'speed_effective':round(100*getattr(rate_engine,'override_rate',self.settings['speed']/100),1),
                           'stage': self.stage, 'stages': STAGES, 'lift': self.lift,
                           'old_at': self.old_at, 'new_at': self.new_at, 'carry': self.carry,
                           'r1_frames': r1frames, 'r1_tcp': to_pose(r1frames[-1]),
                           'r2_tcp': to_pose(frames[-1]), 'elapsed': engine.elapsed if self.program_mode == 'code' else self.swap_elapsed,
                           'r2_frames': frames, 'r2_joints': list(map(math.degrees, self.r2.q)),
                           'verified': self.verified, 'zone': 'R1' if self.stage in (2, 9) else 'R2' if self.stage in (4, 5, 6, 7) else 'Bàn nâng',
                           'prepared': bool(self.plans)}
        return data
