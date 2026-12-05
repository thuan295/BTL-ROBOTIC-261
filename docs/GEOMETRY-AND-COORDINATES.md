> Tài liệu lịch sử trước v3.2. Bố trí xe/bàn nâng, quỹ đạo và thao tác TEACH đã đổi; dùng [README hiện tại](../README.md) để vận hành.

# EDU-6R: hình học, va chạm và hệ tọa độ

## Phạm vi đã thống nhất

Giữ mô hình 3D và kích thước EDU-6R. Đối chiếu mục 3.2 của `HUONG_DAN_SU_DUNG.md` trong bộ BTL_KTRB để bổ sung cách biểu diễn BASE, TOOL và FORM. Các số 169.5 mm, Home (185, 0, 125) mm và TOOL 45/70 mm là thông số MotoMINI/cảnh lab, chai; không gán vào trạm pin EDU-6R.

## BASE, WORLD và Home

- WORLD giữ nguyên bố trí cảnh. R1 trong trạm gá ngược tại (0, 0, 865) mm; R2 tại (1400, 0, 0) mm, quay đế 180°. Trong bàn thí nghiệm, WORLD ở mặt lắp đế R1.
- ROBOT / BASE ở trên trục S, cao 320 mm so với mặt lắp đế EDU-6R (chiều cao trục L trong cấu hình DH hiện tại). Trục Z theo hệ đế robot, X hướng trước khi S=0. Khi R1 gá ngược, BASE Z hướng xuống trong WORLD.
- Work Home vẫn là mọi góc khớp bằng 0; hình dáng tay không đổi. TOOL 01 tại Home: (660, 0, 235.692) mm trong BASE; hướng (180, 0, 0) độ. TOOL 00: (660, 0, 348.692) mm. Cánh tay dưới EDU-6R ở Home có offset DH 60°, khác MotoMINI.
- Tư thế **đỗ** ban đầu của R1 trong trạm là J=(0, 60, -80, 0, 0, 0) độ, đã kiểm tra không chạm vật. Đây không phải Work Home. Tư thế khởi động q=0 cũ chạm trục bánh xe.
- Rx, Ry, Rz theo trục cố định, R = Rz · Ry · Rx. Chiều các khớp giữ theo trục DH đang dựng hình; không đổi dấu U/B theo URDF của một robot khác. S+ vẫn quay ngược chiều kim đồng hồ nhìn theo +Z đế.

## TOOL và dữ liệu điểm

- TOOL 00: mặt bích.
- TOOL 01: đầu vặn của R1 hoặc bộ kẹp pin R2. Khoảng từ mặt bích tới TCP là 113 mm, theo vị trí mặt bích/dụng cụ trong bản vẽ 3D EDU-6R hiện có.
- Chọn TOOL chỉ đổi TCP tham chiếu, không tháo mô hình dụng cụ khỏi robot. Khung va chạm của dụng cụ vật lý vẫn hoạt động với TOOL 00.
- ROBOT → chọn R1/R2 → chọn TOOL. Readout BASE/WORLD và trục TCP cập nhật theo TOOL; hình học robot không nhảy.
- Biến vị trí ROBOT lưu sáu góc khớp, `base_tcp`, TOOL và FORM. FRONT/BACK phân theo hướng bán kính cổ tay trong mặt phẳng vai; UP/DOWN theo nhánh khuỷu của DH EDU-6R; FLIP khi |J4| > 90°. Đây là nhãn tư thế mô phỏng EDU-6R, không phải mã bit FORM của tủ Yaskawa thật.
- MOVJ gọi điểm dùng đúng góc khớp đã dạy; MOVL tiếp tục giải IK từ nghiệm trước. Không tự đổi FORM khi nạp điểm. FORM không khớp góc khớp bị từ chối.
- Điểm cũ thiếu metadata được bổ sung BASE/TOOL 01/FORM từ chính góc khớp đã lưu. Giá trị `tcp` cũ (MOUNT) được giữ cho tương thích JOB, bên cạnh `base_tcp` mới. Nhập Cartesian từ giao diện dùng BASE; API cũ không gửi `pose_frame` vẫn dùng MOUNT. API mới gửi `pose_frame: "BASE"`.
- Điểm R1/R2 lưu độc lập trong localStorage theo cấu hình DH; R1 dùng khóa cũ, R2 dùng hậu tố `.R2`. Phạm vi không gồm nâng cấp toàn bộ giao diện TEACH R2 (bước 6).

## Sửa bộ kẹp R2

Ống gá nối chồng mặt bích và thân kẹp, không còn hở dọc cổ tay. Ray kẹp dài đủ để cả hai má luôn gắn vào ray khi mở và đóng. Ray chuyển về phía sau TCP; thân má kéo dài tới ray, tránh thanh ngang nằm xuyên giữa mặt trên pin. Không đổi vị trí TCP, chiều dài tay hoặc kích thước pin.

## Va chạm

- Backend kiểm tra tay dưới, tay trên, khớp, dây, cột/đế, mặt bích, dụng cụ và pin đang giữ. Môi trường gồm khung/trục/bánh/chân đỡ xe, bàn nâng, giá pin, phôi, giá gá R1, tủ, tường và sàn; bàn thí nghiệm có bàn gá/pin/chân bàn. Vỏ xe trong suốt là lớp minh họa không có mặt trong khung va chạm.
- Khâu tay dùng capsule, vỏ và dụng cụ dùng hộp có hướng. Bánh xe/khớp được bao bởi thể tích bảo thủ nên có thể dừng sớm hơn mặt lưới hiển thị.
- Quét giữa hai tư thế theo chặn trên độ dịch chuyển của các khớp, bước tối đa 1 mm và khoảng đệm 3 mm. Hai đầu an toàn không đủ để chấp nhận đoạn đi. Kiểm tra MOVJ, mẫu MOVL, lệnh API, JOB code và lúc nội suy chạy.
- Kiểm tra robot với môi trường, cặp robot với nhau và một số cặp khâu không kề nhau; không coi các khớp liền nhau là vật cản. Đây là mô hình va chạm hình học xấp xỉ, không phải mô phỏng lưới CAD hay chứng nhận an toàn công nghiệp.
- Chỉ cho phép mũi đầu vặn tiếp xúc pin khi gần đúng vị trí bu lông; các phần kẹp chỉ tiếp xúc phôi khi gần tâm, đúng độ cao và hướng xuống. Không bỏ qua toàn bộ phôi/khung.
- CHECK lỗi không đổi góc khớp, chủ sở hữu pin hoặc chạy một phần chương trình. Nếu xuất hiện vật cản trong lúc chạy, giữ tư thế an toàn trước bước bị chặn, đưa về HOLD và báo bộ phận/vật cản.
- DISPLAY → Vùng va chạm để xem các hộp môi trường trong WORLD. Khung robot được kiểm tra tại backend; lớp debug hiện chỉ vẽ hộp môi trường.
- Sau cảnh báo: STOP → TEACH để chuyển sang bàn thí nghiệm. PLAY trở về trạm ở tư thế đỗ an toàn. Không cho đổi cảnh giữa lúc bàn giao pin.

## Ranh giới với bước 4

Quỹ đạo AUTO cũ có va chạm và bị chặn khi CHECK/START. Đợt này hoàn thiện chặn va chạm (bước 3), chưa dạy lại toàn bộ quỹ đạo (bước 4). Không được tắt bộ kiểm tra để coi chu kỳ cũ là đạt.

Các kiểm thử cũ về FSM/chủ sở hữu pin/chương trình dùng `check_collisions=False` để kiểm tra riêng logic tuần tự. Phiên website/API luôn dùng mặc định `True`, không có lệnh từ giao diện để tắt. `tests/test_geometry.py` kiểm tra chính sách mặc định bật, đường bị chặn, vật cản giữa hai đầu và pin đang giữ. Kiểm thử frontend dùng Three.js thực để xác nhận các chi tiết kẹp giao nhau tại chỗ gá khi mở/đóng.
