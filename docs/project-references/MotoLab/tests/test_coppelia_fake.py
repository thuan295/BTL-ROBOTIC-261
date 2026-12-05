"""Kiem thu world_coppelia.py voi CoppeliaSim GIA (can thu vien lupa)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "app")); sys.path.insert(0, HERE)
import numpy as np
from fake_sim import FakeSim
import world_coppelia as W
from station import Station
from plant import TOOL_T, CELLS, PAL_TOP, PUCK_H

fails = 0
def check(c, m):
    global fails
    print(("   ok  : " if c else "   FAIL: ") + m); fails += (not c)

logs = []
w = W.CoppeliaWorld(log=lambda m: logs.append(m))
fake = FakeSim()
w.sim = fake; w.version = "4.10.0"; w.connect = lambda: True
st = Station(w, log=lambda m: logs.append(m))
st.hse.start = lambda *a, **k: False
st.connect()
st.set_lab(1, 1)
st.tick()
print("\n".join("   " + l for l in logs if "coppelia" in l))
check(any("tu kiem tra dong hoc" in l and "(DAT)" in l for l in logs), "tu kiem tra dong hoc trong CoppeliaSim DAT")
check(len(w.joints) == 9, f"9 khop (6 robot + A + B + C): {len(w.joints)}")
check(len(w.puck_h) == 2, f"phoi tao trong canh: {len(w.puck_h)}")
# chạy JOB gắp A1 -> B, so vị trí trong cảnh
y = st.yrc
top = PAL_TOP + PUCK_H
def P(n, c, dz):
    x, yy = CELLS[c]; y.pvar_set(n, [x, yy, top + dz, 180, 0, 0])
P(1, "A1", 50); P(2, "A1", 0); P(3, "B", 50); P(4, "B", 0)
y.jobs = {"MAIN": "NOP\nMOVJ P001 VJ=30.00\nMOVL P002 V=60.0\nDOUT OT#(1) ON\nMOVL P001 V=80.0\nMOVJ P003 VJ=30.00\nMOVL P004 V=60.0\nDOUT OT#(1) OFF\nMOVL P003 V=80.0\nEND"}
y.set_mode("PLAY"); y.servo_on_ready(); y.start("play")
n0 = fake.calls["step"]; r0 = fake.calls.get("rc_step", 0)
for i in range(1500):
    st.tick()
    if y.state != "RUN": break
check(y.state == "STOP", f"JOB chay xong: {y.state} {y.alarm}")
check(fake.calls["step"] - n0 == fake.calls["rc_step"] - r0, "moi chu ky dung 1 rc_step + 1 sim.step")
pB = np.array(fake.getObjectPosition(w.puck_h[1]))
want = w.T_rw @ np.array([CELLS["B"][0] / 1000, CELLS["B"][1] / 1000, (PAL_TOP + PUCK_H / 2) / 1000, 1])
check(np.linalg.norm(pB - want[:3]) < 0.002, f"phoi #1 trong canh nam o o B (lech {np.linalg.norm(pB - want[:3]) * 1000:.2f} mm)")
tcp = np.array(fake.getObjectPosition(w.tcp_h))
T = w.T_rw @ np.diag([.001, .001, .001, 1]) @ y.ctrl.tcp(TOOL_T)
check(np.linalg.norm(tcp - T[:3, 3]) < 1e-4, "TCP trong canh trung TCP bo dieu khien")
# thêm / xoá phôi
st.plant.add_on_conveyor(); st.tick()
check(len(w.puck_h) == 3, "them phoi len bang tai -> tao trong canh")
st.set_lab(1, 0); st.tick()
check(len(w.puck_h) == 0, "dat lai bai -> xoa phoi trong canh")
# trục thanh trượt
st.mc.axis["B1"].phys = -100.0; st.tick()
jb = w.joints[7]
check(abs(fake.getJointPosition(jb) + 0.1) < 1e-9, "khop B trong canh = vi tri co khi truc B1")
print("TAT CA DAT" if not fails else f"CO {fails} LOI")
sys.exit(1 if fails else 0)
