"""Bộ biên dịch JOB kiểu INFORM giới hạn; không thực thi Python hoặc mã máy tùy ý."""
import math
import re
from ..core.simulation import Simulation
from ..core.kinematics import forward, inverse, linear_path, to_pose
from ..pendant.pendant import tool_linear_path
from ..core import coordinates, timing


def compile_job(model, source, q, points, tool=None):
    """Kiểm tra toàn bộ lệnh/IK vào mô phỏng tạm trước khi thay đổi robot đang chạy."""
    if not isinstance(source, str) or len(source) > 12000:
        raise ValueError('JOB phải là văn bản tối đa 12000 ký tự.')
    lines = source.splitlines()
    if len(lines) > 250:
        raise ValueError('JOB tối đa 250 dòng.')
    probe = Simulation(model)
    probe.q = q.copy()
    seed, ended = q.copy(), False
    mapping = []
    for index, raw in enumerate(lines):
        raw = re.sub(r"^\s*\d{4}\s+", "", raw)
        text = raw.split("'", 1)[0].strip().upper()
        if not text:
            continue
        try:
            if ended:
                raise ValueError('Có lệnh sau END.')
            if text == 'END':
                ended = True
                continue
            if text == 'NOP':
                probe.queue_motion(seed, 'NOP', duration=.05, kind='NOP')
            elif match := re.fullmatch(r'DOUT OT#\(([1-8])\) (ON|OFF)', text):
                probe.queue_motion(seed, text, duration=.05, kind='DOUT')
                probe.steps[-1]['io'] = {'kind':'output', 'index':int(match[1])-1, 'value':match[2]=='ON'}
            elif match := re.fullmatch(r'WAIT IN#\(([1-8])\)=(ON|OFF)(?: T=([0-9]+(?:\.[0-9]+)?))?', text):
                timeout = float(match[3]) if match[3] else None
                if timeout is not None and not .05 <= timeout <= 60:
                    raise ValueError('Timeout WAIT trong khoảng 0.05–60 giây.')
                probe.queue_motion(seed, text, duration=.05, kind='WAIT')
                probe.steps[-1]['io'] = {'kind':'wait','index':int(match[1])-1,'value':match[2]=='ON','timeout':timeout}
            elif match := re.fullmatch(r'(SET|ADD) I00([0-7]) ([+-]?\d{1,9})', text):
                probe.queue_motion(seed, text, duration=.05, kind=match[1])
                probe.steps[-1]['io'] = {'kind':match[1].lower(),'index':int(match[2]),'value':int(match[3])}
            elif match := re.fullmatch(r'(?:WAIT|TIMER) T=([0-9]+(?:\.[0-9]+)?)', text):
                duration = float(match[1])
                if not .05 <= duration <= 60:
                    raise ValueError('WAIT T trong khoảng 0.05–60 giây.')
                probe.queue_motion(seed, 'WAIT', duration=duration, kind='TIMER')
            elif match := re.fullmatch(r'(MOVJ|MOVL) (HOME|P\d{3}|J=[+0-9.,-]+) (VJ|V)=([0-9]+(?:\.[0-9]+)?)', text):
                kind, point, speed_kind, speed = match.groups()
                speed = float(speed)
                if (kind == 'MOVJ' and speed_kind != 'VJ') or (kind == 'MOVL' and speed_kind != 'V'):
                    raise ValueError('MOVJ dùng VJ (%), MOVL dùng V (mm/s).')
                vmax = model.motion_limits.movl
                if kind == 'MOVJ' and not 1 <= speed <= 100:
                    raise ValueError('VJ: 1–100%.')
                if kind == 'MOVL' and not 1 <= speed <= vmax*1000:
                    raise ValueError(f'V: 1–{vmax*1000:g} mm/s (giới hạn MOVL trong config/robot.json).')
                if point.startswith('J='):
                    if kind != 'MOVJ': raise ValueError('J= chỉ dùng với MOVJ.')
                    target = list(map(math.radians, map(float, point[2:].split(','))))
                elif point == 'HOME':
                    target = model.home.copy()
                else:
                    item = next((p for p in points if p['id'] == int(point[1:])), None)
                    if item is None:
                        raise ValueError(f'{point} chưa được TEACH cho robot này.')
                    if tool is not None and item.get('tool',1)!=tool:
                        raise ValueError(f'{point}: chọn đúng TOOL {item.get("tool",1):02d} của điểm đã dạy.')
                    target = list(map(math.radians, item['joints']))
                if not model.valid(target):
                    raise ValueError('Điểm vượt giới hạn khớp.')
                samples = None
                if kind == 'MOVL':
                    samples = tool_linear_path(model,seed,target,1 if tool is None else tool)
                    if any(max(abs(a-b) for a,b in zip(x,y))>math.radians(20) for x,y in zip(samples,samples[1:])):
                        raise ValueError('MOVL qua điểm kỳ dị / đổi nhánh IK; thêm điểm trung gian hoặc dùng MOVJ.')
                    if max(abs(a-b) for a,b in zip(target,samples[-1]))>math.radians(.1):
                        raise ValueError('MOVL không tới đúng FORM / góc khớp đã dạy; thêm điểm trung gian hoặc dùng MOVJ.')
                    target = samples[-1]
                probe.queue_motion(target, text, duration=1., kind=kind, samples=samples)
                item=probe.steps[-1]
                item['requested_vj' if kind=='MOVJ' else 'requested_linear']=speed if kind=='MOVJ' else speed/1000
                timing.prepare(item,seed,model,1 if tool is None else tool)
                seed = target.copy()
            else:
                raise ValueError('Lệnh chưa hỗ trợ. Dùng NOP, MOVJ/MOVL, WAIT, DOUT, SET/ADD I000–I007 hoặc END.')
            mapping.append(index+1)
        except ValueError as exc:
            raise ValueError(f'Dòng {index+1}: {exc}') from exc
    if not ended or not mapping:
        raise ValueError('JOB cần ít nhất một lệnh và kết thúc bằng END.')
    return list(probe.steps), probe.program, mapping
