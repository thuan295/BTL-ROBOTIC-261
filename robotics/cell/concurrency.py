"""Certification of the parallel schedule, independent of timing.

1. Happens-before: lanes are unrolled for several cycles. Program order and
   token matching (k-th post releases the k-th wait) give edges X -> Y meaning
   "X ends before Y starts". Two segments of different lanes MAY run at the
   same time unless one reaches the other. This holds for every SPEED
   override, HOLD, FWD and every WAIT duration, so no timing is assumed.
2. Device-state assumptions: a segment that assumes the clamp open, the
   fixture empty or the belt idle must not overlap the device action that
   changes it, and the number of state changes before it must match.
3. Geometry: every robot segment is swept against the static cell plus the
   union of device states it may meet (collision.sweep_curve, 2.5 mm probes).
   Each pair that may overlap is checked pose-against-pose. Within a probe
   leaf every robot point moves <= SWEEP_STEP/2 (1.25 mm). The certifier keeps
   every THIN-th leaf plus the last one, so each probed pose lies within
   THIN/2+1 leaves of a kept pose: <= MARGIN = (THIN/2+1)*1.25 mm. Two robots
   checked with clearance CLEARANCE + 2*MARGIN therefore keep >= CLEARANCE
   (3 mm) at every pose of the continuous motions, for every timing.
"""
from .collision import Bounds, bounds_overlap, robots_touch, CLEARANCE, SWEEP_STEP
from .line_schedule import ROBOTS

TOGGLES = {
    # state: (nodes that set it, nodes that clear it)
    'clamp': ((('FIX', 'CLAMP'),), (('FIX', 'UNCLAMP'),)),
    'fixture_pack': ((('R3', 'RELEASE'),), (('R2', 'GRIP'),)),
    'stop_pack': ((('CONV', 'FEED_BELT'),), (('R3', 'GRIP'),)),
}


def unroll(programs, cycles):
    nodes, lanes = [], {}
    for lane, program in programs.items():
        sequence = []
        for i, seg in enumerate(program['prologue']):
            sequence.append(len(nodes))
            nodes.append({'lane': lane, 'key': (lane, 'P', i), 'seg': seg, 'cycle': -1})
        for c in range(cycles):
            for i, seg in enumerate(program['variants'][0]):
                sequence.append(len(nodes))
                nodes.append({'lane': lane, 'key': (lane, 'C', i), 'seg': seg, 'cycle': c})
        lanes[lane] = sequence
    return nodes, lanes


def happens_before(programs, initial, cycles=4):
    nodes, lanes = unroll(programs, cycles)
    succ = [set() for _ in nodes]
    for sequence in lanes.values():
        for a, b in zip(sequence, sequence[1:]):
            succ[a].add(b)
    producers, consumers = {}, {}
    for sequence in lanes.values():
        for n in sequence:
            seg = nodes[n]['seg']
            if seg.get('post'):
                producers.setdefault(seg['post'], []).append(n)
            if seg['kind'] == 'WAIT' and not seg['wait'].startswith('?'):
                consumers.setdefault(seg['wait'], []).append(n)
    position = {n: i for sequence in lanes.values() for i, n in enumerate(sequence)}
    lane_of = {n: nodes[n]['lane'] for n in range(len(nodes))}
    for token, waits in consumers.items():
        made = producers.get(token, [])
        for m, w in enumerate(waits):
            k = m-initial.get(token, 0)
            if k < 0:
                continue
            if k >= len(made):
                break
            sequence = lanes[lane_of[w]]
            nxt = position[w]+1
            if nxt < len(sequence):
                succ[made[k]].add(sequence[nxt])
    # Topological order; a cycle would be a deadlock of the handshakes.
    indegree = [0]*len(nodes)
    for edges in succ:
        for b in edges:
            indegree[b] += 1
    order = [n for n in range(len(nodes)) if indegree[n] == 0]
    for n in order:
        for b in succ[n]:
            indegree[b] -= 1
            if indegree[b] == 0:
                order.append(b)
    if len(order) != len(nodes):
        raise ValueError('Liên động dây chuyền bị khóa chết (vòng chờ token).')
    reach = [0]*len(nodes)
    for n in reversed(order):
        bits = 0
        for b in succ[n]:
            bits |= (1 << b) | reach[b]
        reach[n] = bits
    return nodes, reach


def concurrent(reach, a, b):
    return not (reach[a] >> b) & 1 and not (reach[b] >> a) & 1


def overlap_pairs(programs, initial, cycles=4):
    """Structural segment pairs of different lanes that may run at the same time."""
    nodes, reach = happens_before(programs, initial, cycles)
    pairs = set()
    for a in range(len(nodes)):
        for b in range(a+1, len(nodes)):
            if nodes[a]['lane'] != nodes[b]['lane'] and concurrent(reach, a, b):
                pairs.add(tuple(sorted((nodes[a]['key'], nodes[b]['key']))))
    return pairs, nodes, reach


def check_states(nodes, reach):
    """Verify the device-state assumptions recorded in each segment's scene."""
    def matches(node, selectors):
        return any(node['lane'] == lane and node['seg']['kind'] == kind for lane, kind in selectors)
    problems = []
    for n, node in enumerate(nodes):
        scene = node['seg'].get('scene') or {}
        required = {}
        if scene.get('fixture') == 'open':
            required['clamp'] = 0
        if scene.get('fixture_pack') is False:
            required['fixture_pack'] = 0
        if scene.get('stop_pack') is False and scene.get('belt') is False:
            required['stop_pack'] = 0
        if scene.get('stop_pack') is True:
            required['stop_pack'] = 1
        for state, value in required.items():
            setters, clearers = TOGGLES[state]
            count = 0
            for m, other in enumerate(nodes):
                if m == n:
                    continue
                toggle = 1 if matches(other, setters) else -1 if matches(other, clearers) else 0
                if not toggle:
                    continue
                if concurrent(reach, m, n):
                    problems.append(f"{node['key']} giả định {state}={value} nhưng có thể chạy cùng {other['key']}")
                    break
                if (reach[m] >> n) & 1:
                    count += toggle
            else:
                if count != value:
                    problems.append(f"{node['key']} giả định {state}={value}, thực tế {count}")
        if scene.get('belt') is False:
            for m, other in enumerate(nodes):
                if other['lane'] == 'CONV' and other['seg']['kind'] == 'FEED_BELT' and concurrent(reach, m, n):
                    problems.append(f"{node['key']} giả định băng tải dừng nhưng có thể chạy cùng {other['key']}")
                    break
    return problems


CHUNK = 24
THIN = 8
MARGIN = (THIN//2+1)*SWEEP_STEP/2
PAIR_CLEARANCE = CLEARANCE+2*MARGIN


def thin(leaves):
    if len(leaves) <= 2:
        return list(leaves)
    kept = leaves[::THIN]
    if (len(leaves)-1) % THIN:
        kept.append(leaves[-1])
    return kept


def part_bounds(items):
    """Per-part union bounds over several poses: [(key, Bounds)]. A robot is a
    chain of thin parts, so these are far tighter than one box around it."""
    groups = {}
    for _, _, (caps, tools, payload, _) in items:
        for i, v in enumerate(caps):
            groups.setdefault(('c', i), []).append(v)
        for i, v in enumerate(tools):
            groups.setdefault(('t', i), []).append(v)
        if payload:
            groups.setdefault('p', []).append(payload)
    return [Bounds(v) for v in groups.values()]


def parts_apart(a, b):
    return not any(bounds_overlap(x, y, PAIR_CLEARANCE) for x in a for y in b)


class PairChecker:
    """Robot-pair test over thinned probe poses with a bounds hierarchy:
    segment -> chunks of consecutive poses -> pose, each level pruned by
    per-part union bounds. Pruning is exact (bounds farther apart than the
    pair clearance cannot touch); surviving pose pairs use robots_touch."""

    def __init__(self, world):
        self.world = world
        self.cache = {}

    def volumes(self, robot, key, leaves):
        if key not in self.cache:
            chunks = []
            leaves = thin(leaves)
            for i in range(0, len(leaves), CHUNK):
                part = [(q, h, self.world.volumes(robot, q, h)) for q, h in leaves[i:i+CHUNK]]
                chunks.append((part_bounds(part), part))
            whole = [b for c in chunks for b in c[0]]
            self.cache[key] = (chunks, whole)
        return self.cache[key]

    def clear(self, ra, ka, la, rb, kb, lb):
        chunks_a, whole_a = self.volumes(ra, ka, la)
        chunks_b, whole_b = self.volumes(rb, kb, lb)
        if not chunks_a or not chunks_b or parts_apart(whole_a, whole_b):
            return None
        near_b = [c for c in chunks_b if not parts_apart(whole_a, c[0])]
        for parts_a, items_a in chunks_a:
            if parts_apart(parts_a, whole_b):
                continue
            for parts_b, items_b in near_b:
                if parts_apart(parts_a, parts_b):
                    continue
                for qa, ha, va in items_a:
                    for qb, hb, vb in items_b:
                        if not bounds_overlap(va[3], vb[3], PAIR_CLEARANCE):
                            continue
                        part = robots_touch(va, vb, PAIR_CLEARANCE)
                        if part:
                            return {'robot': ra, 'part': part, 'obstacle': rb,
                                    'message': f'{ra}: {part} có thể chạm {rb} khi chạy song song'}
        return None


def certify(world, programs, leaves, initial, cycles=4):
    """Raise ValueError with the first conflict; return a short report."""
    pairs, nodes, reach = overlap_pairs(programs, initial, cycles)
    problems = check_states(nodes, reach)
    if problems:
        raise ValueError('Liên động thiết bị: '+problems[0])
    checker = PairChecker(world)
    variants = {lane: len(programs[lane]['variants']) for lane in programs}
    checked = 0
    for a, b in sorted(pairs):
        if a[0] not in ROBOTS or b[0] not in ROBOTS:
            continue
        for va in range(variants[a[0]] if a[1] == 'C' else 1):
            for vb in range(variants[b[0]] if b[1] == 'C' else 1):
                ka, kb = (*a, va), (*b, vb)
                if ka not in leaves or kb not in leaves:
                    continue
                checked += 1
                issue = checker.clear(a[0], ka, leaves[ka], b[0], kb, leaves[kb])
                if issue:
                    raise ValueError(f"VA CHẠM SONG SONG {a[0]} đoạn {a[2]} / {b[0]} đoạn {b[2]}: "+issue['message'])
    return {'pairs': len(pairs), 'checked': checked}
