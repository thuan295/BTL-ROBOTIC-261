"""FSM TEACH/PLAY, nội suy khớp và hai JOB tháo/lắp bu lông."""

from collections import deque
import math
from . import coordinates
from . import timing
import time

from .kinematics import forward, from_pose, inverse, linear_path, multiply, to_pose


def number(value, lo, hi, label):
    """Kiểm tra số hữu hạn và phạm vi ngay ở Python, kể cả gọi API trực tiếp."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not lo <= value <= hi:
        raise ValueError(f"{label} phải nằm trong [{lo}, {hi}].")
    return value


class Simulation:
    """Mỗi phiên trình duyệt có mô phỏng riêng, không chia sẻ trạng thái vận hành."""

    def __init__(self, model):
        self.model = model
        self.q = model.home.copy()
        self.tool = 1
        self.collision = None
        self.motion_guard = None
        self.motion_certifier = self.motion_guard_step = self.motion_step_certifier = None
        self.mode, self.job = "play", "REMOVE-BOLT"
        self.servo, self.estop = False, False
        self.status, self.phase = "ready", "Sẵn sàng"
        self.settings = {"speed": 50, "bolt_count": 6, "battery_x": 610, "battery_y": 0, "battery_yaw": 0}
        self.steps = deque()
        self.active = None
        self.program = []
        self.current_line = None
        self.single_step = False
        self.positions = []
        self.motion_kind = "MOVJ"
        self.completed = 0
        self.elapsed = 0.0
        self.bolt_id = None
        self.logs = deque(maxlen=35)
        self.last_tick = time.monotonic()
        # Tín hiệu và thanh ghi chỉ tồn tại trong phiên mô phỏng, không nối PLC thật.
        self.io = {'inputs': [False]*8, 'outputs': [False]*8, 'integers': [0]*8, 'bytes':[0]*32}
        self.bolts = self.make_bolts()
        self.log("Đã khởi tạo mô phỏng EDU-6R.")

    def log(self, message):
        """Nhật ký vận hành trong phiên; chỉ lưu thời gian và sự kiện mô phỏng."""
        self.logs.appendleft({"time": time.strftime("%H:%M:%S"), "message": message})

    def make_bolts(self):
        """Bố trí bu lông theo hai cạnh khay; xoay quanh tâm pin theo yaw."""
        n = self.settings["bolt_count"] // 2
        angle = math.radians(self.settings["battery_yaw"])
        bolts = []
        for side in (-1, 1):
            for k in range(n):
                x, y = -165 + 330 * k / (n - 1), side * 115
                bolts.append({"id": len(bolts) + 1, "x": self.settings["battery_x"] + x * math.cos(angle) - y * math.sin(angle),
                              "y": self.settings["battery_y"] + x * math.sin(angle) + y * math.cos(angle),
                              "z": 420, "installed": self.job == "REMOVE-BOLT"})
        return bolts

    def idle_required(self):
        """Ngăn đổi thiết lập hoặc tư thế thủ công khi còn chương trình chưa dừng."""
        if self.status in ("running", "held"):
            raise ValueError("Nhấn STOP trước khi đổi chế độ, JOB, thiết lập hoặc điều khiển thủ công.")

    def motion_allowed(self):
        """Khóa chuyển động khi servo tắt hoặc dừng khẩn cấp đang chốt."""
        if self.estop:
            raise ValueError("Dừng khẩn cấp đang chốt. Nhấn RESET rồi bật lại Servo.")
        if not self.servo:
            raise ValueError("Bật Servo ON trước khi di chuyển robot.")

    def validate_motion(self, start, target, samples=None):
        if self.motion_certifier:
            return self.motion_certifier(start,target,samples)
        guard = getattr(self, 'motion_guard', None)
        if not guard:
            return
        path = samples or [start,target]
        for a,b in zip(path,path[1:]):
            issue = guard(a,b)
            if issue:
                self.collision = issue
                raise ValueError('VA CHẠM: '+issue['message']+'. Chọn đường đi khác.')

    def validate_step(self,start,step):
        if self.motion_step_certifier:
            return self.motion_step_certifier(start,step)
        return self.validate_motion(start,step['q'],step.get('samples'))

    def clear_motion(self):
        """Hủy quỹ đạo nhưng giữ nguyên tư thế và trạng thái các bu lông đã xử lý."""
        if self.active and self.active.get('io',{}).get('kind')=='pulse':
            self.io['outputs'][self.active['io']['index']]=False
        self.steps.clear()
        self.active = None
        self.bolt_id = None
        self.current_line = None

    def queue_motion(self, target, phase, bolt_id=None, action=None, duration=None, kind="MOVJ", samples=None):
        """Một bước chương trình có metadata để Teach Pendant đánh dấu đúng dòng thực thi."""
        if not self.model.valid(target):
            raise ValueError("Góc khớp vượt giới hạn cấu hình.")
        start = self.steps[-1]['q'] if self.steps else self.q
        certificate = self.validate_motion(start,target,samples)
        index = len(self.program)
        self.program.append({"line": index, "kind": "TIMER" if action == "bolt" else kind,
                             "phase": phase, "bolt_id": bolt_id, "tcp": to_pose(forward(self.model, target)[-1])})
        item={"q": target.copy(), "phase": phase, "bolt_id": bolt_id,
              "action": action, "duration": duration, "kind": kind, "samples": samples, "line": index,
              "certificate":certificate}
        if duration is None:timing.prepare(item,start,self.model,self.tool)
        item["certificate"]=self.validate_step(start,item)
        self.steps.append(item)

    def build_job(self):
        """Giải IK trước toàn bộ JOB; lỗi một điểm sẽ không chạy một phần quỹ đạo."""
        planned = []
        seed = self.q.copy()
        for bolt in self.bolts:
            if bolt["installed"] != (self.job == "REMOVE-BOLT"):
                continue
            # Chuyển vùng bằng MOVJ; hạ/rút dụng cụ thẳng trục bu lông bằng MOVL lấy mẫu.
            for height, phase in [(520, "Tiếp cận"), (420, "Định vị dụng cụ")]:
                target = from_pose([bolt["x"], bolt["y"], height, 180, 0, self.settings["battery_yaw"]])
                samples = linear_path(self.model, seed, target) if height == 420 else None
                seed = samples[-1] if samples else inverse(self.model, target, seed)
                planned.append((seed.copy(), phase, bolt["id"], None, None, "MOVL" if samples else "MOVJ", samples))
            phase = "Tháo bu lông" if self.job == "REMOVE-BOLT" else "Lắp bu lông"
            planned.append((seed.copy(), phase, bolt["id"], "bolt", 1.3))
            target = from_pose([bolt["x"], bolt["y"], 520, 180, 0, self.settings["battery_yaw"]])
            samples = linear_path(self.model, seed, target)
            seed = samples[-1]
            planned.append((seed.copy(), "Rút dụng cụ", bolt["id"], None, None, "MOVL", samples))
        planned.append((self.model.home.copy(), "Về Home", None, None, None))
        start = self.q.copy()
        for args in planned:
            self.validate_motion(start,args[0],args[6] if len(args)>6 else None)
            start = args[0]
        self.program = []
        for args in planned:
            self.queue_motion(*args)

    def command(self, data):
        """Một điểm vào cho mọi lệnh, giữ quy tắc FSM giống nhau giữa UI và API."""
        name = data.get("command")
        if name == 'tool_select':
            self.idle_required()
            value = data.get('tool')
            coordinates.tool_frame(self.model,self.q,value)
            self.tool = value
            return
        if name == "estop":
            self.clear_motion()
            self.servo, self.estop = False, True
            self.status, self.phase = "estop", "DỪNG KHẨN CẤP"
            self.log("EMERGENCY STOP: đã ngắt Servo và hủy quỹ đạo.")
        elif name == "reset":
            # Reset nhả chốt E-stop, hủy job, giữ tư thế hiện tại, tắt servo.
            self.clear_motion()
            self.servo, self.estop = False, False
            self.status, self.phase = "ready", "Sẵn sàng"
            self.log("RESET: Servo OFF. Bật Servo rồi chọn Home hoặc tiếp tục JOB.")
        elif name == "servo":
            if not isinstance(data.get("enabled"), bool):
                raise ValueError("enabled phải là true hoặc false.")
            if data["enabled"] and self.estop:
                raise ValueError("Nhấn RESET để nhả dừng khẩn cấp trước.")
            self.servo = data["enabled"]
            if not self.servo and self.status == "running":
                self.status = "held"
            self.log(f"Servo {'ON' if self.servo else 'OFF'}.")
        elif name == "stop":
            self.clear_motion()
            self.collision = None
            self.status, self.phase = ("estop", "DỪNG KHẨN CẤP") if self.estop else ("stopped", "Đã dừng")
            self.log("STOP: hủy chương trình, giữ tư thế hiện tại.")
        elif name == "hold":
            if self.status != "running":
                raise ValueError("Robot chưa chạy để tạm dừng.")
            self.status = "held"
            self.log("HOLD: tạm dừng tại vị trí hiện tại.")
        elif name in ("start", "step"):
            self.motion_allowed()
            if self.collision:
                raise ValueError('VA CHẠM: STOP rồi chọn đường đi khác trước khi chạy lại.')
            if self.status == "running":
                raise ValueError("Robot đang chạy.")
            if self.mode != "play" and self.status != "held":
                raise ValueError("Chọn AUTO / PLAY để chạy JOB.")
            if self.status != "held":
                self.clear_motion()
                self.build_job()
                self.elapsed = 0
            self.status = "running"
            self.single_step = name == "step"
            self.log(f"{'FWD - một bước' if self.single_step else 'START'} {self.job}.")
        elif name == "preview":
            self.idle_required()
            self.clear_motion()
            self.build_job()
            self.phase = "JOB đã kiểm tra IK"
            self.log("Đã kiểm tra IK toàn bộ JOB. Chưa chạy chuyển động.")
        elif name in ("teach", "rename_point", "delete_point", "restore_points"):
            self.idle_required()
            if name == "restore_points":
                items = data.get("positions")
                if not isinstance(items, list) or len(items) > 20:
                    raise ValueError("Danh sách tối đa 20 điểm TEACH.")
                restored = []
                for i, item in enumerate(items):
                    if not isinstance(item, dict):
                        raise ValueError("Điểm TEACH không hợp lệ.")
                    # Giữ nguyên số P sau khi xóa/nạp lại, không đổi P001 thành P000.
                    point_id = item.get("id", i)
                    if isinstance(point_id, bool) or not isinstance(point_id, int) or not 0 <= point_id < 20 or any(p["id"] == point_id for p in restored):
                        raise ValueError("Mã điểm TEACH phải duy nhất trong P000–P019.")
                    degrees = item.get("joints", [])
                    if not isinstance(degrees, list) or len(degrees) != 6:
                        raise ValueError("Điểm cần đủ sáu góc khớp.")
                    q = [math.radians(number(v, row["min_deg"], row["max_deg"], "Góc điểm TEACH")) for v, row in zip(degrees, self.model.rows)]
                    tool = item.get('tool',1)
                    coordinates.tool_frame(self.model,q,tool)
                    metadata = coordinates.point_metadata(self.model,q,tool)
                    if item.get('form') is not None and item['form'] != metadata['form']:
                        raise ValueError('FORM không khớp góc khớp đã lưu; không tự đổi tư thế điểm.')
                    restored.append({"id": point_id, "name": str(item.get("name", f"P{point_id:03d}"))[:32],
                                     "joints": list(map(math.degrees, q)), "tcp": to_pose(forward(self.model, q)[-1]), **metadata})
                self.positions = restored
            elif name == "teach":
                if len(self.positions) >= 20:
                    raise ValueError("Đã đủ 20 điểm TEACH. Xóa điểm không dùng trước.")
                index = next(i for i in range(20) if all(p["id"] != i for p in self.positions))
                point_name = str(data.get("name", "")).strip()[:32] or f"P{index:03d}"
                self.positions.append({"id": index, "name": point_name, "joints": list(map(math.degrees, self.q)),
                                       "tcp": to_pose(forward(self.model, self.q)[-1]),
                                       **coordinates.point_metadata(self.model,self.q,getattr(self,'tool',1))})
                self.log(f"TEACH: đã lưu {point_name}.")
            else:
                point = next((p for p in self.positions if p["id"] == data.get("id")), None)
                if point is None:
                    raise ValueError("Điểm TEACH không tồn tại.")
                if name == "delete_point":
                    self.positions.remove(point)
                else:
                    text = str(data.get("name", "")).strip()[:32]
                    if not text:
                        raise ValueError("Tên điểm không được để trống.")
                    point["name"] = text
        elif name in ("mode", "job", "settings", "prepare"):
            self.idle_required()
            if name == "mode":
                if data.get("value") not in ("teach", "play"):
                    raise ValueError("Chế độ phải là teach hoặc play.")
                self.mode = data["value"]
            elif name == "job":
                if data.get("value") not in ("REMOVE-BOLT", "INSTALL-BOLT"):
                    raise ValueError("JOB không tồn tại.")
                self.job = data["value"]
                self.bolts, self.completed, self.elapsed = self.make_bolts(), 0, 0
                self.log("Đã chuẩn bị trạng thái bu lông ban đầu cho JOB mới.")
            else:
                if name == "settings":
                    new = dict(self.settings)
                    for key, lo, hi in [("speed", 10, 100), ("battery_x", 450, 750),
                                        ("battery_y", -180, 180), ("battery_yaw", -45, 45)]:
                        if key in data:
                            new[key] = number(data[key], lo, hi, key)
                    if "bolt_count" in data:
                        if isinstance(data["bolt_count"], bool) or data["bolt_count"] not in (4, 6, 8):
                            raise ValueError("Số bu lông phải là 4, 6 hoặc 8.")
                        new["bolt_count"] = int(data["bolt_count"])
                    self.settings = new
                self.bolts, self.completed, self.elapsed = self.make_bolts(), 0, 0
                self.log("Đã chuẩn bị lại bộ pin theo thiết lập hiện tại.")
            self.clear_motion()
            self.program = []
            if not self.estop:
                self.status, self.phase = "ready", "Sẵn sàng"
        elif name == "speed":
            self.settings["speed"] = number(data.get("value"), 10, 100, "Tốc độ (%)")
        elif name in ("home", "joints", "cartesian", "jog", "cartesian_jog", "move_point"):
            self.motion_allowed()
            self.idle_required()
            if name != "home" and self.mode != "teach":
                raise ValueError("Chọn MANUAL / TEACH để điều khiển thủ công.")
            target = self.model.home.copy()
            samples = None
            kind = data.get("motion", "MOVJ")
            if kind not in ("MOVJ", "MOVL"):
                raise ValueError("Chọn MOVJ hoặc MOVL.")
            if name == "joints":
                values = data.get("values", [])
                if not isinstance(values, list) or len(values) != 6:
                    raise ValueError("Cần nhập đủ sáu góc khớp.")
                target = [math.radians(number(v, row["min_deg"], row["max_deg"], row["name"]))
                          for v, row in zip(values, self.model.rows)]
            elif name == "jog":
                axis = data.get("axis")
                if isinstance(axis, bool) or not isinstance(axis, int) or not 0 <= axis < 6:
                    raise ValueError("Trục không hợp lệ.")
                target = self.q.copy()
                target[axis] += math.radians(number(data.get("delta"), -10, 10, "Bước khớp"))
            elif name == "cartesian":
                values = data.get("values", [])
                if not isinstance(values, list) or len(values) != 6:
                    raise ValueError("Cần nhập XYZ và Roll/Pitch/Yaw.")
                pose = [number(v, -2000 if i < 3 else -360, 2000 if i < 3 else 360, "Tọa độ TCP") for i, v in enumerate(values)]
                transform = coordinates.mount_target(self.model,pose,getattr(self,'tool',1),data.get('pose_frame','MOUNT'))
                if kind == "MOVL":
                    samples = linear_path(self.model, self.q, transform)
                    target = samples[-1]
                else:
                    target = inverse(self.model, transform, self.q)
            elif name == "cartesian_jog":
                axis = data.get("axis")
                if isinstance(axis, bool) or not isinstance(axis, int) or not 0 <= axis < 6:
                    raise ValueError("Trục Jog không hợp lệ.")
                frame = data.get("frame", "BASE")
                if frame not in ("BASE", "TOOL"):
                    raise ValueError("Hệ Jog phải là BASE hoặc TOOL.")
                delta = number(data.get("delta"), -20, 20, "Bước Jog")
                current = coordinates.tool_frame(self.model, self.q,getattr(self,'tool',1))
                increment = [0.0] * 6
                increment[axis] = delta
                if frame == "TOOL":
                    transform = multiply(current, from_pose(increment))
                else:
                    transform = multiply(from_pose([0, 0, 0, *increment[3:]]), current)
                    for i in range(3):
                        transform[i][3] = current[i][3] + increment[i] / 1000
                if getattr(self,'tool',1)==0:
                    transform = multiply(transform,from_pose([0,0,coordinates.FLANGE_TO_TIP_MM,0,0,0]))
                samples = linear_path(self.model, self.q, transform)
                target, kind = samples[-1], "MOVL"
            elif name == "move_point":
                point = next((p for p in self.positions if p["id"] == data.get("id")), None)
                if point is None:
                    raise ValueError("Điểm TEACH không tồn tại.")
                target = list(map(math.radians, point["joints"]))
            self.validate_motion(self.q,target,samples)
            self.clear_motion()
            self.program = []
            self.single_step = False
            self.queue_motion(target, "Về Home" if name == "home" else "Di chuyển thủ công", kind=kind, samples=samples)
            self.status = "running"
        else:
            raise ValueError("Lệnh không được hỗ trợ.")
        self.last_tick = time.monotonic()

    def tick(self, dt):
        """Tiến thời gian mô phỏng; HOLD/Servo OFF/E-stop không thay đổi góc khớp."""
        if self.status != "running" or not self.servo or self.estop:
            return
        dt = min(max(dt, 0), 0.15)
        self.elapsed += dt
        if self.active is None:
            if not self.steps:
                self.status, self.phase, self.bolt_id = "completed", "Hoàn thành", None
                self.current_line = None
                self.log("Hoàn thành chuyển động / chương trình.")
                return
            self.active = self.steps.popleft()
            self.active["from"] = self.q.copy()
            self.active["time"] = 0.0
            self.active["duration"] = self.active["duration"] or max(0.45, max(abs(a - b) for a, b in zip(self.q, self.active["q"])) / 0.65)
            self.active['last_q']=self.q.copy()
            self.active['last_coordinate']=0.
            self.phase, self.bolt_id = self.active["phase"], self.active["bolt_id"]
            self.current_line = self.active["line"]
            self.motion_kind = "TIMER" if self.active["action"] else self.active["kind"]
            if self.active.get('io',{}).get('kind')=='pulse':self.io['outputs'][self.active['io']['index']]=True
        increment=timing.override_increment(self,dt) if self.active['kind'] in ('MOVJ','MOVL') and not self.active.get('action') else dt
        self.active["time"] += increment
        # WAIT IN# đọc tín hiệu sống; HOLD/Servo OFF dừng cả bộ đếm timeout.
        io = self.active.get('io')
        if io and io['kind'] == 'wait':
            if io.get('register'):
                bank='bytes' if io['register'][0]=='B' else 'integers'
                target=self.io[bank][int(io['register'][1:])]
                if target not in (0,1):
                    self.status='held';self.phase='WAIT: biến tín hiệu phải bằng 0 hoặc 1.';return
                io['value']=bool(target)
            if self.io['inputs'][io['index']] != io['value']:
                self.active['wait_elapsed'] = self.active.get('wait_elapsed', 0) + dt
                self.phase = f"WAIT IN#({io['index']+1})={'ON' if io['value'] else 'OFF'}"
                if io['timeout'] is not None and self.active['wait_elapsed'] >= io['timeout']:
                    self.status = 'held'
                    self.log('WAIT hết thời gian: HOLD. Đổi IN/OUT rồi START để tiếp tục.')
                return
        # Các lệnh dữ liệu được cam kết khi hoàn thành dòng, không có tác dụng khi CHECK.
        t = min(1, self.active["time"] / self.active["duration"])
        proposed,coordinate=timing.sample(self.active,t)
        guard = getattr(self,'motion_guard',None)
        issue = self.motion_guard_step(self.active,self.q,proposed,coordinate) if self.motion_guard_step else guard(self.q,proposed) if guard else None
        if issue:
            self.collision = issue
            self.status,self.phase = 'held','VA CHẠM: '+issue['message']
            self.active['time'] -= increment
            self.log(self.phase)
            return
        self.q = proposed
        self.active['last_q']=proposed.copy();self.active['last_coordinate']=coordinate
        if t >= 1:
            if io and io['kind']=='pulse':self.io['outputs'][io['index']]=False
            if io and io['kind']=='register':self.io[io['bank']][io['index']]=io['value']
            if self.active.get('event') and getattr(self,'motion_event',None):
                if not self.motion_event(self.active['event']):
                    self.status='held';return
            if io and io['kind'] in ('output', 'set', 'add'):
                bank = 'outputs' if io['kind'] == 'output' else 'integers'
                value = self.io[bank][io['index']] + io['value'] if io['kind'] == 'add' else io['value']
                if bank == 'integers' and not -999999999 <= value <= 999999999:
                    self.status = 'held'
                    self.log('Thanh ghi vượt giới hạn: STOP và sửa JOB trước khi chạy lại.')
                    return
                self.io[bank][io['index']] = value
            if self.active["action"] == "bolt":
                bolt = next(b for b in self.bolts if b["id"] == self.bolt_id)
                bolt["installed"] = self.job == "INSTALL-BOLT"
                self.completed += 1
                self.log(f"B{self.bolt_id:02d}: {'đã tháo' if self.job == 'REMOVE-BOLT' else 'đã lắp'}.")
            self.active = None
            if self.single_step and self.steps:
                self.status = "held"
                self.log("FWD: hoàn thành một bước, đang HOLD.")

    def snapshot(self):
        """Gửi trạng thái chính xác từ Python; frontend chỉ dựng hình và hiển thị."""
        frames = forward(self.model, self.q)
        return {"model": self.model.config, "joints": list(map(math.degrees, self.q)),
                "coordinates": coordinates.snapshot(self.model,self.q,getattr(self,'tool',1)),
                "collision": getattr(self,'collision',None),
                "frames": frames, "tcp": to_pose(frames[-1]), "mode": self.mode, "job": self.job,
                "servo": self.servo, "estop": self.estop, "status": self.status, "phase": self.phase,
                "settings": self.settings, "bolts": self.bolts, "completed": self.completed,
                "elapsed": self.elapsed, "active_bolt": self.bolt_id,
                "program": self.program, "current_line": self.current_line, "motion_kind": self.motion_kind,
                "positions": self.positions,
                "tool_turning": self.active is not None and self.active["action"] == "bolt" and self.status == "running",
                "logs": list(self.logs)}
