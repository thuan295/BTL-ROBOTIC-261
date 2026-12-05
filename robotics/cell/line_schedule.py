"""Parallel lanes for the battery line, synchronised by handshake tokens.

Each lane (R1, R2, R3, FIX) runs a prologue once, then repeats one cycle per
product. A cycle can have variants with identical token structure:
R1 alternates its serpentine bolt order, R2 picks its bin-slot route.
A WAIT segment consumes one token; ``post`` produces one when a segment ends.
The k-th wait on a token is released by the k-th post (after initial tokens),
which makes the happens-before analysis in concurrency.py exact.
Robot motion advances by the shared SPEED-override increment, so all robots
keep their relative timing; device/process segments advance in real time.
"""

LANES = ('CONV', 'R3', 'FIX', 'R1', 'R2')
ROBOTS = ('R1', 'R2', 'R3')
INITIAL_TOKENS = {'fixture_free': 1}
MOTION = ('MOVJ', 'MOVL', 'FEED')
PROCESS = ('GRIP', 'RELEASE', 'CLAMP', 'UNCLAMP', 'FEED')


def segment(lane, kind, phase, **extra):
    item = {'lane': lane, 'kind': kind, 'phase': phase, 'wait': None, 'post': None, 'event': None,
            'holding': False, 'duration': 0., 'process': kind in PROCESS, 'scene': {}}
    item.update(extra)
    return item


def conveyor_lane():
    """Structure of the conveyor for the happens-before graph (runtime is device code)."""
    return {'prologue': [], 'variants': [[segment('CONV', 'FEED_BELT', 'Cấp pin tới điểm dừng', post='at_stop'),
                                         segment('CONV', 'WAIT', 'Chờ R3 nhấc pin', wait='pick_clear')]]}


class Lane:
    def __init__(self, name, program):
        self.name = name
        self.prologue = program['prologue']
        self.variants = program['variants']
        self.in_prologue = bool(self.prologue)
        self.index = 0
        self.time = 0.
        self.variant = 0
        self.cycle = 0
        self.state = 'run'
        self.waiting = None

    def segments(self):
        return self.prologue if self.in_prologue else self.variants[self.variant]

    def current(self):
        segs = self.segments()
        return segs[self.index] if self.index < len(segs) else None

    def advance(self, select):
        self.index += 1
        self.time = 0.
        if self.index >= len(self.segments()):
            if self.in_prologue:
                self.in_prologue = False
            else:
                self.cycle += 1
            self.index = 0
            self.variant = select(self) if not self.in_prologue else 0

    def public(self):
        seg = self.current()
        progress = min(1., self.time/seg['duration']) if seg and seg.get('duration') else 0.
        return {'phase': seg['phase'] if seg else '', 'kind': seg['kind'] if seg else '',
                'state': self.state, 'waiting': self.waiting, 'cycle': self.cycle,
                'index': self.index, 'count': len(self.segments()), 'prologue': self.in_prologue,
                'progress': round(progress, 3)}

    def dump(self):
        return {k: getattr(self, k) for k in ('in_prologue', 'index', 'time', 'variant', 'cycle', 'state', 'waiting')}


class Scheduler:
    """Advances every lane in one tick; tokens posted this tick may release
    waits in the same tick. The caller performs events and motion sampling."""

    def __init__(self, programs, select, ready=None):
        self.lanes = {name: Lane(name, programs[name]) for name in programs}
        self.tokens = dict(INITIAL_TOKENS)
        self.select = select
        self.ready = ready or (lambda lane, seg: True)

    def take(self, token):
        if self.tokens.get(token, 0) > 0:
            self.tokens[token] -= 1
            return True
        return False

    def post(self, token):
        self.tokens[token] = self.tokens.get(token, 0)+1

    def tick(self, dt, increment, on_motion, on_complete, single_step=False):
        """Returns True when a segment finished (for FWD single-step HOLD)."""
        remaining = {name: 1. for name in self.lanes}
        finished = False
        progress = True
        guard = 0
        while progress and guard < 64:
            progress = False
            guard += 1
            for name, lane in self.lanes.items():
                if remaining[name] <= 1e-9:
                    continue
                seg = lane.current()
                if seg is None:
                    continue
                if seg['kind'] == 'WAIT':
                    token = seg['wait']
                    ok = self.ready(lane, seg) if token.startswith('?') else self.take(token)
                    if not ok:
                        lane.state, lane.waiting = 'wait', token
                        continue
                    lane.state, lane.waiting = 'run', None
                    issue = on_complete(lane, seg)
                    if issue:
                        return issue
                    if seg.get('post'):
                        self.post(seg['post'])
                    lane.advance(self.select)
                    progress = True
                    continue
                if lane.time == 0. and not self.ready(lane, seg):
                    lane.state, lane.waiting = 'wait', seg['kind']
                    continue
                lane.state, lane.waiting = 'run', None
                rate = dt if seg['process'] else increment
                if rate <= 1e-12:
                    remaining[name] = 0.
                    continue
                needed = (seg['duration']-lane.time)/rate
                used = min(remaining[name], needed)
                lane.time = min(seg['duration'], lane.time+used*rate)
                remaining[name] -= used
                issue = on_motion(lane, seg)
                if issue:
                    return issue
                if lane.time >= seg['duration']-1e-12:
                    issue = on_complete(lane, seg)
                    if issue:
                        return issue
                    if seg.get('post'):
                        self.post(seg['post'])
                    lane.advance(self.select)
                    finished = True
                    progress = True
                    if single_step:
                        return 'step'
        return 'step' if finished and single_step else None
