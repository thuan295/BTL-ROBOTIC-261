"""Xuất các chi tiết 3D dựng theo kích thước thật thành file STL (đơn vị mm) vào assets/parts/.

Chạy:  .venv\\Scripts\\python tools\\export_part_stls.py
(Lưới robot MotoMINI nằm sẵn ở assets/motomini/ — STL chính thức của gói ROS-Industrial, đơn vị mét.)
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from yaskawa_sim.ui.models import export_all  # noqa: E402

if __name__ == "__main__":
    for p in export_all(ROOT / "assets" / "parts"):
        print(" ->", p.relative_to(ROOT), f"{p.stat().st_size // 1024} KB")
