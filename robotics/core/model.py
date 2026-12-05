"""Đọc cấu hình DH; mọi chiều dài nội bộ dùng mét, góc dùng radian."""

import json
import math
from pathlib import Path


class RobotModel:
    """Mô hình 6R minh họa; không đại diện kích thước hay tải trọng MotoMINI."""

    def __init__(self, path=None):
        # Đọc cùng một nguồn cấu hình cho FK, IK và mô hình 3D.
        path = path or Path(__file__).resolve().parents[2] / "config" / "robot.json"
        self.config = json.loads(Path(path).read_text(encoding="utf-8"))
        self.rows = self.config["dh"]
        if len(self.rows) != 6:
            raise ValueError("Cấu hình phải có đúng 6 hàng DH.")
        for row in self.rows:
            values = [row[key] for key in ("a_mm", "d_mm", "alpha_deg", "offset_deg", "min_deg", "max_deg")]
            if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
                raise ValueError("Thông số DH phải là số hữu hạn.")
            if row["min_deg"] >= row["max_deg"] or row["a_mm"] < 0 or row["d_mm"] < 0:
                raise ValueError("Kiểm tra chiều dài và giới hạn khớp trong robot.json.")
        self.limits = [(math.radians(r["min_deg"]), math.radians(r["max_deg"])) for r in self.rows]
        self.home = [0.0] * 6
        from .limits import load
        self.motion_limits = load(self.config)
        if not self.valid(self.home):
            raise ValueError("Home q=0 phải nằm trong giới hạn của mọi khớp.")

    def valid(self, q):
        """Chặn NaN, sai số lượng khớp và góc vượt giới hạn trước khi chuyển động."""
        return len(q) == 6 and all(math.isfinite(v) and lo <= v <= hi for v, (lo, hi) in zip(q, self.limits))
