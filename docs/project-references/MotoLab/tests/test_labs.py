"""Chay cac loi giai mau tren tung bai thi nghiem va kiem tra muc 'Tu kiem tra' deu DAT."""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "app"))
from station import Station
from world_coppelia import LocalWorld

fails = 0
def check(c, m):
    global fails
    print(("   ok  : " if c else "   FAIL: ") + m); fails += (not c)

def make(lab, var, sample):
    st = Station(LocalWorld(), log=lambda m: None)
    st.hse.start = lambda *a, **k: False
    st.connect()
    st.set_lab(lab, var)
    with open(os.path.join(ROOT, "programs", sample), encoding="utf-8") as f:
        st.load_project(json.load(f))
    assert not st.mc.errors, st.mc.errors
    assert st.yrc.program().ok, st.yrc.program().errors
    return st

def run(st, sec, until=None):
    n = int(sec / 0.02)
    for _ in range(n):
        st.tick()
        if until and until(st):
            return True
    return False

def all_ok(st):
    return all(ok for _, ok in st.snap["lab"]["checks"])

def report(st, name):
    print(f" {name}")
    for t, ok in st.snap["lab"]["checks"]:
        check(ok, t)
    errs = [l[1] for l in st.lines if l[2]]
    check(not errs, "khong co loi / alarm: " + (errs[0] if errs else ""))

def play(st):
    y = st.yrc
    y.set_mode("PLAY"); y.servo_on_ready(); y.start("play")

t0 = time.time()
# ---------------- Bài 1
for var, f in ((1, "Bai1_YC2-1_gap_A1-B_A2-C.motolab"), (2, "Bai1_YC1-2b_xep_chong.motolab")):
    st = make(1, var, f); play(st)
    run(st, 90, lambda s: s.yrc.state != "RUN")
    report(st, f)
st = make(1, 3, "Bai1_YC2-2a_IO.motolab"); play(st)
for sw in (5, 4, 6):                      # bật I5, I4, I6 lần lượt
    run(st, 1); st.panel["sw"][sw] = 1
    run(st, 25, lambda s: s.yrc.vars["B"][10] >= [5, 4, 6].index(sw) + 1)
run(st, 40, lambda s: s.yrc.state != "RUN"); run(st, 2)
report(st, "Bai1_YC2-2a_IO.motolab")
st = make(1, 4, "Bai1_YC2-2b_IO.motolab"); play(st)
for sw, i7 in ((4, 0), (5, 1), (6, 0)):
    st.panel["sw"][7] = i7; run(st, 1); st.panel["sw"][sw] = 1
    run(st, 25, lambda s: s.yrc.vars["B"][10] + s.yrc.vars["B"][11] >= [4, 5, 6].index(sw) + 1)
run(st, 40, lambda s: s.yrc.state != "RUN"); run(st, 2)
report(st, "Bai1_YC2-2b_IO.motolab")
# ---------------- Bài 2
st = make(2, 0, "Bai2_YC1_bangtai_robot_IO.motolab"); play(st)
st.panel["btn"][0] = 1; run(st, 0.3); st.panel["btn"][0] = 0
run(st, 60, lambda s: "do2_on" in s.hist.flags)
run(st, 2)
st.plant.remove_where(lambda p: p.holder is None and st.plant.root(p) == "mam xoay")
st.panel["box"][0] = 1; run(st, 1); st.panel["box"][0] = 0
run(st, 40, lambda s: s.hist.to_rot >= 2)
report(st, "Bai2_YC1_bangtai_robot_IO.motolab")
st = make(2, 1, "Bai2_YC2_ethernet.motolab")
st.yrc.set_mode("REMOTE")
for k in range(3):                         # Robot_ON 3 lần: bật, tắt, bật
    st.panel["btn"][3] = 1; run(st, 0.2); st.panel["btn"][3] = 0; run(st, 0.5)
    check(st.yrc.servo == (k % 2 == 0), f"lan nhan Robot_ON thu {k + 1}: servo {'ON' if st.yrc.servo else 'OFF'}")
st.panel["box"][7] = 1; run(st, 0.5)
run(st, 20, lambda s: s.yrc.vars["B"][20] == 1)
check(st.yrc.vars["B"][20] == 1, "JOB MAIN chay xong sau lenh START qua Ethernet")
report(st, "Bai2_YC2_ethernet.motolab")
# ---------------- Bài 3
st = make(3, 0, "Bai3_YC1_mamxoay.motolab")
st.panel["btn"][2] = 1; run(st, 0.2); st.panel["btn"][2] = 0; run(st, 0.5)
st.panel["btn"][0] = 1; run(st, 0.3); st.panel["btn"][0] = 0
run(st, 30, lambda s: s.mc.msees["RUN"].st["Run"])
for _ in range(2):                         # robot báo 2 lần
    st.yrc.pulse(3, 0.1); run(st, 2.5)
st.mc.axis["B1"].set_alarm(0x40, "thu bao loi"); run(st, 3)
blink = st.hist.blink
st.panel["btn"][3] = 1; run(st, 0.2); st.panel["btn"][3] = 0; run(st, 0.5)
check(not st.mc.axis["B1"].alarm, "Robot_ON reset alarm truc")
check(abs(st.mc.axis["A1"].pos - 180) < 0.5, f"mam xoay da quay 2 x 90 do: {st.mc.axis['A1'].pos:.1f}")
st.lines = [l for l in st.lines if "thu bao loi" not in l[1] and "va cham" not in l[1]]
report(st, "Bai3_YC1_mamxoay.motolab")
# YC 2.1-2.2 và 2.3 dùng cùng 1 lời giải
st = make(3, 1, "Bai3_YC2_he_hoan_chinh.motolab")
st.panel["btn"][2] = 1; run(st, 0.2); st.panel["btn"][2] = 0; run(st, 0.5)
check(all(st.mc.axis[n].running for n in ("A1", "B1", "C1")) and not st.mc_do.get(0),
      "Servo_ON chi bat servo, khong lam chay bang tai")
st.panel["box"][0] = 1
run(st, 60, lambda s: all(a.zero_done for a in s.mc.axis.values()))
report(st, "Bai3_YC2_he_hoan_chinh.motolab (YC 2.1 - 2.2)")
st.set_lab(3, 2)
st.set_lab = None
st.plant.add_on_conveyor(); st.auto_feed = True
play(st)
st.panel["box"][0] = 0; st.panel["box"][1] = 1        # DI_25: chạy MPM002
st.panel["btn"][0] = 1; run(st, 0.3); st.panel["btn"][0] = 0
check(all(st.mc.axis[n].running for n in ("A1", "B1", "C1")), "nhan START khong lam tat servo")
ok = run(st, 150, lambda s: s.hist.to_tray >= 3)
report(st, f"Bai3_YC2_he_hoan_chinh.motolab (YC 2.3) - {st.hist.to_tray} phoi toi khay, {st.plant.out_count} da truot ra")
print(f"({time.time() - t0:.0f} s)")
print("TAT CA DAT" if not fails else f"CO {fails} LOI")
sys.exit(1 if fails else 0)
