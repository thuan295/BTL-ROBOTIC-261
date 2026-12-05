"""Devices of the battery line: one geometry source for rendering and collision.

The conveyor stops a pack against an end stopper; the at-stop photo-eye is the
robot's IN#1 (All_TN-Robot.pdf p.26: the conveyor stops when its sensor is
blocked). The fixture is a 3-2-1 nest: two rest rails, fixed datum stops on the
-X and -Y faces and two pneumatic clampers pushing from +X and +Y. Device and
process times are real time; robot motion follows the SPEED override.
This is a geometric/interlock simulation: no forces, torque or real I/O.
"""
import json
from pathlib import Path

from . import layout

MOUNTS = {'R1': layout.R1_MOUNT, 'R2': [1250, -150, 450, 0, 0, 90], 'R3': [610, 650, 450, 0, 0, -90]}
CONFIG = Path(__file__).resolve().parents[2]/'config'/'battery_line.json'
PACK = [.4, .316, .092]
PACK_Z = .006          # collision box offset used since v4 (rests on supports)
STOP_X = 0.            # pack centre at the conveyor stop (R3 pick)
INFEED_X = -1.32
INSPECT_X = -.55
BELT_Z = .46
FIXTURE_XYZ = [.61, 0., .88]
BIN_XY = [1.4, -.72]
BIN_FLOOR = .40
REJECT_XY = [-.55, 1.32]
REJECT_FLOOR = .08
DEFAULTS = {'conveyor_speed_m_s': .25, 'inspection_s': .8, 'reject_push_s': 1.2, 'gripper_s': .2,
            'clamp_s': .3, 'spindle_s': .5, 'thread_pitch_mm': .8, 'spindle_turns': 6,
            'torque_check_s': .05, 'bolt_feeder_s': .3, 'bolt_approach_mm': 50, 'bin_layers': 3,
            'bin_exchange_s': 5., 'auto_bin_exchange': True, 'reject_bin_capacity': 3}


def load_config(path=CONFIG):
    try:
        raw = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        raw = {}
    data = {**DEFAULTS, **{k: v for k, v in raw.items() if k in DEFAULTS}}
    for key, value in data.items():
        if key == 'auto_bin_exchange':
            if not isinstance(value, bool):
                raise ValueError('battery_line.json: auto_bin_exchange phải là true/false.')
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise ValueError(f'battery_line.json: {key} phải là số dương.')
    if not 1 <= data['bin_layers'] <= 3 or int(data['bin_layers']) != data['bin_layers']:
        raise ValueError('battery_line.json: bin_layers từ 1 đến 3 (chiều sâu thùng).')
    data['bin_layers'] = int(data['bin_layers'])
    data['feed_m'] = data['thread_pitch_mm']*data['spindle_turns']/1000
    return data


def part(name, size, xyz, owner='cell'):
    return {'name': name, 'size': list(size), 'xyz': list(xyz), 'owner': owner}


def pack_part(name, xyz, owner):
    return part(name, PACK, [xyz[0], xyz[1], xyz[2]+PACK_Z], owner)


def bin_slot_xyz(slot):
    return [BIN_XY[0], BIN_XY[1], BIN_FLOOR+PACK[2]/2+PACK[2]*slot]


def reject_slot_xyz(slot):
    return [REJECT_XY[0], REJECT_XY[1], REJECT_FLOOR+PACK[2]/2+PACK[2]*min(slot, 2)]


def structures():
    """Static solids. Both open bins, the end stopper, fixture frame and fence."""
    items = [part('sàn', [4.5, 3.5, .07], [.35, .05, -.055])]
    # Belt 1 (infeed/inspection side) and belt 2 extended to the end stopper.
    for x, length in [(-1.12, .76), (-.23, .96)]:
        items.append(part('mặt băng tải', [length, .44, .035], [x, .75, .4025]))
        for y in (.51, .99):
            items.append(part('khung băng tải', [length, .025, .065], [x, y, .38]))
        for dx in (-length/2+.08, length/2-.08):
            for y in (.56, .94):
                items.append(part('chân băng tải', [.035, .035, .36], [x+dx, y, .18]))
    # Low stopper lip catches the pack's lower edge below the open gripper jaws.
    items.append(part('chặn cuối băng', [.02, .36, .015], [STOP_X+.2+.015, .75, .4275]))
    for y in (.54, .96):
        items.append(part('giá chặn cuối', [.03, .03, .08], [STOP_X+.215, y, .44]))
    items.extend(part(p['name'], p['size'], p['xyz'], 'mount:R1') for p in layout.R1_SUPPORT)
    for r in ('R2', 'R3'):
        x, y, z = MOUNTS[r][:3]
        items.append(part('bệ '+r, [.28, .28, z/1000], [x/1000, y/1000, z/2000], 'mount:'+r))
    for p in layout.LIFT_FRAME:
        items.append(part('khung đồ gá', p['size'], [p['xyz'][0]+.61, p['xyz'][1], p['xyz'][2]+.82]))
    for p in layout.LIFT_PADS:
        items.append(part('gối đồ gá', p['size'], [p['xyz'][0]+.61, p['xyz'][1], p['xyz'][2]+.82]))
    for x in (.50, .72):
        items.append(part('chân đồ gá', [.04, .04, .80], [x, .25, .40]))
    # 3-2-1 nest: X datum stops (-X face), Y datum stops (-Y face), clamp brackets.
    items.append(part('dầm chặn chuẩn X', [.03, .36, .02], [.39, 0, .825]))
    for y in (-.13, .13):
        items.append(part('chặn chuẩn X', [.02, .03, .022], [.396, y, .851]))
    for x in (.50, .72):
        items.append(part('chặn chuẩn Y', [.03, .02, .022], [x, -.172, .851]))
        items.append(part('tai chặn Y', [.03, .03, .02], [x, -.175, .825]))
    items.append(part('dầm xi lanh X', [.04, .36, .03], [.89, 0, .825]))
    for y in (-.13, .13):
        items.append(part('xi lanh kẹp X', [.06, .03, .025], [.885, y, .85]))
    items.append(part('dầm xi lanh Y', [.5, .04, .03], [.61, .27, .825]))
    for x in (.50, .72):
        items.append(part('xi lanh kẹp Y', [.03, .06, .025], [x, .245, .85]))
    # Open bins; finished-goods walls take three stacked packs.
    for prefix, center, bottom, top in [('thùng lỗi', REJECT_XY, REJECT_FLOOR, .36), ('thùng thành phẩm', BIN_XY, BIN_FLOOR, .72)]:
        x, y = center
        items.append(part('đáy '+prefix, [.60, .50, .035], [x, y, bottom-.0175]))
        for dx in (-.30, .30):
            items.append(part(prefix, [.025, .50, top-bottom], [x+dx, y, (top+bottom)/2]))
        for dy in (-.25, .25):
            items.append(part(prefix, [.60, .025, top-bottom], [x, y+dy, (top+bottom)/2]))
        if bottom > .1:
            for dx in (-.25, .25):
                for dy in (-.20, .20):
                    items.append(part('chân thùng', [.03, .03, bottom], [x+dx, y+dy, bottom/2]))
    # Bolt feeder (vibratory bowl + escapement) beside the R1 gantry column.
    items.append(part('bộ cấp bu lông', [.26, .22, .55], [.18, -1.0, .275]))
    # Perimeter guarding: fence panels, interlocked door and infeed light curtain.
    for x0, x1, y in [(-1.62, 2.27, -1.25), (-1.62, 2.27, 1.64)]:
        items.append(part('hàng rào', [x1-x0, .03, 1.5], [(x0+x1)/2, y, .75]))
    for y0, y1 in [(-1.25, .46), (1.04, 1.64)]:
        items.append(part('hàng rào', [.03, y1-y0, 1.5], [-1.62, (y0+y1)/2, .75]))
    for y0, y1 in [(-1.25, .85), (1.55, 1.64)]:
        items.append(part('hàng rào', [.03, y1-y0, 1.5], [2.27, (y0+y1)/2, .75]))
    for y in (.47, 1.03):
        items.append(part('cột màn sáng', [.04, .04, 1.2], [-1.62, y, .6]))
    return items


def clamp_offset(progress):
    """Clamper pad position: 0 = open (30 mm retracted), 1 = touching the pack."""
    return .03*(1-max(0., min(1., progress)))


def fixture_parts(state):
    """Moving clamp pads. ``state``: progress 0..1, or 'any' for the full stroke."""
    if state == 'any':
        x = [.818, .848];y = [.166, .196]
        return ([part('má kẹp X', [.016+.03, .03, .016], [(x[0]+x[1])/2, s, .85]) for s in (-.13, .13)] +
                [part('má kẹp Y', [.03, .016+.03, .016], [px, (y[0]+y[1])/2, .85]) for px in (.50, .72)])
    d = clamp_offset(state)
    return ([part('má kẹp X', [.016, .03, .016], [.818+d, s, .85]) for s in (-.13, .13)] +
            [part('má kẹp Y', [.03, .016, .016], [px, .166+d, .85]) for px in (.50, .72)])


BELT_ENVELOPE = part('đường pin trên băng tải', [1.73, PACK[1], PACK[2]], [-.665, .75, BELT_Z+PACK_Z])
STOP_PACK = pack_part('pin tại điểm dừng', [STOP_X, .75, BELT_Z], 'pack:stop')
FIXTURE_PACK = pack_part('pin trên đồ gá', FIXTURE_XYZ, 'pack:fixture')


def bin_packs(count):
    return [part('pin trong thùng', PACK, bin_slot_xyz(i), 'cell') for i in range(count)]


IO_MAP = [
    # (robot IN#, signal, label, TN p.21 / p.26 reference)
    (1, 'at_stop', 'Pin tại điểm dừng (cảm biến quang cuối băng)', 'DI_11 · IN#1 TN tr.26'),
    (2, 'inspection_ok', 'Kết quả kiểm tra Đạt (mô phỏng)', 'DI cảm biến kiểm tra'),
    (3, 'fixture_part', 'Có pin trên đồ gá', 'IN#2 vị trí đặt TN tr.26'),
    (4, 'clamp_closed', 'Đồ gá đã kẹp', 'cảm biến xi lanh'),
    (5, 'clamp_open', 'Đồ gá đã mở', 'cảm biến xi lanh'),
    (6, 'gripper_part', 'Đầu kẹp đang giữ pin (robot đang chọn)', 'cảm biến kẹp'),
    (7, 'bolt_ready', 'Bộ cấp bu lông sẵn sàng / siết đạt', 'TQ OK'),
    (8, 'safety_ok', 'Cửa đóng và màn sáng thông', 'mạch an toàn'),
]
