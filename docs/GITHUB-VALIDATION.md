# Kiểm tra bản chọn lọc đưa lên GitHub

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
