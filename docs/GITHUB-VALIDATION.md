# Kiểm tra bản chọn lọc đưa lên GitHub

## Cập nhật BTL ROBOTIC 261 — giao diện và tài liệu

Kiểm tra lại ngày 05/12/2026 trên source cập nhật: gợi ý cạnh nút tự ẩn sau 2 giây, LCD cao hơn, chữ nhập rõ hơn và bản frontend build tương ứng.

| Kiểm tra lại lần cập nhật | Kết quả |
|---|---|
| `npm test` | 18/18 đạt |
| `npm run build` | Đạt; cảnh báo chunk Three.js > 500 kB |
| `python -B tools/smoke_battery_line_http.py` | PASS: session, CHECK, servo/START, loại pin lỗi, R3/MC/OT#1, phục vụ frontend |
| So nội dung backend với commit đã có | Toàn bộ `robotics/**/*.py` giữ nguyên byte; nhóm 35 test backend bên dưới là kết quả của lần trước, không phải lần chạy lại này |
| README, chỉ mục tài liệu, hướng dẫn cấu trúc | Không có liên kết file cục bộ bị thiếu |
| Banner `docs/assets/overview.svg` | XML hợp lệ; sơ đồ minh họa, không phải ảnh chụp chương trình |

Đã đổi tên repository từ `app_test` thành `BTL-ROBOTIC-261`, giữ nguyên ID và lịch sử Git. Luồng xử lý robot và cache dây chuyền không thay đổi trong lần cập nhật giao diện/tài liệu này. Không ghi nhận kiểm chứng tương tác trình duyệt mới trong lần cập nhật này.

## Bằng chứng lần đưa mã lên ban đầu

Ngày 05/12/2026. Thực hiện trên checkout `app_test` được sao chép có chọn lọc từ `BTL Robot final`, không sửa thư mục nguồn gốc trong lần chuẩn bị GitHub.

| Phạm vi | Lệnh/cách kiểm tra | Kết quả |
|---|---|---|
| Backend dây chuyền hiện tại | unittest: `test_battery_line.py`, `test_teach_line.py`, `test_limits.py`, `test_motion_continuity.py` | 35/35 đạt, 98.578 giây |
| Frontend | `cd frontend`, `npm ci --no-audit --no-fund`, `npm test` | Cài đúng lockfile; 18/18 đạt |
| Build frontend | `npm run build` | Đạt; còn cảnh báo chunk Three.js lớn hơn 500 kB |
| API HTTP cục bộ | `python -B tools/smoke_battery_line_http.py` | PASS: session, CHECK chứng nhận song song, servo/START, pin NG/W01/thùng lỗi; TEACH chọn R3, băng MC tới IN#1, OT#1 đúng bộ điều khiển; phục vụ frontend |
| Bảo toàn mã nguồn | So byte với thư mục final cho `robotics`, `frontend/src`, `frontend/test`, `tests`, `robot_programs` và cấu hình được giữ | Trùng nội dung; cache trạm cũ được loại riêng như giải thích trong REPOSITORY-GUIDE |
| Byte mã Python trong Git | So nội dung stage với file `robotics/**/*.py` | Trùng byte, giữ chữ ký cache dây chuyền |
| Danh sách tải lên | Kiểm tra danh sách file stage và mẫu khóa riêng/GitHub token/AWS access key thông dụng | Không có node_modules/cache Python/PDF/Word/video, không có file khớp các mẫu khóa đã quét |
| Tài liệu | Kiểm tra liên kết Markdown cục bộ trong README và REPOSITORY-GUIDE | Hợp lệ |

Bộ unittest toàn dự án đã được khởi chạy nhưng dừng khi tới phần tính lại tuyến/va chạm trạm hai robot cũ; không ghi nhận bộ đầy đủ là PASS trong lần này. Báo cáo `VALIDATION.md` được giữ từ bản nguồn, không thay thế cho bằng chứng chạy mới tại đây. Nhóm 35 test ở bảng trên đã chạy riêng đến hết và đạt.

Đây là bằng chứng mã nguồn, test, build và API loopback. Chưa thao tác giao diện trong trình duyệt ở lần đóng gói này, chưa kiểm chứng robot/PLC thật. Việc đưa mã lên repository không đồng nghĩa triển khai website hoạt động trên GitHub Pages.
