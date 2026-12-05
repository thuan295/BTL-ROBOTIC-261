"""Motion limits loaded from config/robot.json, in SI units (rad, m, s).

Joint speeds follow All_TN-Robot.pdf p.4, Table 1 (MotoMINI datasheet). The
table has no accelerations, so the configured accelerations are assumptions
and are labelled as such in the config. EDU-6R links are longer than
MotoMINI, so a separate TCP speed cap keeps the tool speed realistic.
"""
import json
import math
from dataclasses import dataclass
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[2]/'config'/'robot.json'

DEFAULT = {
    'joint_velocity_deg_s': [315, 315, 420, 600, 600, 600],
    'joint_accel_deg_s2': [945, 945, 1260, 1800, 1800, 1800],
    'movl_max_mm_s': 1000, 'movj_tcp_max_mm_s': 2000, 'angular_max_deg_s': 360,
    'teach_tcp_max_mm_s': 250, 'override_filter_k': 2.5,
    'manual': {'levels': ['INCH', 'LOW', 'MED', 'HIGH'], 'joint_deg_s': [0, 3, 10, 25],
               'cartesian_mm_s': [0, 10, 40, 120], 'rotation_deg_s': [0, 5, 15, 40],
               'high_speed_joint_deg_s': 50, 'high_speed_cartesian_mm_s': 250,
               'high_speed_rotation_deg_s': 80, 'inch_deg': .1, 'inch_mm': .2},
}


def _positive(values, count, label):
    if not isinstance(values, list) or len(values) != count or not all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v > 0 for v in values):
        raise ValueError(f'limits.{label}: cần {count} số dương.')
    return values


@dataclass(frozen=True)
class MotionLimits:
    joint_v: tuple          # rad/s, datasheet maxima
    joint_a: tuple          # rad/s^2, assumption (see config)
    movl: float             # m/s, maximum programmable MOVL V
    movj_tcp: float         # m/s, TCP cap for MOVJ in PLAY/AUTO
    angular: float          # rad/s, tool orientation rate for MOVL
    teach_tcp: float        # m/s, reduced speed for TEACH (TEST/FWD/jog/move)
    k: float                # speed-override filter constant
    levers: tuple           # m, upper bound of axis-to-TCP distance per joint
    manual: dict

    @property
    def rdot_max(self):
        # Peak |d(rate)/dt| of the critically damped override cascade for a
        # full-range step is k/e. A 25% margin also covers a setpoint changed
        # again during a transition, so acceleration stays within joint_a.
        return 1.25*self.k/math.e

    def tcp_bound(self, velocities):
        """Upper bound of TCP speed from joint speeds: sum(lever_i * |qdot_i|)."""
        return sum(r*abs(v) for r, v in zip(self.levers, velocities))


def reach_levers(rows):
    """Distance bound from each joint axis to the TCP, from the DH table.

    For joint i the moving chain after axis i is a_i plus every later a/d.
    The joint's own d lies along its axis and gives no lever arm.
    """
    levers = []
    for i in range(6):
        total = abs(rows[i]['a_mm'])+sum(abs(r['a_mm'])+abs(r['d_mm']) for r in rows[i+1:])
        levers.append(total/1000)
    return tuple(levers)


def load(config=None):
    if config is None:
        config = json.loads(CONFIG.read_text(encoding='utf-8'))
    raw = {**DEFAULT, **config.get('limits', {})}
    manual = {**DEFAULT['manual'], **raw.get('manual', {})}
    joint_v = _positive(raw['joint_velocity_deg_s'], 6, 'joint_velocity_deg_s')
    joint_a = _positive(raw['joint_accel_deg_s2'], 6, 'joint_accel_deg_s2')
    scalars = [raw[k] for k in ('movl_max_mm_s', 'movj_tcp_max_mm_s', 'angular_max_deg_s',
                                'teach_tcp_max_mm_s', 'override_filter_k')]
    _positive(scalars, 5, 'tốc độ TCP / k')
    for key in ('joint_deg_s', 'cartesian_mm_s', 'rotation_deg_s'):
        values = manual[key]
        if not isinstance(values, list) or len(values) != 4 or not all(isinstance(v, (int, float)) and v >= 0 for v in values):
            raise ValueError(f'limits.manual.{key}: cần 4 số không âm (INCH/LOW/MED/HIGH).')
    if manual['high_speed_cartesian_mm_s'] > raw['teach_tcp_max_mm_s']:
        raise ValueError('HIGH SPEED trong TEACH không được vượt giới hạn TCP an toàn.')
    return MotionLimits(
        joint_v=tuple(math.radians(v) for v in joint_v),
        joint_a=tuple(math.radians(v) for v in joint_a),
        movl=raw['movl_max_mm_s']/1000, movj_tcp=raw['movj_tcp_max_mm_s']/1000,
        angular=math.radians(raw['angular_max_deg_s']), teach_tcp=raw['teach_tcp_max_mm_s']/1000,
        k=float(raw['override_filter_k']), levers=reach_levers(config['dh']), manual=manual)


LIMITS = load()
