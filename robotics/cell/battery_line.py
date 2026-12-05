"""Three-arm battery line with parallel, interlocked robots (v4.3).

Process: the conveyor brings a pack past the inspection sensor to the end
stopper (photo-eye IN#1). R3 picks it and waits at a staging pose while R1
tightens the previous pack's bolts from below the clamped fixture. After R1
retracts the fixture opens, R2 lifts the finished pack and carries it to the
stacked output bin, and R3 places the next pack. Lanes synchronise by tokens
(line_schedule.py); concurrency.py certifies every pair of segments that may
run at the same time. Inspection Pass/Fail is a simulated sensor input chosen
by the user. Geometry/interlock simulation only: no forces, torque or PLC.
"""
import copy
import math
import hashlib
import json
from pathlib import Path
from .station import SwapStation
from .collision import CollisionWorld, Box, point
from . import layout
from . import line_devices as dev
from .line_devices import MOUNTS
from .line_schedule import Scheduler, segment, conveyor_lane, INITIAL_TOKENS, ROBOTS
from . import concurrency
from ..core.simulation import Simulation
from ..core import coordinates, timing
from ..core.kinematics import forward, from_pose, multiply, analytic_solutions, linear_path, to_pose

SCHEDULE_VERSION = 1
LANE_LABELS = {'CONV': 'Băng tải + cảm biến', 'R3': 'R3 cấp pin', 'FIX': 'Đồ gá kẹp',
               'R1': 'R1 siết bu lông', 'R2': 'R2 thành phẩm'}
STAGES = [LANE_LABELS[k] for k in ('CONV', 'R3', 'FIX', 'R1', 'R2')]
WARNING = 'WARNING W01: Pin sai vị trí trên băng tải — loại khỏi dây chuyền.'
W02 = 'WARNING W02: Lực siết bu lông không đạt — HOLD. Kiểm tra rồi START để siết lại.'
W03 = 'WARNING W03: Thùng thành phẩm đầy — R2 chờ đổi thùng.'
W04 = 'ALARM W04: Mở cửa an toàn / che màn sáng — dừng bảo vệ. Đóng lại, nhấn XÁC NHẬN AN TOÀN rồi START.'
W05 = 'WARNING W05: Không mở kẹp — pin chưa nằm đúng trên đồ gá / điểm dừng băng tải / ô thùng kế tiếp.'
# Manual end-effector tolerances, huong_dan_thi_nghiem_robot.pdf p.3: the part must
# lie right under the tool (lateral < 13 mm, gap -2..+4 mm). Yaw <= 5 deg keeps the
# 400 x 316 mm pack between the jaws; the tool must point down (<= ~8 deg).
GRIP_LATERAL = .013
GRIP_GAP = (-.002, .004)
PLACE_GAP = (-.002, .006)
GRIP_YAW_COS = math.cos(math.radians(5))
GRIP_HEIGHT = .04      # tool tip above the pack centre when gripping (as in AUTO)
ROUTE_FILE = Path(__file__).resolve().parents[2]/'config'/'battery_line_routes.json'
_CACHE = {}

PARKS = {'R1': [610, -350, 815, 0, 0, 0], 'R2': [1450, -650, 820, 180, 0, 0], 'R3': [0, 750, 820, 180, 0, 0]}
P3 = PARKS['R3']
R3_GRIP = [0, 750, 500, 180, 0, 0]
S3 = [250, 550, 1100, 180, 0, 0]
FIX_ABOVE = [610, 0, 1100, 180, 0, 0]
FIX_GRIP = [610, 0, 920, 180, 0, 0]
S2 = [1350, 200, 1100, 180, 0, 0]
R2_OUT = [1700, 250, 1000, 180, 0, 0]
R2_CORRIDOR = [1700, -450, 1000, 180, 0, 0]
BIN_ABOVE = [1400, -720, 850, 180, 0, 0]
R1_LANE_Z = 790
DEFAULT_SCENE = {'fixture': 'any', 'fixture_pack': True, 'belt': True}


def route_signature():
    root = Path(__file__).resolve().parents[1]
    h = hashlib.sha256()
    for p in sorted(root.rglob('*.py')):
        h.update(str(p.relative_to(root)).encode())
        h.update(p.read_bytes())
    return h.hexdigest()


def structures():
    return dev.structures()


def bolt_order(bolts):
    """Serpentine: near side (world y<0) by increasing x, far side back."""
    near = sorted([i for i, b in enumerate(bolts) if -b['y'] < 0], key=lambda i: bolts[i]['x'])
    far = sorted([i for i, b in enumerate(bolts) if -b['y'] >= 0], key=lambda i: -bolts[i]['x'])
    return near+far


class BatteryLine(SwapStation):
    def __init__(self, model, check_collisions=True):
        # R3 exists before the base class binds guards for every robot name.
        self.r3 = Simulation(model)
        super().__init__(model, False)
        # Each EDU-6R has its own controller I/O (IN#1-8 / OT#1-8); the line
        # signals of the machine controller are wired to all three.
        self.r2.io = {k: copy.deepcopy(v) for k, v in self.io.items()}
        self.check_collisions = check_collisions
        self.cfg = dev.load_config()
        self.static_parts = dev.structures()
        self.collision_world = CollisionWorld(self)
        self._scene_cache = {}
        self.continuous = True
        self.next_inspection = 'pass'
        self.next_id = 1
        self.accepted = self.rejected = 0
        self.cycles = 0
        self.reset_line_state()
        self.parks = {}
        for robot, pose in PARKS.items():
            e = self.line_robots()[robot]
            local = multiply(layout.inverse_rigid(self.line_mount(robot)), from_pose(pose))
            choices = analytic_solutions(model, local, e.q)
            if not choices:
                raise ValueError(robot+': không giải được IK vị trí đỗ.')
            e.q = choices[0]
            self.parks[robot] = e.q.copy()
        self.r3.motion_guard = self.guard_r3
        self.bind_guards()
        for r, e in self.line_robots().items():
            issue = self.collision_world.at(r, e.q) if check_collisions else None
            if issue:
                raise ValueError('Bố trí dây chuyền: '+issue['message'])

    # ----- state ---------------------------------------------------------
    def reset_line_state(self):
        self.packs = []
        self.bin_items = []
        self.reject_items = []
        self.fixture_progress = 0.
        self.grip = {'R2': 0., 'R3': 0.}
        self.grip_cmd = {'R2': False, 'R3': False}     # last OT#1 state applied
        self.mc_conveyor = False                        # MC Start/Stop (TN p.26)
        self.mc_clamp = False                           # manual clamp valve
        self.line_inputs = {}                           # last MC signals wired to IN#
        for e in (self.r2, self.r3):
            e.io['outputs'][0] = False
        self.warning = ''
        self.door_closed = self.curtain_clear = True
        self.safety_stop = False
        self.torque_ng_armed = False
        self.retorque = False
        self.bolt_ready = True
        self.feeder_clock = 0.
        self.spindle = False
        self.bin_exchange = None
        self.reject_progress = 0.
        self.finish_times = []
        self.programs = None
        self.scheduler = None
        self.certificate = None
        self.verified = False
        self.spawn_allowed = True
        self.stage = 0
        for b in self.bolts:
            b['installed'] = False
        self._spawn(idle=True)

    def _spawn(self, idle=False):
        pack = {'id': self.next_id, 'inspection': self.next_inspection, 'owner': 'belt',
                'phase': 'idle' if idle else 'feed', 'clock': 0., 'xyz': [dev.INFEED_X, .75, dev.BELT_Z],
                'bolts': [False]*len(self.bolts)}
        self.next_id += 1
        self.packs.append(pack)
        self.spawn_allowed = False
        return pack

    def pack_by_owner(self, owner):
        return next((p for p in self.packs if p['owner'] == owner), None)

    def holding(self, robot):
        return any(p['owner'] == robot for p in self.packs)

    @property
    def pack_owner(self):
        """Owner of the newest pack in the cell, for legacy readers."""
        for owner in ('R2', 'fixture', 'R3', 'belt'):
            if self.pack_by_owner(owner):
                return owner
        return 'finished' if self.bin_items else 'rejected' if self.reject_items else 'infeed'

    def line_robots(self):
        return {'R1': self, 'R2': self.r2, 'R3': self.r3}

    def robot_names(self):
        return ('R1', 'R2', 'R3')

    def robot_engine(self, name):
        return {'R1': self, 'R2': self.r2, 'R3': self.r3}[name]

    def guard_r3(self, start, end):
        return self.collision_world.sweep('R3', start, end) if self.check_collisions else None

    def io_engine(self):
        if self.pendant.mode == 'teach':
            return self.robot_engine(self.pendant.robot)
        if self.program_mode == 'code':
            return self.robot_engine(self.code_robot)
        return self

    def line_mount(self, robot):
        return from_pose(MOUNTS[robot])

    # ----- geometry ------------------------------------------------------
    def _boxes(self, parts):
        return [Box.at(p['name'], p['size'], p['xyz'], p.get('owner', 'cell')) for p in parts]

    def line_obstacles(self):
        parts = list(self.static_parts)+dev.fixture_parts(self.fixture_progress)
        for p in self.packs:
            if p['owner'] == 'belt':
                parts.append(dev.pack_part('pin trên băng tải', p['xyz'], 'pack:belt'))
            elif p['owner'] == 'fixture':
                parts.append(dev.FIXTURE_PACK)
        parts += dev.bin_packs(len(self.bin_items))
        return self._boxes(parts)

    def scene_obstacles(self, scene):
        spec = {**DEFAULT_SCENE, 'bin': self.cfg['bin_layers'], **(scene or {})}
        key = json.dumps(spec, sort_keys=True)
        if key not in self._scene_cache:
            parts = list(self.static_parts)+dev.fixture_parts('any' if spec['fixture'] == 'any' else 0.)
            if spec['fixture_pack']:
                parts.append(dev.FIXTURE_PACK)
            if spec.get('stop_pack'):
                parts.append(dev.STOP_PACK)
            if spec['belt']:
                parts.append(dev.BELT_ENVELOPE)
            parts += dev.bin_packs(spec['bin'])
            self._scene_cache[key] = self._boxes(parts)
        return self._scene_cache[key]

    def fixture_parts(self):
        return dev.fixture_parts(self.fixture_progress)

    # ----- compile (CHECK) ------------------------------------------------
    def _static(self, robot, step, scene, holding, leaves):
        obstacles = self.scene_obstacles(scene)
        w = self.collision_world
        for curve in step.get('timing_curves') or [[step['from']]*3+[step['q']]*3]:
            issue = w.sweep_curve(robot, curve, obstacles, holding, False, leaves)
            if issue:
                return issue
        return None

    def _pose_check(self, robot, q, scene, holding, leaves):
        issue = self.collision_world.at(robot, q, self.scene_obstacles(scene), holding, False) if self.check_collisions else None
        if not issue:
            leaves.append(list(q))
        return issue

    def compile_programs(self):
        """Build every lane from the park poses. Returns (programs, leaves)."""
        model = self.model
        qcur = {r: self.parks[r].copy() for r in ROBOTS}
        leaves = {}
        programs = {}
        swept = {}   # identical moves (R2 bin variants, shared routes) are swept once

        def target(robot, pose):
            return multiply(layout.inverse_rigid(self.line_mount(robot)), from_pose(pose))

        def move(seq, robot, pose, phase, linear=False, scene=None, holding=False, q_target=None, post=None, kind=None, duration=None, event=None):
            start = qcur[robot]
            samples = None
            if q_target is not None:
                choices = [q_target]
            elif linear:
                samples = linear_path(model, start, target(robot, pose))
                choices = [samples[-1]]
            else:
                choices = analytic_solutions(model, target(robot, pose), start)
            issue = None
            for q in choices:
                memo = (robot, linear, tuple(round(x, 9) for x in start), tuple(round(x, 9) for x in q),
                        json.dumps(scene or {}, sort_keys=True), holding)
                if memo in swept:
                    step, found = swept[memo]
                    step = {**step, 'phase': phase}
                    break
                step = {'robot': robot, 'from': start, 'q': q, 'samples': samples,
                        'kind': 'MOVL' if linear else 'MOVJ', 'phase': phase}
                timing.prepare(step, start, model, 1, path_profile=True)
                found = []
                issue = self._static(robot, step, scene, holding, found) if self.check_collisions else None
                if not issue:
                    swept[memo] = (step, found)
                    break
            else:
                raise ValueError(f'{robot} · {phase}: '+(issue['message'] if issue else 'IK ngoài tầm với'))
            seg = segment(robot, kind or step['kind'], phase, step=step, q=q, holding=holding,
                          scene=scene or {}, post=post, event=event,
                          duration=max(step['duration'], duration or 0.))
            seq.append(seg)
            leaves[id(seg)] = [(x, holding) for x in found]
            qcur[robot] = q
            return seg

        def still(seq, robot, kind, phase, scene=None, holding=False, after=None, **extra):
            seg = segment(robot, kind, phase, q=qcur[robot], holding=holding, scene=scene or {}, **extra)
            found = []
            for h, sc in ((holding, scene),)+(((after[0], after[1]),) if after else ()):
                issue = self._pose_check(robot, qcur[robot], sc, h, found)
                if issue:
                    raise ValueError(f'{robot} · {phase}: '+issue['message'])
            leaves[id(seg)] = [(x, h) for x, h in zip(found, [holding]+([after[0]] if after else []))]
            seq.append(seg)
            return seg

        cfg = self.cfg
        grip_t = cfg['gripper_s']
        # --- R3: pick at the stopper, stage, place -------------------------
        r3 = []
        still(r3, 'R3', 'WAIT', 'R3 chờ pin tại điểm dừng (IN#1)', wait='at_stop')
        pick = {'belt': False, 'stop_pack': True}
        move(r3, 'R3', R3_GRIP, 'R3 hạ xuống gắp pin', True, pick)
        still(r3, 'R3', 'GRIP', 'R3 đóng kẹp', pick, False, (True, {'belt': False, 'stop_pack': False}),
              duration=grip_t, event='grip:R3')
        move(r3, 'R3', P3, 'R3 nhấc pin khỏi băng', True, {'belt': False, 'stop_pack': False}, True, post='pick_clear')
        move(r3, 'R3', S3, 'R3 mang pin tới vị trí chờ S3', False, {}, True)
        still(r3, 'R3', 'WAIT', 'R3 chờ đồ gá trống', {}, True, wait='fixture_free')
        place = {'fixture': 'open', 'fixture_pack': False}
        move(r3, 'R3', FIX_ABOVE, 'R3 tới trên đồ gá', False, place, True)
        move(r3, 'R3', FIX_GRIP, 'R3 đặt pin vào đồ gá', True, place, True)
        still(r3, 'R3', 'RELEASE', 'R3 mở kẹp', place, True, (False, {'fixture': 'open', 'fixture_pack': True}),
              duration=grip_t, event='release:fixture')
        move(r3, 'R3', FIX_ABOVE, 'R3 rút khỏi đồ gá', True, {'fixture': 'open', 'fixture_pack': True}, post='part_placed')
        move(r3, 'R3', S3, 'R3 rời vùng đồ gá', False, {}, post='r3_clear')
        move(r3, 'R3', P3, 'R3 về vị trí chờ gắp', False, {}, q_target=self.parks['R3'])
        programs['R3'] = {'prologue': [], 'variants': [r3]}

        # --- FIX: pneumatic clamp ----------------------------------------
        programs['FIX'] = {'prologue': [], 'variants': [[
            segment('FIX', 'WAIT', 'Đồ gá chờ pin', wait='part_placed'),
            segment('FIX', 'CLAMP', 'Xi lanh kẹp pin vào chuẩn', duration=cfg['clamp_s'], post='clamped', event='clamp'),
            segment('FIX', 'WAIT', 'Đồ gá chờ siết xong', wait='bolted'),
            segment('FIX', 'UNCLAMP', 'Mở kẹp đồ gá', duration=cfg['clamp_s'], post='unclamped', event='unclamp')]]}

        # --- R1: tighten from below, waiting under the fixture -------------
        order = bolt_order(self.bolts)
        feed = cfg['feed_m']*1000
        seat = layout.BOLT_Z*1000
        lane = lambda i: [self.bolts[i]['x'], -self.bolts[i]['y'], R1_LANE_Z, 0, 0, 0]
        prologue = []
        first = lane(order[0])
        move(prologue, 'R1', [first[0], -350, R1_LANE_Z, 0, 0, 0], 'R1 vào vùng dưới đồ gá')
        move(prologue, 'R1', first, 'R1 tới làn bu lông đầu', True)
        r1_start = qcur['R1'].copy()
        variants = []
        for v, sequence in enumerate((order, list(reversed(order)))):
            seq = []
            still(seq, 'R1', 'WAIT', 'R1 chờ đồ gá kẹp (IN#4)', wait='clamped')
            for j, i in enumerate(sequence):
                b = self.bolts[i]
                x, y = b['x'], -b['y']
                if j:
                    move(seq, 'R1', lane(i), f'R1 chuyển tới B{b["id"]:02d}', True)
                move(seq, 'R1', [x, y, seat-feed, 0, 0, 0], f'R1 đưa bu lông B{b["id"]:02d} vào lỗ', True)
                move(seq, 'R1', [x, y, seat, 0, 0, 0], f'R1 siết B{b["id"]:02d}', True, kind='FEED',
                     duration=cfg['spindle_s']+cfg['torque_check_s'], event=f'bolt:{i}')
                last = j == len(sequence)-1
                move(seq, 'R1', lane(i), f'R1 rút đầu vặn B{b["id"]:02d}', True, post='bolted' if last else None)
            variants.append(seq)
        if max(abs(a-b) for a, b in zip(qcur['R1'], r1_start)) > 1e-4:
            raise ValueError('R1: chu kỳ đảo chiều không trở về đúng tư thế làn đầu.')
        qcur['R1'] = r1_start
        programs['R1'] = {'prologue': prologue, 'variants': variants}

        # --- R2: finished pack to the stacked bin --------------------------
        prologue = []
        move(prologue, 'R2', R2_CORRIDOR, 'R2 ra hành lang ngoài')
        move(prologue, 'R2', R2_OUT, 'R2 chuyển vùng phía sau')
        move(prologue, 'R2', S2, 'R2 tới vị trí chờ S2')
        s2 = qcur['R2'].copy()
        variants = []
        layers = cfg['bin_layers']
        for slot in range(layers):
            qcur['R2'] = s2.copy()
            seq = []
            still(seq, 'R2', 'WAIT', 'R2 chờ mở kẹp (IN#5)', wait='unclamped')
            still(seq, 'R2', 'WAIT', 'R2 chờ R3 rời vùng đồ gá', wait='r3_clear')
            pick = {'fixture': 'open', 'fixture_pack': True}
            move(seq, 'R2', FIX_ABOVE, 'R2 tới trên thành phẩm', False, pick)
            move(seq, 'R2', FIX_GRIP, 'R2 hạ xuống gắp thành phẩm', True, pick)
            still(seq, 'R2', 'GRIP', 'R2 đóng kẹp', pick, False, (True, {'fixture': 'open', 'fixture_pack': False}),
                  duration=grip_t, event='grip:R2')
            move(seq, 'R2', FIX_ABOVE, 'R2 nhấc thành phẩm', True, {'fixture': 'open', 'fixture_pack': False}, True)
            move(seq, 'R2', S2, 'R2 rời đồ gá', False, {'fixture_pack': False}, True, post='fixture_free')
            move(seq, 'R2', R2_OUT, 'R2 chuyển vùng phía sau', False, {}, True)
            move(seq, 'R2', R2_CORRIDOR, 'R2 ra hành lang ngoài', False, {}, True)
            still(seq, 'R2', 'WAIT', 'R2 chờ thùng còn chỗ', {}, True, wait='?bin_ok')
            zone = {'bin': slot, 'bin_zone': True}
            move(seq, 'R2', BIN_ABOVE, f'R2 tới trên thùng (lớp {slot+1})', False, zone, True)
            place = dev.bin_slot_xyz(slot)
            tcp_z = (place[2]-dev.PACK[2]/2+.080)*1000
            move(seq, 'R2', [BIN_ABOVE[0], BIN_ABOVE[1], tcp_z, 180, 0, 0], f'R2 đặt thành phẩm lớp {slot+1}', True, zone, True)
            still(seq, 'R2', 'RELEASE', 'R2 mở kẹp', zone, True, (False, {'bin': slot+1, 'bin_zone': True}),
                  duration=grip_t, event='release:bin')
            move(seq, 'R2', BIN_ABOVE, 'R2 rút khỏi thùng', True, {'bin': slot+1, 'bin_zone': True})
            move(seq, 'R2', R2_CORRIDOR, 'R2 ra hành lang ngoài')
            move(seq, 'R2', R2_OUT, 'R2 chuyển vùng phía sau')
            move(seq, 'R2', S2, 'R2 về vị trí chờ S2', q_target=s2)
            variants.append(seq)
        programs['R2'] = {'prologue': prologue, 'variants': variants}
        programs['CONV'] = conveyor_lane()
        # Structural leaf keys for the pair certifier.
        keyed = {}
        for lane_name, program in programs.items():
            for i, seg in enumerate(program['prologue']):
                if id(seg) in leaves:
                    keyed[(lane_name, 'P', i, 0)] = leaves[id(seg)]
            for v, seq in enumerate(program['variants']):
                for i, seg in enumerate(seq):
                    if id(seg) in leaves:
                        keyed[(lane_name, 'C', i, v)] = leaves[id(seg)]
        for lane_name, program in programs.items():
            counts = {len(seq) for seq in program['variants']}
            if len(counts) != 1:
                raise ValueError(lane_name+': các biến thể chu kỳ phải cùng cấu trúc.')
        return programs, keyed

    def prepare_swap(self):
        if self.swap_status not in ('ready',) or any(p['owner'] != 'belt' or p['phase'] != 'idle' for p in self.packs) or self.bin_items and self.scheduler:
            raise ValueError('Khôi phục cảnh trước khi CHECK.')
        if self.fixture_progress > 1e-9 or any(self.grip.values()):
            raise ValueError('Đồ gá đang kẹp hoặc đầu kẹp đang đóng sau TEACH. Khôi phục cảnh trước khi CHECK AUTO.')
        for r, e in self.line_robots().items():
            if max(abs(a-b) for a, b in zip(e.q, self.parks[r])) > 1e-6:
                raise ValueError('Robot đã rời vị trí đỗ. Khôi phục cảnh trước khi CHECK AUTO.')
        key = self.collision_world.digest([route_signature(), SCHEDULE_VERSION, self.model.config, self.cfg,
                                           self.settings['bolt_count'], [(r, self.parks[r]) for r in ROBOTS],
                                           self.static_parts])
        cached = None
        if self.check_collisions:
            cached = _CACHE.get(key)
            if cached is None and ROUTE_FILE.exists():
                try:
                    cached = json.loads(ROUTE_FILE.read_text(encoding='utf-8')).get(key)
                except (ValueError, OSError):
                    cached = None
        if cached is not None:
            self.programs, self.certificate = copy.deepcopy(cached['programs']), cached['certificate']
            self.log('CHECK: dùng lịch song song đã thẩm định (khớp mã nguồn / DH / giới hạn tốc độ / thiết bị).')
        else:
            programs, leaves = self.compile_programs()
            report = concurrency.certify(self.collision_world, programs, leaves, INITIAL_TOKENS) if self.check_collisions else {'pairs': 0, 'checked': 0}
            self.programs, self.certificate = programs, report
            if self.check_collisions:
                _CACHE[key] = {'programs': copy.deepcopy(programs), 'certificate': report}
            self.log(f"CHECK đạt: {report['pairs']} cặp đoạn có thể chạy đồng thời, {report['checked']} cặp kiểm tra hình học.")
        self.scheduler = Scheduler({k: v for k, v in self.programs.items() if k != 'CONV'}, self.select_variant, self.segment_ready)
        self.plans = {'line': True}
        self.verified = True
        self.servo = self.r2.servo = self.r3.servo = False
        self.pendant.ready = False

    def nominal_takt(self):
        """Lower bound of the cycle from the fixture-occupancy chain, at SPEED 100%."""
        if not self.programs:
            return None
        get = lambda lane, a, b: sum(s['duration'] for s in self.programs[lane]['variants'][0][a:b])
        r3 = self.programs['R3']['variants'][0]
        r2 = self.programs['R2']['variants'][0]
        r1 = self.programs['R1']['variants'][0]
        fix = self.programs['FIX']['variants'][0]
        i_place = next(i for i, s in enumerate(r3) if s.get('wait') == 'fixture_free')
        i_placed = next(i for i, s in enumerate(r3) if s.get('post') == 'part_placed')
        i_free = next(i for i, s in enumerate(r2) if s.get('post') == 'fixture_free')
        return (get('R3', i_place+1, i_placed+1)+fix[1]['duration']+get('R1', 1, len(r1))+fix[3]['duration']+get('R2', 1, i_free+1))

    # ----- runtime ------------------------------------------------------
    def select_variant(self, lane):
        if lane.name == 'R1':
            return lane.cycle % 2
        return 0

    def bin_full(self):
        return len(self.bin_items) >= self.cfg['bin_layers']

    def r2_in_bin_zone(self):
        lane = self.scheduler.lanes['R2'] if self.scheduler else None
        seg = lane.current() if lane else None
        return bool(seg and seg.get('scene', {}).get('bin_zone'))

    def segment_ready(self, lane, seg):
        if seg['kind'] == 'WAIT' and seg['wait'] == '?bin_ok':
            ok = not self.bin_full() and self.bin_exchange is None
            if not ok and self.warning != W03:
                self.warning = W03
                self.log(W03)
            return ok
        if seg['kind'] == 'FEED':
            return self.bolt_ready
        return True

    def _robot_issue(self, robot, q):
        if not self.check_collisions:
            return None
        return self.collision_world.at(robot, q)

    def on_motion(self, lane, seg):
        name = lane.name
        u = min(1., lane.time/seg['duration']) if seg['duration'] else 1.
        if name == 'FIX':
            self.fixture_progress = u if seg['kind'] == 'CLAMP' else 1-u
            return None
        if seg['kind'] == 'GRIP':
            self.grip[name] = u
            return None
        if seg['kind'] == 'RELEASE':
            self.grip[name] = 1-u
            return None
        step = seg.get('step')
        if not step:
            return None
        if seg['kind'] == 'FEED':
            self.spindle = True
            motion_u = 1. if self.retorque else min(1., lane.time/max(step['duration'], 1e-9) if seg['duration'] <= step['duration'] else u)
        else:
            motion_u = u
        q, _ = timing.sample(step, motion_u)
        e = self.line_robots()[name]
        issue = self._robot_issue(name, q)
        if issue:
            return issue
        e.q = q
        return None

    def _interlock(self, message, robot):
        return {'robot': robot, 'part': 'liên động', 'obstacle': 'trạng thái thiết bị', 'message': message}

    def on_complete(self, lane, seg):
        name, event = lane.name, seg.get('event')
        if seg['kind'] == 'WAIT' and seg['wait'] == '?bin_ok':
            lane.variant = len(self.bin_items)
            if self.warning == W03:
                self.warning = ''
            return None
        if seg['kind'] == 'FEED':
            self.spindle = False
        if not event:
            return None
        if event == 'grip:R3':
            p = self.pack_by_owner('belt')
            if not p or p['phase'] != 'stop':
                return self._interlock('R3: không có pin tại điểm dừng để gắp', 'R3')
            tcp = multiply(self.line_mount('R3'), forward(self.model, self.r3.q)[-1])
            if math.dist(point(tcp), [dev.STOP_X, .75, .5]) > .002 or tcp[2][2] > -.99:
                return self._interlock('R3: đầu kẹp chưa đúng vị trí/hướng gắp', 'R3')
            p['owner'] = 'R3'
            p['phase'] = 'carried'
            self.grip['R3'] = 1.
        elif event == 'release:fixture':
            p = self.pack_by_owner('R3')
            if not p or self.pack_by_owner('fixture') or self.fixture_progress > 1e-9:
                return self._interlock('R3: đồ gá chưa trống/mở để đặt pin', 'R3')
            p['owner'] = 'fixture'
            p['xyz'] = list(dev.FIXTURE_XYZ)
            self.grip['R3'] = 0.
            self._show_bolts(p)
        elif event == 'clamp':
            if not self.pack_by_owner('fixture'):
                return self._interlock('Chưa có pin trên đồ gá để kẹp', 'FIX')
            self.fixture_progress = 1.
        elif event == 'unclamp':
            self.fixture_progress = 0.
        elif event.startswith('bolt:'):
            p = self.pack_by_owner('fixture')
            if not p or self.fixture_progress < 1-1e-9:
                return self._interlock('R1: chưa kẹp cố định pin trên đồ gá', 'R1')
            index = int(event.split(':')[1])
            if self.torque_ng_armed:
                self.torque_ng_armed = False
                self.retorque = True
                lane.time = 0.
                self.warning = W02
                self.log(f'B{index+1:02d}: '+W02)
                self.swap_status = 'held'
                return 'hold'
            self.retorque = False
            p['bolts'][index] = True
            self._show_bolts(p)
            self.bolt_ready = False
            self.feeder_clock = 0.
            if self.warning == W02:
                self.warning = ''
        elif event == 'grip:R2':
            p = self.pack_by_owner('fixture')
            if not p or self.fixture_progress > 1e-9 or not all(p['bolts']):
                return self._interlock('R2: thành phẩm chưa siết đủ hoặc đồ gá chưa mở', 'R2')
            tcp = multiply(self.line_mount('R2'), forward(self.model, self.r2.q)[-1])
            if math.dist(point(tcp), [dev.FIXTURE_XYZ[0], dev.FIXTURE_XYZ[1], .92]) > .002 or tcp[2][2] > -.99:
                return self._interlock('R2: đầu kẹp chưa đúng vị trí/hướng gắp', 'R2')
            p['owner'] = 'R2'
            self.grip['R2'] = 1.
        elif event == 'release:bin':
            p = self.pack_by_owner('R2')
            slot = len(self.bin_items)
            if not p or slot >= self.cfg['bin_layers'] or slot != lane.variant:
                return self._interlock('R2: thùng thành phẩm không đúng lớp đặt', 'R2')
            p['owner'] = 'bin'
            p['xyz'] = dev.bin_slot_xyz(slot)
            self.packs.remove(p)
            self.bin_items.append({'id': p['id'], 'slot': slot, 'xyz': p['xyz']})
            self.grip['R2'] = 0.
            self.accepted += 1
            self.cycles += 1
            self.finish_times.append(self.swap_elapsed)
            self.log(f'Pin #{p["id"]}: hoàn tất, đặt thùng lớp {slot+1}.')
        return None

    def _show_bolts(self, pack):
        for b, value in zip(self.bolts, pack['bolts']):
            b['installed'] = value

    def devices(self, dt):
        cfg = self.cfg
        if not self.bolt_ready:
            self.feeder_clock += dt
            if self.feeder_clock >= cfg['bolt_feeder_s']:
                self.bolt_ready = True
        if self.bin_exchange is not None:
            self.bin_exchange -= dt
            if self.bin_exchange <= 0:
                self.bin_exchange = None
                self.bin_items = []
                self.log('Đã đổi thùng thành phẩm rỗng.')
        elif self.bin_full() and cfg['auto_bin_exchange'] and not self.r2_in_bin_zone():
            self.bin_exchange = cfg['bin_exchange_s']
            self.log('Thùng đầy: bắt đầu đổi thùng tự động.')
        belt = self.pack_by_owner('belt')
        if belt is None and self.spawn_allowed is False and self.scheduler and self.scheduler.take('pick_clear'):
            self.spawn_allowed = True
        if belt is None and self.spawn_allowed:
            belt = self._spawn()
        if belt is None:
            return None
        if self._belt_step(belt, dt) == 'stop':
            self.scheduler.post('at_stop')
        return None

    def _belt_step(self, belt, dt):
        """Advance the pack on the conveyor: feed, inspect, run/reject, stop at IN#1."""
        cfg = self.cfg
        v = cfg['conveyor_speed_m_s']
        if belt['phase'] == 'idle':
            belt['phase'] = 'feed'
        if belt['phase'] == 'feed':
            x = min(dev.INSPECT_X, belt['xyz'][0]+v*dt)
            belt['xyz'] = [x, .75, dev.BELT_Z]
            if x >= dev.INSPECT_X:
                belt['phase'], belt['clock'] = 'inspect', 0.
        elif belt['phase'] == 'inspect':
            belt['clock'] += dt
            if belt['clock'] >= cfg['inspection_s']:
                self.verified = True
                if belt['inspection'] == 'fail':
                    belt['phase'], belt['clock'] = 'reject', 0.
                    self.warning = WARNING
                    self.log(f'Pin #{belt["id"]}: '+WARNING)
                else:
                    belt['phase'] = 'run'
                    if self.warning == WARNING:
                        self.warning = ''
        elif belt['phase'] == 'run':
            x = min(dev.STOP_X, belt['xyz'][0]+v*dt)
            belt['xyz'] = [x, .75, dev.BELT_Z]
            if x >= dev.STOP_X:
                belt['phase'] = 'stop'
                return 'stop'
        elif belt['phase'] == 'reject':
            belt['clock'] += dt
            u = min(1., belt['clock']/cfg['reject_push_s'])
            self.reject_progress = math.sin(math.pi*u)
            slot = len(self.reject_items)
            floor = dev.reject_slot_xyz(slot)[2]
            belt['xyz'] = [dev.INSPECT_X, .75+.57*min(1, 2*u), dev.BELT_Z-(dev.BELT_Z-floor)*max(0, 2*u-1)]
            if u >= 1:
                self.reject_progress = 0.
                self.packs.remove(belt)
                if slot >= cfg['reject_bin_capacity']:
                    self.reject_items = []
                    self.log('Thùng lỗi đầy: đã đổi thùng lỗi.')
                    slot = 0
                self.reject_items.append({'id': belt['id'], 'xyz': dev.reject_slot_xyz(slot)})
                self.rejected += 1
                self.spawn_allowed = True
        return None

    # ----- manual machine controller (TEACH and JOB CODE) -------------------
    def manual_devices(self, dt):
        """Devices outside the AUTO line program, as on the lab cell where the
        machine controller runs the conveyor independently of the robot mode
        (All_TN-Robot.pdf p.26) and OT#1 drives the end effector
        (huong_dan_thi_nghiem_robot.pdf p.3, p.6, p.10-11)."""
        dt = min(max(dt, 0.), .15)
        if self.estop:
            self.mc_conveyor = False
        else:
            self._manual_conveyor(dt)
            self._manual_clamp(dt)
            self._sync_grippers(dt)
        self._wire_inputs()

    def _manual_conveyor(self, dt):
        if not self.mc_conveyor:
            return
        belt = self.pack_by_owner('belt')
        if belt is None:
            # TN p.26: once the sensor is clear the conveyor carries the next part.
            belt = self._spawn()
        if belt['phase'] == 'stop':
            return
        before = (list(belt['xyz']), belt['phase'], belt['clock'], self.reject_progress)
        self._belt_step(belt, dt)
        if self.check_collisions and belt in self.packs:
            issue = self.collision_world.at('R3', self.r3.q)
            if issue:
                belt['xyz'], belt['phase'], belt['clock'], self.reject_progress = before
                self.mc_conveyor = False
                self.log('Băng tải dừng: pin sắp chạm R3 ('+issue['message']+'). Nâng R3 lên rồi START băng tải.')

    def _manual_clamp(self, dt):
        target = 1. if self.mc_clamp else 0.
        if self.fixture_progress == target:
            return
        step = dt/max(self.cfg['clamp_s'], 1e-9)
        previous = self.fixture_progress
        self.fixture_progress = min(target, previous+step) if target > previous else max(target, previous-step)
        if self.check_collisions:
            for r, e in self.line_robots().items():
                issue = self.collision_world.at(r, e.q)
                if issue:
                    self.fixture_progress = previous
                    self.mc_clamp = previous > .5
                    self.log('Xi lanh kẹp dừng: '+issue['message']+'. Đưa robot ra khỏi đồ gá.')
                    return

    def _tool(self, robot):
        return multiply(self.line_mount(robot), forward(self.model, self.robot_engine(robot).q)[-1])

    def _seat_error(self, robot, center, gap):
        """Why a pack centred at ``center`` does not fit the tool, or None."""
        tcp = self._tool(robot)
        tip = point(tcp)
        if tcp[2][2] > -.99:
            return 'đầu kẹp chưa chúc thẳng xuống'
        if abs(tcp[0][0]) < GRIP_YAW_COS:
            return f'đầu kẹp xoay lệch {math.degrees(math.acos(min(1., abs(tcp[0][0])))):.1f}° so với cạnh dài pin (cho phép ≤ 5°)'
        lateral = math.hypot(tip[0]-center[0], tip[1]-center[1])
        if lateral > GRIP_LATERAL:
            return f'lệch ngang {lateral*1000:.1f} mm (cho phép < {GRIP_LATERAL*1000:.0f} mm)'
        dz = tip[2]-GRIP_HEIGHT-center[2]
        if not gap[0] <= dz <= gap[1]:
            return f'lệch cao {dz*1000:+.1f} mm (cho phép {gap[0]*1000:+.0f}..{gap[1]*1000:+.0f} mm)'
        return None

    def _grip_candidates(self):
        found = []
        belt = self.pack_by_owner('belt')
        if belt and belt['phase'] in ('idle', 'stop'):
            found.append(('băng tải', belt))
        fixture = self.pack_by_owner('fixture')
        if fixture:
            found.append(('đồ gá', fixture))
        return found

    def _place_candidates(self):
        found = []
        if not self.pack_by_owner('fixture'):
            found.append(('fixture', 'đồ gá', list(dev.FIXTURE_XYZ)))
        if not self.pack_by_owner('belt'):
            found.append(('belt', 'điểm dừng băng tải', [dev.STOP_X, .75, dev.BELT_Z]))
        if not self.bin_full():
            found.append(('bin', f'thùng lớp {len(self.bin_items)+1}', dev.bin_slot_xyz(len(self.bin_items))))
        return found

    def _nearest(self, robot, items):
        tip = point(self._tool(robot))
        return min(items, key=lambda item: math.dist(tip, item[-1] if isinstance(item[-1], list) else item[-1]['xyz']), default=None)

    def _try_grip(self, robot):
        for label, pack in self._grip_candidates():
            if pack['owner'] == 'fixture' and self.fixture_progress > 1e-9:
                continue
            if self._seat_error(robot, pack['xyz'], GRIP_GAP) is None:
                pack['owner'], pack['phase'] = robot, 'carried'
                if label == 'băng tải':
                    self.spawn_allowed = True
                self.log(f'{robot}: OT#1 ON — đã kẹp pin #{pack["id"]} từ {label} (IN#6 ON).')
                return
        near = self._nearest(robot, self._grip_candidates())
        hint = ''
        if near:
            label, pack = near
            if pack['owner'] == 'fixture' and self.fixture_progress > 1e-9:
                hint = ' Đồ gá đang kẹp: MỞ KẸP trước khi gắp.'
            elif math.dist(point(self._tool(robot)), pack['xyz']) < .25:
                hint = f' Pin trên {label}: '+(self._seat_error(robot, pack['xyz'], GRIP_GAP) or 'chưa sẵn sàng')+'.'
        self.log(f'{robot}: OT#1 ON — kẹp đóng nhưng không có pin (IN#6 OFF).'+hint)

    def _try_release(self, robot):
        """Open only above a support; otherwise refuse (the pack would fall)."""
        pack = self.pack_by_owner(robot)
        if not pack:
            return True
        for kind, label, xyz in self._place_candidates():
            if kind == 'fixture' and self.fixture_progress > 1e-9:
                continue
            if self._seat_error(robot, xyz, PLACE_GAP) is None:
                if kind == 'bin':
                    self.packs.remove(pack)
                    slot = len(self.bin_items)
                    self.bin_items.append({'id': pack['id'], 'slot': slot, 'xyz': xyz})
                else:
                    pack['owner'], pack['xyz'] = kind, xyz
                    pack['phase'] = 'stop' if kind == 'belt' else 'placed'
                    if kind == 'fixture':
                        self._show_bolts(pack)
                self.log(f'{robot}: OT#1 OFF — đã đặt pin #{pack["id"]} vào {label}.')
                return True
        near = self._nearest(robot, self._place_candidates())
        reason = f' Gần nhất: {near[1]} — '+(self._seat_error(robot, near[2], PLACE_GAP) or 'đồ gá đang kẹp')+'.' if near else ''
        self.warning = W05
        self.log(f'{robot}: '+W05+reason)
        return False

    def _sync_grippers(self, dt):
        step = dt/max(self.cfg['gripper_s'], 1e-9)
        for robot in ('R2', 'R3'):
            e = self.robot_engine(robot)
            command = bool(e.io['outputs'][0])
            if command != self.grip_cmd[robot]:
                if not command and not self._try_release(robot):
                    e.io['outputs'][0] = True          # jaws stay closed
                    if e.status == 'running':
                        e.status, e.phase = 'held', W05
                    continue
                if not command and self.warning == W05:
                    self.warning = ''
                self.grip_cmd[robot] = command
            target = 1. if self.grip_cmd[robot] else 0.
            if self.grip[robot] == target:
                continue
            self.grip[robot] = min(target, self.grip[robot]+step) if target else max(0., self.grip[robot]-step)
            if target and self.grip[robot] >= 1.:
                self._try_grip(robot)

    def _wire_inputs(self):
        """Copy MC signals to IN#1-8 of every controller when they change, so a
        manual IN# toggle on the I/O page stays until the real signal moves."""
        signals = self.signals()
        for number, key, _, _ in dev.IO_MAP:
            for robot, e in self.line_robots().items():
                value = self.holding(robot) if key == 'gripper_part' else bool(signals[key])
                if self.line_inputs.get((robot, key)) != value:
                    self.line_inputs[(robot, key)] = value
                    e.io['inputs'][number-1] = value

    def tick(self, dt):
        if self.program_mode == 'code' or self.pendant.mode == 'teach':
            result = super().tick(dt)
            self.manual_devices(dt)
            return result
        if self.swap_status != 'running' or not self.servo or self.estop or not self.scheduler:
            return
        dt = min(max(dt, 0), .15)
        self.swap_elapsed += dt
        self.lift_timing.settings = self.settings
        increment = timing.override_increment(self.lift_timing, dt)
        self.devices(dt)
        result = self.scheduler.tick(dt, increment, self.on_motion, self.on_complete, self.swap_step)
        if isinstance(result, dict):
            self.alarm(result)
        elif result in ('step', 'hold'):
            self.swap_status = 'held'

    def alarm(self, issue):
        super().alarm(issue)
        self.r3.servo = False
        self.r3.status = 'alarm'

    # ----- commands ----------------------------------------------------
    def command(self, data):
        name = data.get('command')
        if name == 'line_next_quality' or name == 'line_inspection':
            if self.pendant.mode == 'remote':
                raise ValueError('Rời REMOTE trước khi đổi kết quả mô phỏng.')
            if data.get('value') not in ('pass', 'fail'):
                raise ValueError('Chọn Đạt hoặc Lỗi.')
            self.next_inspection = data['value']
            for p in self.packs:
                if p['owner'] == 'belt' and p['phase'] == 'idle':
                    p['inspection'] = data['value']
            return
        if name == 'safety_input':
            kind, value = data.get('name'), data.get('value')
            if kind not in ('door', 'curtain') or not isinstance(value, bool):
                raise ValueError('safety_input cần name door/curtain và value boolean.')
            setattr(self, 'door_closed' if kind == 'door' else 'curtain_clear', value)
            if not value and self.pendant.mode != 'teach':
                if self.swap_status == 'running':
                    self.swap_status = 'held'
                self.safety_stop = True
                self.warning = W04
                self.log(W04)
            return
        if name == 'safety_reset':
            if not (self.door_closed and self.curtain_clear):
                raise ValueError('Đóng cửa an toàn và giải phóng màn sáng trước khi xác nhận.')
            self.safety_stop = False
            if self.warning == W04:
                self.warning = ''
            self.log('Đã xác nhận mạch an toàn. Nhấn START để tiếp tục.')
            return
        if name == 'bin_exchange':
            if self.r2_in_bin_zone():
                raise ValueError('R2 đang ở vùng thùng; chờ R2 rời thùng rồi đổi thùng.')
            if self.bin_exchange is None:
                self.bin_exchange = self.cfg['bin_exchange_s']
                self.log('Đổi thùng thành phẩm (thao tác người vận hành).')
            return
        if name == 'torque_ng':
            self.torque_ng_armed = True
            self.log('Mô phỏng: bu lông kế tiếp sẽ báo lực siết không đạt.')
            return
        if name in ('mc_conveyor', 'mc_clamp'):
            if self.pendant.mode == 'remote':
                raise ValueError('Rời REMOTE trước khi điều khiển thiết bị.')
            if not self.manual_line():
                raise ValueError('AUTO: băng tải và đồ gá do chương trình dây chuyền điều khiển. Chọn TEACH hoặc JOB CODE để điều khiển tay.')
            if not isinstance(data.get('value'), bool):
                raise ValueError(name+' cần value boolean.')
            if self.estop:
                raise ValueError('RESET dừng khẩn trước khi chạy thiết bị.')
            if name == 'mc_conveyor':
                self.mc_conveyor = data['value']
                self.log('Machine Controller: băng tải '+('START (DI_0)' if data['value'] else 'STOP (DI_1)')+'.')
            else:
                self.mc_clamp = data['value']
                self.log('Van đồ gá: '+('KẸP' if data['value'] else 'MỞ KẸP')+'.')
            return
        if name == 'line_option':
            if 'auto_bin' in data:
                if not isinstance(data['auto_bin'], bool):
                    raise ValueError('auto_bin phải là boolean.')
                self.cfg['auto_bin_exchange'] = data['auto_bin']
            return
        holding = any(self.holding(r) for r in ROBOTS)
        leaving_auto = not self.manual_line() and (name == 'pendant_mode' and data.get('value') == 'teach' or name == 'program_mode')
        if holding and (leaving_auto or name == 'station_config'):
            raise ValueError('Robot đang giữ pin. STOP rồi khôi phục cảnh trước khi đổi chế độ.')
        if name in ('line_next', 'scenario_reset'):
            if self.pendant.mode == 'remote':
                raise ValueError('Rời REMOTE trước khi thiết lập dây chuyền.')
            if self.swap_status in ('running', 'held'):
                raise ValueError('STOP trước khi khôi phục cảnh.')
            if self.estop or self.collision_alarm:
                raise ValueError('RESET trước khi khôi phục cảnh.')
            fresh = BatteryLine(self.model, self.check_collisions)
            fresh.positions = self.positions
            fresh.r2.positions = self.r2.positions
            fresh.r3.positions = self.r3.positions
            fresh.settings = self.settings.copy()
            fresh.bolts = fresh.make_bolts()
            fresh.next_id = self.next_id
            fresh.accepted, fresh.rejected, fresh.cycles = self.accepted, self.rejected, self.cycles
            fresh.next_inspection = self.next_inspection
            fresh.cfg['auto_bin_exchange'] = self.cfg['auto_bin_exchange']
            fresh.reset_line_state()
            self.__dict__.update(fresh.__dict__)
            self.pendant.s = self
            self.collision_world.station = self
            self.motion_guard, self.r2.motion_guard, self.r3.motion_guard = self.guard_r1, self.guard_r2, self.guard_r3
            self.bind_guards()
            self.set_servo(False)
            self.pendant.ready = False
            return
        if name == 'swap_prepare' and self.program_mode == 'sequence':
            if self.swap_status != 'ready':
                raise ValueError('Khôi phục cảnh trước khi CHECK.')
            if self.pendant.mode != 'play':
                raise ValueError('Chọn PLAY để CHECK dây chuyền.')
            self.prepare_swap()
            return
        if name in ('swap_start', 'swap_step') and self.program_mode == 'sequence':
            if self.pendant.mode == 'teach':
                raise ValueError('Chọn PLAY để chạy dây chuyền.')
            self.motion_allowed()
            if self.collision_alarm:
                raise ValueError('RESET báo va chạm trước khi chạy.')
            if self.safety_stop or not (self.door_closed and self.curtain_clear):
                raise ValueError('Dừng bảo vệ: đóng cửa/màn sáng và XÁC NHẬN AN TOÀN trước khi START.')
            if self.swap_status not in ('ready', 'held'):
                raise ValueError('Khôi phục cảnh trước khi chạy lại.')
            if not self.scheduler:
                raise ValueError('CHECK IK + VA CHẠM trước khi START.')
            self.swap_status = 'running'
            self.swap_step = name == 'swap_step'
            self.log('FWD: chạy tới ranh giới đoạn kế tiếp rồi HOLD.' if self.swap_step else 'START dây chuyền song song.')
            return
        if name == 'station_mode':
            if data.get('enabled') is False:
                raise ValueError('Dây chuyền dùng bố trí ba robot; dùng TEACH để thao tác R1/R2.')
        if name == 'station_config':
            if self.swap_status != 'ready' or self.scheduler and self.swap_elapsed > 0:
                raise ValueError('Cấu hình chỉ đổi khi dây chuyền sẵn sàng; khôi phục cảnh trước.')
            self.scheduler = None
            self.programs = None
        super().command(data)
        self.r3.servo = self.servo
        if name in ('stop', 'estop', 'reset'):
            self.r3.command(data)
            self.spindle = False
        if name == 'station_config':
            self.bolts = self.make_bolts()
            self.reset_line_state_keep_counts()
        if name in ('pendant_mode', 'program_mode'):
            self.plans = {}
            self.scheduler = None
            self.programs = None
            self._enter_manual() if self.manual_line() else self._leave_manual()

    def manual_line(self):
        """TEACH or JOB CODE: devices follow the operator / OT#1, not the AUTO program."""
        return self.pendant.mode == 'teach' or self.program_mode == 'code'

    def _enter_manual(self):
        # Adopt the current device state so nothing moves on the mode change.
        self.mc_clamp = self.fixture_progress > .5
        for robot in ('R2', 'R3'):
            closed = self.holding(robot) or self.grip[robot] > .5
            self.grip_cmd[robot] = closed
            self.robot_engine(robot).io['outputs'][0] = closed
        self.line_inputs = {}

    def _leave_manual(self):
        self.mc_conveyor = False

    def reset_line_state_keep_counts(self):
        for b in self.bolts:
            b['installed'] = False
        for p in self.packs:
            p['bolts'] = [False]*len(self.bolts)

    # ----- snapshot ------------------------------------------------------
    def takt(self):
        times = self.finish_times
        gaps = [b-a for a, b in zip(times, times[1:])][-5:]
        average = sum(gaps)/len(gaps) if gaps else None
        return {'last': round(gaps[-1], 2) if gaps else None, 'average': round(average, 2) if average else None,
                'per_hour': round(3600/average) if average else None, 'nominal': round(self.nominal_takt(), 2) if self.programs else None,
                'finished': len(times)}

    def signals(self):
        belt = self.pack_by_owner('belt')
        fixture = self.pack_by_owner('fixture')
        robot = self.pendant.robot if self.pendant.mode == 'teach' else 'R3' if self.holding('R3') else 'R2'
        on_belt = lambda x, r=.2: bool(belt and abs(belt['xyz'][1]-.75) < .15 and abs(belt['xyz'][0]-x) <= r)
        values = {
            'presence': on_belt(-1.18),
            'inspection': bool(belt and belt['phase'] == 'inspect'),
            'at_stop': bool(belt and belt['phase'] == 'stop'),
            'inspection_ok': bool(belt and belt['phase'] in ('run', 'stop')),
            'fixture_part': bool(fixture),
            'clamp_closed': self.fixture_progress >= 1-1e-9,
            'clamp_open': self.fixture_progress <= 1e-9,
            'gripper_part': self.holding(robot) or self.holding('R3') or self.holding('R2'),
            'bolt_ready': self.bolt_ready,
            'safety_ok': self.door_closed and self.curtain_clear and not self.safety_stop,
            'bin_full': self.bin_full(),
            'conveyor_running': bool(belt and belt['phase'] in ('feed', 'run') and (self.swap_status == 'running' or self.mc_conveyor and self.manual_line())),
        }
        return values

    def snapshot(self):
        signals = self.signals()
        if self.program_mode == 'sequence':
            for number, key, _, _ in dev.IO_MAP:
                self.io['inputs'][number-1] = bool(signals[key])
        data = super().snapshot()
        f = data['station']
        data['tool_turning'] = self.spindle and self.swap_status == 'running'
        data['layout'] = {**data['layout'], 'mounts': MOUNTS, 'line_parts': self.static_parts}
        for r, e in self.line_robots().items():
            frames = [multiply(self.line_mount(r), m) for m in forward(self.model, e.q)]
            c = coordinates.snapshot(self.model, e.q, e.tool, 'R2' if r == 'R3' else r)
            c['world_tcp'] = to_pose(frames[-1])
            f[r.lower()+'_frames'] = frames
            f[r.lower()+'_coordinates'] = c
            f[r.lower()+'_joints'] = list(map(math.degrees, e.q))
            data.setdefault('robots', {})[r] = {'joints': f[r.lower()+'_joints'], 'coordinates': c,
                                               'positions': e.positions, 'tool': e.tool, 'io': e.io,
                                               'gripper': r != 'R1', 'holding': self.holding(r)}
        io_robot = next(r for r in ROBOTS if self.robot_engine(r) is self.io_engine())
        data['pendant'] = {**data['pendant'], 'io': self.io_engine().io, 'io_robot': io_robot}
        data['r3_positions'] = self.r3.positions
        lanes = {name: {**lane.public(), 'label': LANE_LABELS[name]} for name, lane in self.scheduler.lanes.items()} if self.scheduler else {}
        belt = self.pack_by_owner('belt')
        lanes['CONV'] = {'label': LANE_LABELS['CONV'], 'phase': {'idle': 'Pin chờ ở đầu vào', 'feed': 'Cấp pin tới vùng kiểm tra',
                         'inspect': 'Đang kiểm tra', 'reject': 'Đẩy pin lỗi vào thùng lỗi', 'run': 'Chạy tới điểm dừng',
                         'stop': 'Dừng tại chặn cuối (IN#1)'}.get(belt['phase'], '') if belt else 'Chờ R3 nhấc pin',
                         'state': 'run' if signals['conveyor_running'] else 'wait', 'waiting': None if belt else 'pick_clear'}
        f.update(stages=STAGES, stage=0, zone='Song song', carry='R2' if self.holding('R2') else 'R3' if self.holding('R3') else None,
                 old_at=self.pack_owner, new_at='hidden',
                 speed_effective=round(100*getattr(self.lift_timing, 'override_rate', self.settings['speed']/100), 1),
                 line=True, prepared=bool(self.scheduler), verified=self.verified)
        fixture = self.pack_by_owner('fixture')
        data['line'] = {
            'packs': [{'id': p['id'], 'inspection': p['inspection'], 'owner': p['owner'], 'phase': p['phase'],
                       'xyz': p['xyz'], 'bolts': p['bolts']} for p in self.packs],
            'bin_items': self.bin_items, 'reject_items': self.reject_items,
            'bin_capacity': self.cfg['bin_layers'], 'bin_full': self.bin_full(),
            'bin_exchange': None if self.bin_exchange is None else round(self.bin_exchange, 2),
            'auto_bin_exchange': self.cfg['auto_bin_exchange'],
            'accepted': self.accepted, 'rejected': self.rejected, 'cycles': self.cycles,
            'product': fixture['id'] if fixture else (belt['id'] if belt else self.next_id-1),
            'next_inspection': self.next_inspection, 'warning': self.warning,
            'fixture_progress': round(self.fixture_progress, 4), 'fixture_clamped': self.fixture_progress >= 1-1e-9,
            'fixture_parts': self.fixture_parts(), 'grip': self.grip,
            'conveyor_running': signals['conveyor_running'], 'conveyor_speed': self.cfg['conveyor_speed_m_s'],
            'sensor_presence': signals['presence'], 'sensor_inspection': signals['inspection'], 'sensor_stop': signals['at_stop'],
            'reject_progress': self.reject_progress, 'spindle': self.spindle, 'bolt_ready': self.bolt_ready,
            'safety': {'door_closed': self.door_closed, 'curtain_clear': self.curtain_clear, 'stop': self.safety_stop},
            'lanes': lanes, 'takt': self.takt(), 'certificate': self.certificate, 'tokens': dict(self.scheduler.tokens) if self.scheduler else {},
            'io_map': [{'input': n, 'signal': key, 'label': label, 'ref': ref, 'value': bool(signals[key])} for n, key, label, ref in dev.IO_MAP],
            'mc': {'available': self.manual_line(), 'conveyor': self.mc_conveyor, 'clamp': self.mc_clamp,
                   'ot1': {r: bool(self.robot_engine(r).io['outputs'][0]) for r in ('R2', 'R3')}},
            'continuous': True, 'config': {k: self.cfg[k] for k in ('conveyor_speed_m_s', 'gripper_s', 'clamp_s', 'spindle_s', 'feed_m', 'bin_layers', 'inspection_s')},
        }
        return data
