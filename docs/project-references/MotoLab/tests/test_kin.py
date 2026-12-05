"""Kiem thu dong hoc canh tay kieu MotoMINI."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "app")); sys.path.insert(0, os.path.join(HERE, "..", "client"))
import numpy as np
from kin import default_chain, to_pulse, from_pulse, wrist_singular
from plant import TOOL_T, CELLS, PAL_TOP, CONV_END_X, CONV_Y, CONV_TOP, ROT_C, NEST_R, ROT_TOP
from yrc import pose_from_cart, cart_from_pose
from yrc_client import fk_motomini

fails = 0
def check(c, m):
    global fails
    print(("   ok  : " if c else "   FAIL: ") + m); fails += (not c)

c = default_chain()
T0 = c.fk([0] * 6)
check(np.allclose(T0[:3, 3], [225, 0, 268]), f"mat bich o Work Home = (225, 0, 268): {np.round(T0[:3, 3], 2)}")
Tw = c.fk([0, 0, 0, 0, 0, 0], None)
check(math.isclose(np.linalg.norm(c.F[4][:3, 3] - [0, 0, c.F[4][2, 3]]), 185.0), "tam co tay cach truc S 185 mm (tam voi 350 tu truc L + 20 + 165)")
rng = np.random.default_rng(2)
ok = bad = 0
for _ in range(300):
    q = np.array([rng.uniform(lo * 0.9, hi * 0.9) for lo, hi in c.lim])
    if wrist_singular(q, 8):
        continue
    T = c.fk(q, TOOL_T)
    qs, why = c.ik(T, q + rng.normal(0, 10, 6), TOOL_T)
    if qs is None or np.linalg.norm(c.fk(qs, TOOL_T)[:3, 3] - T[:3, 3]) > 0.02:
        bad += 1
    else:
        ok += 1
check(bad <= 3, f"IK ngau nhien: {ok} dat, {bad} khong hoi tu")
pts = [(*CELLS[k], PAL_TOP + 15 + dz) for k in CELLS for dz in (0, 30, 50, 85)]
pts += [(CONV_END_X, CONV_Y, CONV_TOP + 15), (CONV_END_X, CONV_Y, CONV_TOP + 65),
        (ROT_C[0], ROT_C[1] + NEST_R, ROT_TOP + 15), (ROT_C[0], ROT_C[1] + NEST_R, ROT_TOP + 65), (150, 0, 170)]
miss = [p for p in pts if c.ik(pose_from_cart([*p, 180, 0, 0]), [0, 20, 20, 0, 50, 0], TOOL_T)[0] is None]
check(not miss, f"moi diem lam viec (palette, bang tai, mam xoay) voi toi duoc, dung cu chuc xuong: {miss}")
q = np.array([12.3, -40.5, 60.2, 100.0, 150.0, -300.0])
check(np.allclose(from_pulse(to_pulse(q)), q, atol=0.01), "doi do <-> xung (ty le Bai 4)")
d = 0.0
for _ in range(200):
    q = [rng.uniform(lo, hi) for lo, hi in c.lim]
    a = np.array(cart_from_pose(c.fk(q, TOOL_T)))
    b = np.array(fk_motomini(q))
    d = max(d, float(np.max(np.abs(a[:3] - b[:3]))))
check(d < 1e-6, f"dong hoc thuan cua client mau (Bai 4) trung bo dieu khien: lech {d:.2e} mm")
print("TAT CA DAT" if not fails else f"CO {fails} LOI")
sys.exit(1 if fails else 0)
