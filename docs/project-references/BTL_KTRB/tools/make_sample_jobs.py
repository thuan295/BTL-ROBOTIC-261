"""Sinh job mẫu (.JBI) và biến vị trí (VAR.json) cho các cảnh, dựa trên bố trí trong scenes/*.json.

Chạy:  .venv\\Scripts\\python tools\\make_sample_jobs.py
Tọa độ điểm được tính từ vị trí thiết bị (tương đương "dạy điểm" chính xác bằng pendant).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from yaskawa_sim.cells.bottle_cell import BottleCell  # noqa: E402
from yaskawa_sim.cells.lab_cell import LabCell  # noqa: E402
from yaskawa_sim.core import kinematics as kin  # noqa: E402
from yaskawa_sim.core.transforms import pose_to_tf  # noqa: E402
from yaskawa_sim.devices.workpieces import BLOCK_SIZE, BOTTLE_DIAM, carton_slot_offsets  # noqa: E402
from yaskawa_sim.inform.job import Job  # noqa: E402
from yaskawa_sim.inform.variables import PosVar, Variables  # noqa: E402

JOBS = ROOT / "jobs"
DOWN = (180.0, 0.0, 0.0)  # dụng cụ hướng xuống


def to_robot(ctrl, xyz_world):
    p = np.linalg.inv(ctrl.base_tf) @ np.array([*xyz_world, 1.0])
    return [round(float(v), 2) for v in p[:3]]


def robot_pose(ctrl, xyz_world, rpy=DOWN):
    # cấu hình chuẩn: FRONT / khuỷu UP / NOFLIP
    return PosVar("ROBOT", to_robot(ctrl, xyz_world) + list(rpy), ctrl.tool_no, (False, False, False))


def check_reach(ctrl, name, pv: PosVar):
    if pv.kind == "PULSE":
        assert kin.within_limits(pv.values), name
        return
    q = kin.ik(pose_to_tf(pv.values), ctrl.tool_tf(), [0, 0, 0, 0, 0, 0], config=pv.config, prefer_standard=True)
    if q is not None and pv.config is not None and kin.config_of(q) != pv.config:
        q = None
    if q is None:
        raise SystemExit(f"[LỖI] {ctrl.name} {name} = {pv.values} ngoài vùng làm việc")


def write(folder: Path, jobs: dict[str, list[str]], vars_: Variables, comments=None):
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.JBI"):
        old.unlink()
    for name, lines in jobs.items():
        Job(name, lines, comment=(comments or {}).get(name, "")).save(folder / f"{name}.JBI")
    vars_.save(folder / "VAR.json")
    print(f"  -> {folder.relative_to(ROOT)}: {', '.join(jobs)}")


# ====================================================================== LAB - Bài 1
def lab_bai1():
    cell = LabCell()
    r1 = cell.r1
    v = Variables()
    top = cell.palette_top
    h = BLOCK_SIZE[2]
    c = cell.palette_cells
    v.P[0] = PosVar("PULSE", [0, 0, 0, 0, 0, 0], 1)
    pts = {
        1: (c["A1"], top + h + 50), 2: (c["A1"], top + h),
        3: (c["A2"], top + h + 50), 4: (c["A2"], top + h),
        5: (c["A3"], top + h + 50), 6: (c["A3"], top + h),
        7: (c["B"], top + 3 * h + 50), 8: (c["B"], top + h + 1), 9: (c["B"], top + 2 * h + 1), 10: (c["B"], top + 3 * h + 1),
        11: (c["C"], top + 3 * h + 50), 12: (c["C"], top + h + 1), 13: (c["C"], top + 2 * h + 1), 14: (c["C"], top + 3 * h + 1),
    }
    for i, ((x, y), z) in pts.items():
        v.P[i] = robot_pose(r1, (x, y, z))
    for i, pv in enumerate(v.P):
        if pv is not None:
            check_reach(r1, f"P{i:03d}", pv)

    def pick(name, above, contact):
        return ["NOP", f"'Gap vat tai o {name}", "MOVJ P000 VJ=10.00", f"MOVJ P{above:03d} VJ=10.00",
                f"MOVJ P{contact:03d} VJ=5.00 PL=0", "DOUT OT#(1) ON", "TIMER T=0.20",
                f"MOVJ P{above:03d} VJ=10.00", "END"]

    def place(name, above, layers, counter):
        l1, l2, l3 = layers
        return ["NOP", f"'Tha vat vao o {name}, xep chong theo bien {counter} (0, 1, 2)",
                "MOVJ P000 VJ=10.00", f"MOVJ P{above:03d} VJ=10.00",
                f"JUMP *L2 IF {counter}=1", f"JUMP *L3 IF {counter}=2",
                f"MOVJ P{l1:03d} VJ=5.00 PL=0", "JUMP *REL",
                "*L2", f"MOVJ P{l2:03d} VJ=5.00 PL=0", "JUMP *REL",
                "*L3", f"MOVJ P{l3:03d} VJ=5.00 PL=0",
                "*REL", "DOUT OT#(1) OFF", "TIMER T=0.20", f"MOVJ P{above:03d} VJ=5.00",
                f"INC {counter}", "END"]

    jobs = {
        "PICK-A1": pick("A1", 1, 2), "PICK-A2": pick("A2", 3, 4), "PICK-A3": pick("A3", 5, 6),
        "PLACE-B": place("B", 7, (8, 9, 10), "I000"), "PLACE-C": place("C", 11, (12, 13, 14), "I001"),
        # Yêu cầu 2.1 (giống tài liệu): gắp A1 thả B
        "MAIN": ["NOP", "'YC 2.1: gap vat o A1 tha vao B", "SET I000 0", "CALL JOB:PICK-A1", "CALL JOB:PLACE-B", "END"],
        # Yêu cầu 1.2a: A1 -> B, A2 -> C
        "MAIN-12A": ["NOP", "'YC 1.2a: A1 -> B, A2 -> C", "SET I000 0", "SET I001 0",
                     "CALL JOB:PICK-A1", "CALL JOB:PLACE-B", "CALL JOB:PICK-A2", "CALL JOB:PLACE-C",
                     "MOVJ P000 VJ=10.00", "END"],
        # Yêu cầu 1.2b: A1, A2, A3 xếp chồng ở B
        "MAIN-12B": ["NOP", "'YC 1.2b: A1, A2, A3 xep chong o B", "SET I000 0",
                     "CALL JOB:PICK-A1", "CALL JOB:PLACE-B", "CALL JOB:PICK-A2", "CALL JOB:PLACE-B",
                     "CALL JOB:PICK-A3", "CALL JOB:PLACE-B", "MOVJ P000 VJ=10.00", "END"],
    }

    def branch(sw, pick_job, flag, with_i7):
        out = [f"IF IN#({sw})=ON THEN", f"IF {flag}=0 THEN", f"CALL JOB:{pick_job}"]
        if with_i7:
            out += ["IF IN#(8)=OFF THEN", "CALL JOB:PLACE-B", "PULSE OT#(5) T=1.00",
                    "ELSE", "CALL JOB:PLACE-C", "PULSE OT#(6) T=1.00", "ENDIF"]
        else:
            out += ["CALL JOB:PLACE-B", "PULSE OT#(5) T=1.00"]
        out += [f"SET {flag} 1", "ENDIF", "ENDIF"]
        return out

    for name, with_i7, cmt in (("MAIN-22A", False, "YC 2.2a: bat I4/I5/I6 -> gap A1/A2/A3 tha chong o B, xung 1s ra Q4"),
                               ("MAIN-22B", True, "YC 2.2b: nhu 2.2a, I7 OFF -> B (xung Q4), I7 ON -> C (xung Q5)")):
        body = ["NOP", f"'{cmt}", "SET I000 0", "SET I001 0", "SET B001 0", "SET B002 0", "SET B003 0",
                "MOVJ P000 VJ=10.00", "*LOOP"]
        body += branch(5, "PICK-A1", "B001", with_i7)
        body += branch(6, "PICK-A2", "B002", with_i7)
        body += branch(7, "PICK-A3", "B003", with_i7)
        body += ["TIMER T=0.10", "JUMP *LOOP", "END"]
        jobs[name] = body
    write(JOBS / "lab_bai1", jobs, v)


# ====================================================================== LAB - Bài 2/3
def lab_bai2():
    cell = LabCell()
    r1 = cell.r1
    # chạy thử băng tải để biết vị trí vật dừng tại cảm biến
    b = cell.spawn_block_on_conveyor("VN")
    cell.panels["CONTROL PANEL"].click("START")
    for _ in range(20000):
        cell.step()
        if cell.s_conv.state and not cell.conv.running:
            break
    stop = b.pose()[:3, 3]
    top_conv = cell.conv.top + BLOCK_SIZE[2]
    load_xy = cell.table.station_xy(cell.load_angle)
    pocket_floor = cell.table.top - cell.table.pocket_depth
    v = Variables()
    v.P[0] = PosVar("PULSE", [0, 0, 0, 0, 0, 0], 1)
    v.P[2] = robot_pose(r1, (stop[0], stop[1], top_conv))
    v.P[1] = robot_pose(r1, (stop[0], stop[1], top_conv + 50))
    v.P[3] = robot_pose(r1, (150, -130, 190))
    v.P[5] = robot_pose(r1, (load_xy[0], load_xy[1], pocket_floor + BLOCK_SIZE[2] + 1))
    v.P[4] = robot_pose(r1, (load_xy[0], load_xy[1], pocket_floor + BLOCK_SIZE[2] + 50))
    for i, pv in enumerate(v.P):
        if pv is not None:
            check_reach(r1, f"P{i:03d}", pv)
    jobs = {"MAIN": [
        "NOP", "'Bai 2 - YC 1.2 / Bai 3 - YC 3.2: gap vat tu bang tai -> tha len mam xoay",
        "*LOOP", "MOVJ P000 VJ=30.00", "WAIT IN#(1)=ON", "WAIT IN#(2)=OFF",
        "MOVJ P001 VJ=30.00", "MOVL P002 V=100.0", "DOUT OT#(1) ON", "TIMER T=0.30", "MOVL P001 V=100.0",
        "MOVJ P003 VJ=30.00", "MOVJ P004 VJ=30.00", "MOVL P005 V=100.0", "DOUT OT#(1) OFF", "TIMER T=0.30",
        "MOVL P004 V=100.0", "MOVJ P003 VJ=30.00", "PULSE OT#(3) T=0.10", "JUMP *LOOP", "END"]}
    write(JOBS / "lab_bai2", jobs, v)


# ====================================================================== Dây chuyền chai
GRIP_H = 95.0     # độ cao điểm kẹp tính từ đáy chai
APPROACH_Z = 200.0         # tiếp cận phía băng tải C1 / thùng
TABLE_Z = 230.0            # điểm chờ phía mâm xoay: phải cao hơn vùng khóa liên động của mâm (220 mm)


def bottle_line():
    cell = BottleCell()
    r1, r2 = cell.r1, cell.r2
    c1 = cell.c1
    # --- R1
    pick = c1.point(c1.length - BOTTLE_DIAM / 2)
    load = cell.table.station_xy(cell.st_angle["LOAD"])
    floor = cell.table.top - cell.table.pocket_depth
    v1 = Variables()
    home1 = (r1.base_tf @ np.array([200.0, 0.0, 0.0, 1.0]))[:2]     # 200 mm phía trước R1
    v1.P[0] = robot_pose(r1, (home1[0], home1[1], 235))
    v1.P[1] = robot_pose(r1, (pick[0], pick[1], APPROACH_Z))
    v1.P[2] = robot_pose(r1, (pick[0], pick[1], c1.top + GRIP_H))
    v1.P[3] = robot_pose(r1, (load[0], load[1], TABLE_Z))
    v1.P[4] = robot_pose(r1, (load[0], load[1], floor + 1 + GRIP_H))
    # điểm nhấc an toàn: đáy chai đang kẹp cao hơn đỉnh các chai đang chờ trên C1 (165 mm) + 25 mm
    v1.P[5] = robot_pose(r1, (pick[0], pick[1], c1.top + 115 + 25 + GRIP_H))
    for i, pv in enumerate(v1.P):
        if pv is not None:
            check_reach(r1, f"P{i:03d}", pv)
    r1_main = [
        "NOP", "'R1: gap chai da rot o cuoi C1 -> dat vao o LOAD cua mam xoay",
        "'Toi uu nhip: ve home 1 lan, moi vong cho san tren diem gap (khong ve home), PL va toc do cao",
        "MOVJ P000 VJ=100.00",
        "*LOOP", "MOVJ P001 VJ=100.00 PL=1", "WAIT IN#(1)=ON",
        "MOVL P002 V=400.0", "DOUT OT#(1) ON",
        "WAIT IN#(3)=ON T=1.00", "JUMP *MISS IF IN#(3)=OFF",
        "MOVL P005 V=500.0", "'nhac chai len cao hon cac chai dang cho tren C1",
        "WAIT IN#(2)=ON",
        "MOVJ P003 VJ=100.00 PL=1", "MOVL P004 V=300.0", "DOUT OT#(1) OFF", "TIMER T=0.10",
        "MOVL P003 V=500.0", "PULSE OT#(3) T=0.20", "JUMP *LOOP",
        "*MISS", "'khong kep duoc chai: mo gripper, lui len, thu lai",
        "DOUT OT#(1) OFF", "MOVL P001 V=300.0", "JUMP *LOOP", "END"]
    write(JOBS / "bottle" / "R1", {"MAIN": r1_main}, v1)

    # --- R2
    unload = cell.table.station_xy(cell.st_angle["UNLOAD"])
    c2 = cell.c2
    center = c2.point(cell.cfg["c2"]["pack_center_s"])
    yaw = np.radians(c2.yaw)
    rot = np.array([[np.cos(yaw), -np.sin(yaw)], [np.sin(yaw), np.cos(yaw)]])
    slots = [center[:2] + rot @ np.array(o) for o in carton_slot_offsets()]
    carton_floor = c2.top + 3.0
    v2 = Variables()
    home2 = (r2.base_tf @ np.array([180.0, 0.0, 0.0, 1.0]))[:2]     # 180 mm phía trước R2
    v2.P[0] = robot_pose(r2, (home2[0], home2[1], 235))
    v2.P[1] = robot_pose(r2, (unload[0], unload[1], TABLE_Z))
    v2.P[2] = robot_pose(r2, (unload[0], unload[1], floor + GRIP_H))
    s0 = robot_pose(r2, (slots[0][0], slots[0][1], carton_floor + 1 + GRIP_H))
    s1 = robot_pose(r2, (slots[1][0], slots[1][1], carton_floor + 1 + GRIP_H))
    s3 = robot_pose(r2, (slots[3][0], slots[3][1], carton_floor + 1 + GRIP_H))
    v2.P[10] = s0
    v2.P[11] = PosVar("ROBOT", [round(a - b, 2) for a, b in zip(s1.values[:3], s0.values[:3])] + [0, 0, 0], 1)
    v2.P[12] = PosVar("ROBOT", [round(a - b, 2) for a, b in zip(s3.values[:3], s0.values[:3])] + [0, 0, 0], 1)
    # độ cao tiếp cận: đáy chai đang kẹp cao hơn nắp các chai đã xếp trong thùng (~180 mm) + 10 mm
    v2.P[13] = PosVar("ROBOT", [0, 0, 140, 0, 0, 0], 1)
    rb = cell.reject_xy
    v2.P[30] = robot_pose(r2, (rb[0], rb[1], APPROACH_Z))        # trên thùng loại
    v2.P[31] = robot_pose(r2, (rb[0], rb[1], 3 + 2 + GRIP_H))    # thả chai NG
    for i in (0, 1, 2, 10, 30, 31):
        check_reach(r2, f"P{i:03d}", v2.P[i])
    for k in range(6):
        p = robot_pose(r2, (slots[k][0], slots[k][1], carton_floor + 1 + GRIP_H))
        check_reach(r2, f"slot{k}", p)
        p.values[2] += 140
        check_reach(r2, f"slot{k}+approach", p)
    r2_main = [
        "NOP", "'R2: lay chai da dong nap o UNLOAD -> xep vao thung 2x3 tren C2 (chai NG -> thung loai)",
        "'P010: o dat dau tien, P011: buoc cot, P012: buoc hang, P013: do cao tiep can, P030/P031: thung loai",
        "'Toi uu nhip: ve home 1 lan, moi vong cho san tren o UNLOAD (khong ve home), PL va toc do cao",
        "SET I000 0", "MOVJ P000 VJ=100.00",
        "*LOOP", "MOVJ P001 VJ=100.00 PL=1", "WAIT IN#(1)=ON",
        "DIN B010 IN#(4)", "'B010 = 1: chai loi nap (NG)",
        "MOVL P002 V=400.0", "DOUT OT#(1) ON",
        "WAIT IN#(3)=ON T=1.00", "JUMP *MISS IF IN#(3)=OFF",
        "MOVL P001 V=500.0", "PULSE OT#(3) T=0.20",
        "JUMP *REJECT IF B010=1",
        "'tinh diem dat: P020 = P010 + hang * P012 + cot * P011 (I000 = so chai da xep)",
        "SET P020 P010", "SET I001 I000",
        "*ROW", "JUMP *COL IF I001<3", "ADD P020 P012", "SUB I001 3", "JUMP *ROW",
        "*COL", "JUMP *PLACE IF I001=0", "ADD P020 P011", "SUB I001 1", "JUMP *COL",
        "*PLACE", "SET P021 P020", "ADD P021 P013",
        "WAIT IN#(2)=ON",
        "MOVJ P021 VJ=100.00 PL=1", "MOVL P020 V=300.0", "DOUT OT#(1) OFF", "TIMER T=0.10",
        "MOVL P021 V=500.0", "INC I000",
        "JUMP *LOOP IF I000<6",
        "'thung da du 6 chai: bao xuat thung, cho thung moi",
        "PULSE OT#(4) T=0.30", "SET I000 0", "WAIT IN#(2)=OFF", "JUMP *LOOP",
        "*REJECT", "'chai NG: bo vao thung loai",
        "MOVJ P030 VJ=100.00 PL=1", "MOVL P031 V=300.0", "DOUT OT#(1) OFF", "TIMER T=0.10",
        "MOVL P030 V=500.0", "JUMP *LOOP",
        "*MISS", "DOUT OT#(1) OFF", "MOVL P001 V=300.0", "JUMP *LOOP", "END"]
    write(JOBS / "bottle" / "R2", {"MAIN": r2_main}, v2)


if __name__ == "__main__":
    print("Sinh job mẫu:")
    lab_bai1()
    lab_bai2()
    bottle_line()
    print("Xong.")
