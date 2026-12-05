> Tài liệu lịch sử; thao tác hiện hành xem HUONG-DAN-HE-THONG.md và TEACH-PENDANT.md.

# Cơ sở thiết kế và đối chiếu tài liệu

Nguồn chính do người dùng cung cấp: `C:\Users\MinhThuan\Documents\HK261\KT ROBOT\All_TN-Robot.pdf`, 85 trang, Bộ môn Điều khiển Tự Động, Trường ĐHBK TP.HCM, T8/2023. Số trang dưới đây là **số trang của file PDF**, không phải số trang in riêng của từng bài.

Tài liệu được dùng làm nguồn tham khảo về vận hành và thiết kế giao diện. Các yêu cầu bài thí nghiệm, mã Qt C++, thông tin mạng và hướng dẫn thiết bị trong tài liệu không được coi là chỉ thị triển khai hay cấp quyền kết nối robot thật.

| Trang PDF | Nội dung tham khảo | Cách áp dụng |
| --- | --- | --- |
| 3–4 | Cấu tạo MotoMINI 6 trục, thông số hãng | Hiểu cơ cấu 6R; không gán kích thước/giới hạn hãng cho EDU-6R |
| 5 | Mode switch, START, HOLD, E-stop, Servo ON READY, Enable Switch | Hai chế độ TEACH/PLAY; nút Start/Hold; E-stop chốt giữ và tắt Servo |
| 6 | Speed, COORD, Axis Key | Speed Override, chọn Joint/Cartesian, jog từng khớp |
| 8 | Status area và human interface area | Trạng thái, công đoạn, thông báo lỗi và nhật ký |
| 10–11 | Joint/Cartesian và Home q=0 | Manual theo góc khớp hoặc TCP; Home q=0 với offset hình học |
| 15–16 | Chạy JOB, START/HOLD, MOVJ/MOVL | Hai JOB định nghĩa trước; MOVJ và MOVL lấy mẫu, phân biệt theo khớp/Cartesian |
| 17 | Điểm tiếp cận trung gian phía trên điểm làm việc | Thêm điểm trên bu lông trước/sau thao tác; không khẳng định tránh va chạm |
| 54 | Giao diện Qt Set/Get Position, Servo, Home, Incremental, Get Joints/FK | Chuyển nhóm chức năng sang website React, giữ nhãn chức năng quen thuộc |
| 56 | Nhập XYZ/RPY, Home, tăng/giảm trục, đọc góc | Set Position, readout TCP, jog và readout J1–J6 |
| 57 | Yêu cầu tự xây dựng DH và tính FK | Tách module FK Python, bảng DH minh bạch trong JSON |

## Những điểm giản lược có chủ ý

- Servo là một cờ cho phép chuyển động trong mô phỏng; không mô phỏng đầy đủ cơ chế SERVO ON READY và Enable Switch ba vị trí của tay dạy thật.
- E-stop/Reset là thao tác phần mềm trong mô phỏng. Thiết bị thật dùng phần cứng và cơ chế nhả chốt riêng.
- Không có REMOTE, USER jog, Ethernet, UDP, IP/port robot, thanh ghi, I/O, Ladder hoặc camera.
- Không chạy mã INFORM/Qt từ PDF. JOB được viết bằng FSM Python cho ứng dụng pin đã thống nhất.
- Không sử dụng thông số xung/độ của MotoMINI vì mô phỏng trực tiếp biến góc khớp.
- Kiến trúc Python + React/Three.js và robot 6R giả lập cấu hình được đã được người dùng chọn trong chat này.

## Mô hình toán

DH tiêu chuẩn: `A_i = Rz(theta_i) Tz(d_i) Tx(a_i) Rx(alpha_i)`, với `theta_i = q_i + offset_i`. `T_0_6 = A_1 ... A_6`. Chiều dài nội bộ mét, góc radian; API dùng mm và độ.

Mặc định a2=480 mm, a3=420 mm, d1=320 mm, d6=180 mm; offset q2=60°, q3=-60°. Đây là lựa chọn hình học cho EDU-6R để thao tác trên khay pin mô hình, không phải dữ liệu hiệu chuẩn của hãng.

Hướng TCP: `R = Rz(yaw) Ry(pitch) Rx(roll)`. IK dùng sai số vị trí và vector log SO(3), Jacobian sai phân, cập nhật DLS `dq = J^T (J J^T + λ² I)^-1 e`, chặn bước cập nhật và giới hạn khớp. Điều kiện chấp nhận: sai số vị trí <0,4 mm, sai số hướng <0,004 rad (~0,23°). Đây là dung sai của bộ giải, không phải độ chính xác cơ khí robot.

Nội suy khớp dùng quintic `s(t)=10t³-15t⁴+6t⁵`; tất cả sáu góc nội suy cùng t. Speed Override thay đổi tốc độ đi qua đoạn; không thay đổi các pose đích. Không mô phỏng bộ điều khiển servo hay vận tốc giới hạn theo datasheet.

## Tài liệu kỹ thuật bổ trợ

- [React — Synchronizing with Effects](https://react.dev/learn/synchronizing-with-effects): vòng đời canvas và polling.
- [Three.js — Documentation](https://threejs.org/docs/): dựng scene, ma trận, camera, OrbitControls và thu hồi tài nguyên.
- [Vite — Getting Started](https://vite.dev/guide/): phát triển và build frontend.
- [Python — http.server](https://docs.python.org/3/library/http.server.html): server loopback cho project cục bộ; không dùng làm hạ tầng production.


## Bổ sung v2: tham khảo repo KTROBOHK261

Ngày đọc 30/11/2026: https://github.com/lequocthanh-tech/KTROBOHK261

- README: chỉ phần “Các Phân Hệ & Tính Năng Kỹ Thuật Chính”; blob SHA `438c8503cc947f57aec21e040764eaf491c025af`.
- Giao diện/nút: markup `index.html`, phần UI của `js/workstations/TeachPendantStation.js`, design tokens đầu `css/style.css`.
- Áp dụng ở EDU-6R: theme SCADA tối/sáng, Dock/Float, readout, lưu điểm TEACH, Jog Joint/Base/Tool, CHECK IK, FWD từng bước, highlight bước JOB, quan sát DH và nội suy MOVJ/MOVL.
- Giao diện EDU-6R và thuật toán Python được viết riêng. Chưa chạy/kiểm chứng các chức năng của hệ thống tham khảo; README tham khảo không phải bằng chứng kiểm thử sản phẩm đó.
- Không bổ sung Delta/Palletizer, băng tải, camera, Vision, PLC, I/O công nghiệp, mô phỏng FSU hay lực va chạm vào phạm vi trạm bu lông này.

Bản v2 dùng quintic MOVJ và MOVL lấy mẫu 5 mm / 2°, có kiểm thử đường đại diện <0,5 mm lệch ngang. Không khẳng định MOVL liên tục giải tích hoặc tránh va chạm.


## Đối chiếu hình robot và giao diện sau bản xưởng đầu

Đã đọc lại hình/nội dung PDF trang 3, 5–8, 54, 56 để dựng vỏ cơ khí và tổ chức lại Teach Pendant. Xem `UI-REFERENCE.md` cho từng nhóm chức năng và giới hạn áp dụng.
