"""Chụp ảnh giao diện tự động cho báo cáo hướng dẫn (docs/images/*.png).

Chạy:  .venv\\Scripts\\python tools\\capture_screenshots.py [tên_ảnh ...]
Cửa sổ mô phỏng sẽ tự mở, chạy kịch bản, chụp ảnh rồi đóng — không thao tác chuột trong lúc chụp.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6 import QtCore, QtWidgets  # noqa: E402

from yaskawa_sim.cells.base import DT  # noqa: E402

OUT = ROOT / "docs" / "images"


def advance(win, seconds):
    for _ in range(int(seconds / DT)):
        win.cell.step(DT)
    win.viewport.refresh()
    for p in win.pendants:
        p.refresh()
    win.station.refresh()
    for _ in range(5):
        QtWidgets.QApplication.processEvents()


def grab(win, name, widget=None):
    QtWidgets.QApplication.processEvents()
    QtCore.QThread.msleep(150)
    QtWidgets.QApplication.processEvents()
    OUT.mkdir(parents=True, exist_ok=True)
    if widget is not None and widget is win.viewport:      # khung 3D: đọc thẳng framebuffer OpenGL
        widget.grabFramebuffer().save(str(OUT / f"{name}.png"))
        print("  ->", OUT / f"{name}.png")
        return
    # chụp trực tiếp widget (không chụp vùng màn hình -> không lẫn cửa sổ khác đang nằm trên)
    pix = (widget or win).grab()
    pix.save(str(OUT / f"{name}.png"))
    print("  ->", OUT / f"{name}.png")


def scenario_lab(win):
    win.running = False
    cell = win.cell
    cell.spawn_block_on_conveyor("VN")
    for c in ("A1", "A2", "A3"):
        cell.spawn_block_on_palette(c)
    advance(win, 0.1)
    grab(win, "lab_tong_quan")
    pend = win.pendants[0]
    grab(win, "pendant_job", pend)
    # chạy demo vòng tuần hoàn Bài 3
    cell.panels["CONTROL PANEL"].click("START")
    cell.start_all_robots()
    advance(win, 9.0)
    grab(win, "lab_dang_chay")
    pend.show_page("posvar")
    pend.pages["posvar"].idx.setValue(2)
    advance(win, 0.05)
    grab(win, "pendant_posvar", pend)
    pend.show_page("gpin")
    advance(win, 0.05)
    grab(win, "pendant_io", pend)
    pend.show_page("job")
    pend.key_inform_list()
    pend.key_select()
    advance(win, 0.05)
    grab(win, "pendant_inform_list", pend)
    pend.key_cancel()
    grab(win, "bang_tram_lab", win.station.parentWidget().parentWidget())


def advance_until(win, cond, max_s):
    for _ in range(int(max_s / DT)):
        win.cell.step(DT)
        if cond():
            break
    advance(win, 0.0)


def scenario_bottle(win):
    import pyqtgraph as pg
    win.running = False
    win.run_demo()
    advance(win, 45.0)
    grab(win, "bottle_tong_quan")
    win.viewport.set_view("Trên xuống")
    advance(win, 0.05)
    grab(win, "bottle_tren_xuong", win.viewport)
    vp = win.viewport
    # cận cảnh trạm rót đang rót nước
    cell = win.cell
    advance_until(win, lambda: cell.fill_state == "FILLING" and cell.filler.bottle_under() is not None
                  and cell.filler.bottle_under().data["fill"] > 0.5, 20)
    x, y = cell.filler.xy
    vp.opts["center"] = pg.Vector(x, y + 60, 170)
    vp.setCameraPosition(distance=620, elevation=16, azimuth=-62)
    advance(win, 0.0)
    grab(win, "bottle_tram_rot", vp)
    # cận cảnh trạm vặn nắp: trục C hạ, mâm cặp quay vặn nắp, kẹp chống xoay ép thân chai
    advance_until(win, lambda: cell.slider._screw is not None, 30)
    advance(win, 0.5)
    vp.opts["center"] = pg.Vector(110, -320, 190)
    vp.setCameraPosition(distance=430, elevation=12, azimuth=-55)
    advance(win, 0.0)
    grab(win, "bottle_vat_nap", vp)
    # cận cảnh mâm xoay + quỹ đạo TCP
    vp.opts["center"] = pg.Vector(-60, -260, 150)
    vp.setCameraPosition(distance=1050, elevation=38, azimuth=-55)
    advance(win, 6.0)
    grab(win, "bottle_mam_xoay", vp)
    grab(win, "bang_tram_bottle", win.station.parentWidget().parentWidget())


def main():
    from yaskawa_sim.ui.main_window import MainWindow, make_app
    app = make_app()
    win = MainWindow("lab")
    win.timer.stop()
    win.resize(1680, 920)
    win.move(0, 0)
    win.show()
    win.raise_()
    win.activateWindow()
    for scene, fn in (("lab", scenario_lab), ("bottle", scenario_bottle)):
        if win.scene_name != scene:
            win.load_scene(scene)
        for _ in range(20):
            app.processEvents()
            QtCore.QThread.msleep(30)
        fn(win)
    win.close()
    print("Xong.")


if __name__ == "__main__":
    main()
