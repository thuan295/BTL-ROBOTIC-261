> Tài liệu lịch sử trước v3.2. Bố trí xe/bàn nâng, quỹ đạo và thao tác TEACH đã đổi; dùng [README hiện tại](../README.md) để vận hành.

# Đối chiếu hình dáng robot và giao diện điều khiển

Ngày đối chiếu: 30/11/2026. Nguồn chính: `C:\Users\MinhThuan\Documents\HK261\KT ROBOT\All_TN-Robot.pdf`.
Số trang dưới đây tính theo file PDF. Tài liệu là nguồn tham khảo, không phải lệnh triển khai Qt/UDP hoặc cho phép kết nối robot thật.

## Nhận xét bản xưởng trước khi chỉnh

- Các khâu robot được dựng bằng hộp kéo dài giữa gốc frame, khớp bằng hình cầu; không đọc rõ cụm vai, trục động cơ và cổ tay.
- Bố cục mới đã bỏ nhiều chức năng quan sát và số đọc vốn có ở thí nghiệm R1.
- Nhãn nổi nhiều chữ và góc cận cảnh cũ che robot, hình xưởng thiếu chi tiết cơ khí và phân cấp thị giác.

## Đối chiếu trực tiếp tài liệu

| Trang PDF | Quan sát từ hình/nội dung | Áp dụng trong bản sửa |
| --- | --- | --- |
| 3, Hình 2–3 | Đế, vai, L-arm, U-arm, cụm cổ tay và mặt bích; hình bao làm việc | Model cơ khí EDU-6R có vỏ bo tròn, cụm bearing/motor, mặt bích, dây ngoài và đầu công tác; ma trận khớp giữ từ DH Python |
| 5, Hình 5/Bảng 2 | Mode switch, START xanh, HOLD vàng, E-stop đỏ viền vàng, Servo | Nhóm phím vận hành riêng trên tay dạy; trạng thái màu đồng bộ; Servo/FWD/START có khóa điều kiện |
| 6, Bảng 2 tiếp | Manual Speed, COORD, Axis Key | Speed Override cho trạm; Joint/Base/Tool Jog được giữ trong thí nghiệm R1; USER frame chưa triển khai; REMOTE nay là chế độ chỉ quan sát mô phỏng |
| 8, Hình 6/Bảng 3 | Khu menu, trạng thái, màn hình chương trình và thông báo | Tay dạy có status, màn hình công đoạn, tab Vận hành/JOB/Thông tin; thông báo lỗi và nhật ký của phiên |
| 54, giao diện Qt | Tách Connection, Basic control, Set/Get Position, Incremental, Get Joints/FK | Kết nối Python ở topbar; TCP và J1–J6 nằm sát viewport; nhóm nhập vị trí/Jog/TEACH giữ ở thí nghiệm R1 |
| 56, mục 4.2.2–4.2.3 | MOVJ/MOVL, Go Home, tăng/giảm trục, Get Position/Get Joints | Giữ chức năng hiện có; số đọc xưởng dùng WORLD của robot được chọn, thí nghiệm dùng hệ BASE của R1 |

Trang 3, 6, 8, 56 đã render bằng Poppler vào `docs/images/reference-preview/` để đọc hình trực tiếp. Trang 5 và 54 đã được đọc từ ảnh render của lần đối chiếu trước.

## Những gì model mới biểu diễn

`frontend/src/IndustrialRobot.js` dựng model dùng chung cho hai robot trong xưởng và robot ở thí nghiệm riêng. Model dùng các vỏ bo tròn, bearing dạng trụ có nắp/ốc, mặt bích và dụng cụ riêng cho đầu vặn hoặc kẹp pin. Vị trí và hướng lấy từ các frame FK; không có IK thứ hai trong frontend.

Hình học này là EDU-6R tự dựng theo cấu trúc tham khảo; không phải CAD Yaskawa MotoMINI hoặc dữ liệu hiệu chuẩn. Chiều dài/offset/giới hạn vẫn theo `config/robot.json`. Không đổi DH để chỉ làm hình vẽ đẹp hơn.

Xưởng có mặt cắt phòng, sàn epoxy, vạch khu thao tác, cửa kính, tủ điều khiển, bàn nâng chữ X, giá con lăn, khung gầm và bánh xe có vành/lốp. Vỏ xe trong suốt là lớp quan sát tùy chọn; không ảnh hưởng FK/FSM.

Nhãn thiết bị và lưới mặc định tắt để tránh che cơ cấu. Ở góc cận robot, nhãn 3D được ẩn; nhận diện robot vẫn có trên HUD và bộ chọn R1/R2.

## Phím và giới hạn chức năng

- CHECK IK / Chuẩn bị tạo lại kịch bản, kiểm tra các mục tiêu và tắt Servo.
- START/RESUME chạy liên tục; HOLD giữ tiến độ; STOP hủy chu kỳ; RESET nhả chốt và để Servo OFF.
- FWD mới của toàn trạm chạy hết **một công đoạn** rồi HOLD. Công đoạn R1 có thể gồm cả JOB bu lông. Đây là phần mở rộng FSM, không phải bộ thông dịch INFORM.
- Speed Override 10–100% điều chỉnh tốc độ mô phỏng. Không gán nó thành vận tốc thực mm/s của robot hãng.
- Các toggle camera/lưới/TCP/DH/nhãn/vỏ xe chỉ điều khiển quan sát; chọn R2 không tự phát lệnh chuyển động.
- Thí nghiệm riêng R1 giữ Joint/Cartesian, Set Position, Home, Jog, TEACH và MOVJ/MOVL. R2 hiện có readout/quan sát và JOB chuyển pin, chưa có chế độ Jog/TEACH độc lập.
- R2 rút về điểm đỗ sau khi cấp pin mới, trước khi bàn nâng đi lên. Kiểm thử chu kỳ xác nhận R2 ở điểm đỗ trong công đoạn nâng/lắp.
- R2 đỗ ở J1=-90° nếu cấu hình cho phép; các khớp còn lại 0. Đây là điểm đỗ mô phỏng để không vươn qua xe khi nghỉ, không phải kết quả chứng minh tránh va chạm.
- ENABLE/TEST START và REMOTE được nối chức năng phần mềm; chưa có Enable Switch ba vị trí, USER frame, I/O thật, lực siết hoặc tải trọng. Điều kiện xe/cách ly điện vẫn là giả định của kịch bản.


## Bổ sung bàn phím theo ảnh

Các phím AREA/PAGE/DIRECT OPEN/SELECT/CANCEL, mũi tên, SHIFT, INTER LOCK, ENABLE/TEST START, HIGH SPEED, chỉnh dòng và numpad đã được nối chức năng. Thêm VARIABLE I000–I007 và IN/OUT 8 bit mỗi chiều; JOB hỗ trợ DOUT/WAIT IN#/SET/ADD. BWD chỉ xem dòng trước. Phiên mới Servo ON, chờ START; RESET/E-stop vẫn Servo OFF. Bảng chức năng đầy đủ và giới hạn nằm ở TEACH-PENDANT.md.
