"""Kiem thu INFORM, Ladder, Motion, truc servo, va cham, Ethernet UDP."""
import os, sys, socket, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "app")); sys.path.insert(0, os.path.join(HERE, "..", "client"))
import numpy as np
import inform
from station import Station
from world_coppelia import LocalWorld
from plant import CELLS, PAL_TOP

fails = 0
def check(c, m):
    global fails
    print(("   ok  : " if c else "   FAIL: ") + m); fails += (not c)

def new():
    st = Station(LocalWorld(), log=lambda m: None)
    st.hse.start = lambda *a, **k: False
    st.connect(); st.set_lab(1, 0)
    return st

def run(st, sec, until=None):
    for _ in range(int(sec / 0.02)):
        st.tick()
        if until and until(st):
            return True
    return False

print(" INFORM")
bad = inform.Program({"MAIN": "NOP\nMOVJ P001\nMOVL P002 VJ=5\nJUMP *X\nIF B000=1 THEN\nDOUT OT#(1) MAYBE\nEND"})
check(len(bad.errors) >= 4, f"bat loi bien dich theo dia chi dong: {len(bad.errors)} loi, vd {bad.errors[0]}")
st = new(); y = st.yrc
y.jobs = {"MAIN": "NOP\nSET B000 0\n*L\nINC B000\nJUMP *L IF B000<200\nCALL JOB:SUB\nEND", "SUB": "NOP\nSET I005 -7\nRET\nEND"}
y.set_mode("PLAY"); y.servo_on_ready(); y.start("play")
run(st, 2, lambda s: s.yrc.state != "RUN")
check(y.vars["B"][0] == 200 and y.vars["I"][5] == -7, "vong lap JUMP 200 lan khong treo + CALL / RET")
y.jobs = {"MAIN": "NOP\nSET B000 300\nEND"}; y.start("play"); run(st, 0.2)
check(y.state == "ALARM" and "vuot pham vi" in y.alarm, f"tran bien B -> alarm: {y.alarm}")
y.reset_alarm()

print(" Jog / va cham robot")
st = new(); y = st.yrc
y.servo_on_ready(); y.set_enable(True)
for coord in ("JOINT", "CARTESIAN", "TOOL", "USER"):          # jog liên tục + INCH ở cả 4 hệ
    y.coord = coord
    if coord != "JOINT":
        y.ctrl.q[:] = [0, 20, 20, 0, 50, 0]
    for spd in ("MED", "INCH"):
        y.speed = spd
        q0 = y.ctrl.q.copy()
        y.jog(4 if coord == "JOINT" else 0, 1); run(st, 0.3); y.jog(4 if coord == "JOINT" else 0, 0); run(st, 0.2)
        check(not np.allclose(q0, y.ctrl.q), f"jog he {coord}, toc do {spd}: robot co chay")
y.coord, y.speed = "JOINT", "MED"
y.pvar_set(1, [210, -60, 60, 180, 0, 0]); y.pvar_goto(1)
run(st, 8, lambda s: not s.yrc.ctrl.busy())
y.coord, y.speed = "CARTESIAN", "HIGH"
errs = [l[1] for l in st.lines if l[2]]
check(not errs, f"khong co loi khi jog: {errs[:2]}")
y.jog(2, -1); run(st, 3); y.jog(2, 0)
z = y.cart()[2]
check(abs(z - PAL_TOP) < 1.5 and "palette" in st.contact, f"jog Z- xuong palette: dung tai mat palette (TCP z = {z:.2f}, {st.contact})")
y.jog(2, 1); run(st, 0.5); y.jog(2, 0)
check(y.cart()[2] > PAL_TOP + 5, "jog nguoc len: ra duoc")
y.speed = "INCH"; z0 = y.cart()[2]
y.jog(2, 1); run(st, 0.5)
check(abs(y.cart()[2] - z0 - 0.1) < 0.01, f"INCH: moi lan bam nhich 0.1 mm ({y.cart()[2] - z0:.3f})")
y.set_enable(False)
check(not y.servo, "nha Enable Switch -> servo OFF")
y.set_enable(True)
check(not y.servo, "nha Enable roi giu lai (khong giu READY) -> van OFF, phai READY lai")
y.set_enable(False); y.servo_on_ready(); y.servo_ready_release(); y.set_enable(True)
check(not y.servo, "bam READY roi nha truoc khi giu Enable -> servo khong bat")
y.set_enable(False); y.servo_on_ready(); y.set_enable(True); y.servo_ready_release()
check(y.servo, "giu READY + nhan Enable, nha READY -> servo van ON")
y.set_enable(False)
check(not y.servo and not y.ready, "nha Enable -> servo OFF va mat READY")

print(" Ladder / Motion / truc servo")
st = new(); mc = st.mc
lad = """LD DI_00
TON T0 500
LD T0
OUT DO_16
LDP DI_01
CALC MW00100 = MW00100 + 1
LD SB000004
OUT A1.ServoOn
OUT B1.ServoOn
OUT C1.ServoOn
LD DI_06
OUT B1.ZeroPointReturn.InputSignal
LD DI_09
OUT C1.ZeroPointReturn.InputSignal
LD DI_24
OUT M.Control.Run
LD SB000004
MSEE MPM001 M"""
mp = "VAR;\nEND_VAR;\nZRN [C1]0;\nZRN [B1]0;\nMOV [B1]-3500;\nEND;"
check(mc.load(lad, {"MPM001": mp}), f"nap ladder + motion: {mc.errors}")
st.mc.axis["B1"].soft = (-280.0, 1.0)
st.panel["btn"][0] = 1; run(st, 0.4)
check(not st.mc_do[16], "TON chua du 500 ms")
run(st, 0.2)
check(st.mc_do[16] == 1, "TON du 500 ms -> DO_16 bat")
for _ in range(3):
    st.panel["btn"][1] = 1; run(st, 0.06); st.panel["btn"][1] = 0; run(st, 0.06)
check(mc.get("MW00100") == 3, f"LDP dem 3 canh len: {mc.get('MW00100')}")
st.panel["box"][0] = 1
run(st, 60, lambda s: not s.mc.msees["M"].st["Run"] and s.mc.msees["M"].st["Done"])
B = mc.axis["B1"]
check(B.zero_done and abs(B.pos + 280) < 0.01 and B.warning, f"ve zero roi MOV qua gioi han mem -> dung tai -280: {B.pos:.2f}")
mc.set("MW00010", -2); check(mc.get("MW00010") == -2 and mc.get("ML00010") & 0xFFFF == 0xFFFE, "thanh ghi W / L chong nhau dung kieu little-endian")
mc.set("MF00020", 1.5); check(abs(mc.get("MF00020") - 1.5) < 1e-6, "thanh ghi so thuc F")
mc.set("MB000301", 1); check(mc.get("MW00030") == 2, "bit MB000301 = MW00030 bit 1")
# va chạm thanh trượt: hạ C xuống phôi trên mâm
st.plant.add_puck(-55, -250)
mc.axis["B1"].start_move(-75, 60)
run(st, 8, lambda s: not s.mc.axis["B1"].busy)
mc.axis["C1"].start_move(-70, 20)
run(st, 6)
check(mc.axis["C1"].alarm, f"ha truc C xuong trung khay / phoi -> alarm va cham: {mc.axis['C1'].alarm_msg}")

print(" Ethernet UDP that")
st = new()
port = 10141
st.hse.start = st.hse.__class__.start.__get__(st.hse)
check(st.hse.start("127.0.0.1", port), f"mo cong UDP {port}")
st.start_loop()
from yrc_client import YRCCommunication, RobotError, MOVE_STRAIGHT_INC
rb = YRCCommunication("127.0.0.1", port); rb.connect()
try:
    rb.servo(True); check(False, "servo khi chua REMOTE phai bi tu choi")
except RobotError as e:
    check("REMOTE" in str(e), f"tu choi khi chua REMOTE: {e}")
st.post(st.yrc.set_mode, "REMOTE"); time.sleep(0.1)
rb.servo(True); time.sleep(0.1)
from yrc_client import MOVE_LINK_ABS, SPEED_LINK
check(rb.read_status()["servo"], "bat servo qua UDP")
rb.move_cartesian([200, 0, 120, 180, 0, 0], v=30, mode=MOVE_LINK_ABS, speed_type=SPEED_LINK)
time.sleep(0.1)
while st.yrc.ctrl.busy(): time.sleep(0.05)
rb.move_cartesian([0, 25, 0, 0, 0, 0], v=50, mode=MOVE_STRAIGHT_INC)
time.sleep(0.1)
while st.yrc.ctrl.busy(): time.sleep(0.05)
p1 = rb.read_position_cartesian()
check(np.allclose(p1[:3], [200, 25, 120], atol=0.05), f"MOVJ tuyet doi + MOVL tang tien qua UDP: {np.round(p1[:3], 2)}")
rb.write_var("D", 7, 123456); check(rb.read_var("D", 7) == 123456, "ghi / doc bien D qua UDP")
st.stop()
print("TAT CA DAT" if not fails else f"CO {fails} LOI")
sys.exit(1 if fails else 0)
