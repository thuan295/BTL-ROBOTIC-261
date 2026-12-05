"""Máy chủ website cục bộ: Python xử lý FK/IK và trạng thái, phục vụ React đã build."""

import argparse
import hashlib
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import secrets
import threading
import time
from urllib.parse import urlparse

from robotics.core.model import RobotModel
from robotics.cell.battery_line import BatteryLine as Simulation

ROOT = Path(__file__).resolve().parent
APP_ID = "edu6r-ev-workcell"
APP_VERSION = "4.3.0"
APP_INSTANCE = hashlib.sha256(str(ROOT).lower().encode()).hexdigest()[:16]


def local_origin(origin):
    """Chỉ cho phép UI cùng máy (Vite/Live Server), không mở CORS cho website Internet."""
    if not origin:
        return True
    try:
        parsed = urlparse(origin)
        return parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1", "::1")
    except ValueError:
        return False


class RobotServer(ThreadingHTTPServer):
    """Kho phiên riêng của server; không dùng trạng thái robot toàn cục giữa các tab."""

    daemon_threads = True

    def __init__(self, address, handler=BaseHTTPRequestHandler):
        super().__init__(address, handler)
        self.model = RobotModel()
        self.sessions = {}
        self.session_lock = threading.Lock()

    def new_session(self):
        """Khởi tạo phiên mới, thu hồi phiên bỏ trống quá 2 giờ."""
        with self.session_lock:
            now = time.monotonic()
            self.sessions = {k: v for k, v in self.sessions.items() if now - v[2] < 7200}
            if len(self.sessions) >= 100:
                raise ValueError("Đã đạt giới hạn phiên. Khởi động lại server để giải phóng.")
            key = secrets.token_urlsafe(24)
            self.sessions[key] = [Simulation(self.model), threading.Lock(), now]
            return key, self.sessions[key]


class Handler(BaseHTTPRequestHandler):
    """API JSON theo phiên; CORS giới hạn localhost, tài nguyên tĩnh chỉ từ frontend/dist."""

    def log_message(self, fmt, *args):
        # Tránh in 20 dòng/giây khi frontend cập nhật chuyển động.
        if self.path != "/api/tick":
            super().log_message(fmt, *args)

    def cors_headers(self):
        """Cho phép header phiên khi React chạy trên cổng localhost khác với Python."""
        origin = self.headers.get("Origin")
        if origin and local_origin(origin):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")

    def do_OPTIONS(self):
        """Trả preflight cho Live Server/Vite; không dùng cookie hoặc Allow-Credentials."""
        if not local_origin(self.headers.get("Origin")):
            return self.json_reply({"error": "Origin không được phép."}, HTTPStatus.FORBIDDEN)
        self.send_response(HTTPStatus.NO_CONTENT)
        self.cors_headers()
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Session-ID")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Max-Age", "600")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def json_reply(self, data, status=HTTPStatus.OK):
        """JSON UTF-8, chặn cache để trạng thái luôn phản ánh phiên hiện tại."""
        body = json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        """Health check và phục vụ bản build, gồm React/Three.js đóng gói offline."""
        path = urlparse(self.path).path
        if path == "/api/health":
            return self.json_reply({"ok": True, "app_id": APP_ID, "version": APP_VERSION,
                                    "instance": APP_INSTANCE, "model": self.server.model.config["name"]})
        if path == "/api/programs":
            # Chỉ đọc JOB trong thư mục dự án; không cho chọn đường dẫn tùy ý.
            folder = (ROOT / "robot_programs").resolve()
            items = [{"name": p.name, "source": p.read_text(encoding="utf-8")} for p in sorted(folder.glob("*.jbi")) if p.resolve().is_relative_to(folder) and p.stat().st_size <= 65536]
            return self.json_reply({"programs": items})
        base = (ROOT / "frontend" / "dist").resolve()
        requested = (base / ("index.html" if path == "/" else path.lstrip("/"))).resolve()
        if not requested.is_relative_to(base) or not requested.is_file():
            return self.json_reply({"error": "Không tìm thấy tài nguyên. Chạy npm run build trong frontend nếu thiếu bản build."}, HTTPStatus.NOT_FOUND)
        body = requested.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mimetypes.guess_type(requested.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        """Xác thực cấu trúc yêu cầu và khóa từng phiên trước khi thay đổi mô phỏng."""
        try:
            # Local-only: không chấp nhận trình duyệt ở website khác gửi lệnh.
            origin = self.headers.get("Origin")
            if not local_origin(origin):
                return self.json_reply({"error": "Origin không được phép."}, HTTPStatus.FORBIDDEN)
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 <= size <= 100000:
                raise ValueError("Yêu cầu quá lớn.")
            data = json.loads(self.rfile.read(size) or b"{}")
            if not isinstance(data, dict):
                raise ValueError("Yêu cầu phải là JSON object.")
            path = urlparse(self.path).path
            if path == "/api/session":
                key, session = self.server.new_session()
                return self.json_reply({"session": key, "state": session[0].snapshot()})
            if path not in ("/api/control", "/api/tick", "/api/state", "/api/remote"):
                return self.json_reply({"error": "API không tồn tại."}, HTTPStatus.NOT_FOUND)
            key = self.headers.get("X-Session-ID", "")
            with self.server.session_lock:
                session = self.server.sessions.get(key)
            if session is None:
                return self.json_reply({"error": "Phiên không tồn tại. Tải lại trang để mở phiên mới."}, HTTPStatus.UNAUTHORIZED)
            sim, lock, _ = session
            with lock:
                now = time.monotonic()
                session[2] = now
                if path == "/api/remote":
                    sim.pendant.remote(data)
                elif path == "/api/control":
                    sim.command(data)
                elif path == "/api/tick":
                    sim.tick(now - sim.last_tick)
                    sim.last_tick = now
                return self.json_reply({"state": sim.snapshot()})
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            return self.json_reply({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
        except (BrokenPipeError, ConnectionResetError):
            return


def main():
    """Mặc định chỉ lắng nghe loopback, phù hợp project học tập trên máy cá nhân."""
    parser = argparse.ArgumentParser(description="EDU-6R EV Battery Robot Simulator")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with RobotServer(("127.0.0.1", args.port), Handler) as server:
        print(f"EDU-6R ready: http://127.0.0.1:{args.port}", flush=True)
        print("Ctrl+C de dung server. Python FK/IK; React + Three.js 3D.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

