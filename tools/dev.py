"""Chế độ chạy test cố định: Vite HMR + tự khởi động lại Python khi source/DH thay đổi."""

import argparse
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:5173/"
LOG_DIR = ROOT / ".dev"


def source_signature():
    """Chỉ theo dõi source backend và cấu hình robot, không theo dõi log/cache/node_modules."""
    paths = [ROOT / "app.py", *(ROOT / "robotics").rglob("*.py"), *(ROOT / "config").glob("*.json")]
    return tuple((str(path), path.stat().st_mtime_ns, path.stat().st_size) for path in sorted(paths) if path.exists())


def responds(port):
    """Kiểm tra cổng trước khi chạy, tránh điều khiển nhầm một tiến trình khác."""
    connection = HTTPConnection("127.0.0.1", port, timeout=0.4)
    try:
        connection.request("GET", "/")
        connection.getresponse().read(1)
        return True
    except OSError:
        return False
    finally:
        connection.close()


def stop_process(process):
    """Chỉ dừng tiến trình con do supervisor này tạo."""
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=4)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=4)


def main():
    """Giữ cả hai server chạy; Ctrl+C hoặc file .dev/stop.request để dừng có kiểm soát."""
    parser = argparse.ArgumentParser(description="EDU-6R dev server with automatic reload")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    node = shutil.which("node")
    vite = ROOT / "frontend" / "node_modules" / "vite" / "bin" / "vite.js"
    if not node or not vite.exists():
        raise SystemExit("Can Node.js va dependencies. Chay: cd frontend, npm ci; sau do chay lai python tools/dev.py.")
    if responds(5173) or responds(8765):
        raise SystemExit("Cong 5173 hoac 8765 dang duoc su dung. Dung server cu truoc; URL test khong tu doi cong.")
    LOG_DIR.mkdir(exist_ok=True)
    stop_request = LOG_DIR / "stop.request"
    stop_request.unlink(missing_ok=True)
    backend = frontend = None
    # Không tạo thêm cửa sổ terminal cho hai tiến trình con trên Windows.
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    interrupted = False

    def interrupt(_signal, _frame):
        nonlocal interrupted
        interrupted = True

    signal.signal(signal.SIGINT, interrupt)
    signal.signal(signal.SIGTERM, interrupt)
    with (LOG_DIR / "python.log").open("a", encoding="utf-8") as py_log, (LOG_DIR / "vite.log").open("a", encoding="utf-8") as vite_log:
        try:
            def start_backend():
                return subprocess.Popen([sys.executable, "-u", str(ROOT / "app.py"), "--port", "8765"], cwd=ROOT,
                                        stdout=py_log, stderr=subprocess.STDOUT, creationflags=flags)

            backend = start_backend()
            frontend = subprocess.Popen([node, str(vite), "--host", "127.0.0.1", "--port", "5173", "--strictPort"],
                                        cwd=ROOT / "frontend", stdout=vite_log, stderr=subprocess.STDOUT, creationflags=flags)
            revision = source_signature()
            generation = 1
            print(f"EDU-6R TEST URL: {URL}\nReact/Three.js: HMR. Python/DH: auto restart. Giu server chay.\n", flush=True)
            opened = False
            restart_pending = None
            saved_state = None
            while not interrupted and not stop_request.exists():
                # Chờ source ổn định 0,7 giây để trình soạn thảo ghi xong nhiều file.
                current = source_signature()
                if current != revision:
                    revision = current
                    restart_pending = time.monotonic() + 0.7
                if restart_pending is not None and time.monotonic() >= restart_pending:
                    stop_process(backend)
                    backend = start_backend()
                    generation += 1
                    restart_pending = None
                    print(f"Reload Python #{generation}", flush=True)
                if frontend.poll() is not None:
                    raise RuntimeError("Vite da dung. Xem .dev/vite.log.")
                if backend.poll() is not None and restart_pending is None:
                    # Lỗi cú pháp được hiển thị qua log; sửa source sẽ kích hoạt chạy lại.
                    print("Python da dung. Sua source de khoi dong lai; xem .dev/python.log.", flush=True)
                    restart_pending = time.monotonic() + 3
                if not opened and responds(5173) and responds(8765):
                    opened = True
                    if not args.no_browser:
                        webbrowser.open(URL)
                state = {"url": URL, "supervisor_pid": os.getpid(), "python_pid": backend.pid,
                         "vite_pid": frontend.pid, "generation": generation}
                if state != saved_state:
                    (LOG_DIR / "state.json").write_text(json.dumps(state), encoding="utf-8")
                    saved_state = state
                time.sleep(0.25)
        finally:
            stop_process(frontend)
            stop_process(backend)
            (LOG_DIR / "state.json").unlink(missing_ok=True)
            stop_request.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
