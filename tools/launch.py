"""Chạy một lần bấm: chọn cổng trống, nhận diện ứng dụng rồi mở trình duyệt."""

import argparse
from http.client import HTTPConnection, HTTPException
import json
from pathlib import Path
import sys
import threading
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import APP_ID, APP_INSTANCE, APP_VERSION, Handler, RobotServer


def existing_app(port):
    """Chỉ dùng lại cổng nếu health check nhận diện đúng app và đúng phiên bản."""
    connection = HTTPConnection("127.0.0.1", port, timeout=0.5)
    try:
        connection.request("GET", "/api/health")
        response = connection.getresponse()
        data = json.loads(response.read(4096))
        return response.status == 200 and data.get("app_id") == APP_ID and data.get("version") == APP_VERSION and data.get("instance") == APP_INSTANCE
    except (OSError, ValueError, HTTPException):
        return False
    finally:
        connection.close()


def choose_server(start_port=8765):
    """Không tắt tiến trình khác khi cổng bận; giữ socket đã bind để tránh race chọn cổng."""
    if existing_app(start_port):
        return None, start_port
    for port in range(start_port, start_port + 20):
        try:
            return RobotServer(("127.0.0.1", port), Handler), port
        except OSError:
            continue
    raise OSError("Không tìm được cổng trống. Chạy python app.py --port <cong_khac>.")


def main():
    """Giữ server sống trong cửa sổ chạy; đóng cửa sổ hoặc Ctrl+C sẽ dừng Python."""
    parser = argparse.ArgumentParser(description="Mo website EDU-6R")
    parser.add_argument("--no-browser", action="store_true", help="Chi chay server, khong mo trinh duyet")
    args = parser.parse_args()
    server, port = choose_server()
    url = f"http://127.0.0.1:{port}/"
    print(f"\nEDU-6R v{APP_VERSION}: {url}", flush=True)
    if server is None:
        print("Server dung phien ban da chay. Mo lai website.", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        return
    print("GIU CUA SO NAY MO khi su dung website. Ctrl+C de dung.\n", flush=True)
    if not args.no_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    with server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nDa dung server EDU-6R.")


if __name__ == "__main__":
    main()
