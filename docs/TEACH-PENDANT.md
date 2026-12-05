# Teach Pendant EDU-6R v4.3.0

Cập nhật 05/12/2026. Hướng dẫn đầy đủ: [HUONG-DAN-HE-THONG.md](HUONG-DAN-HE-THONG.md), phần 5 và 7–18. Các mục dưới đây đối chiếu với All_TN-Robot.pdf tr.5–17. Bản cũ ở [archive/TEACH-PENDANT-v3.5.md](archive/TEACH-PENDANT-v3.5.md).

## Vận hành

- **PLAY/AUTO dây chuyền:** DATA → Khôi phục cảnh (khi cần) → CHECK IK + VA CHẠM → SERVO READY → START. Ba robot chạy song song theo liên động. FWD chạy tới khi một làn bất kỳ xong đoạn hiện tại rồi HOLD; BWD chỉ chuyển con trỏ xem làn. HOLD đóng băng mọi làn và thiết bị; STOP kết thúc chu trình, giữ nguyên phôi.
- **TEACH:** chọn R1/R2/R3 → READY → giữ ENABLE/Space → jog trục. Nhả ENABLE hoặc rời cửa sổ thì dừng và tắt Servo. Trong PLAY/REMOTE, rời cửa sổ không HOLD dây chuyền.
- **FAST/SLOW** (tr.6): INCH → LOW → MED → HIGH. INCH nhích 0.1° (JOINT) hoặc 0.2 mm / 0.2° (Cartesian) mỗi lần nhấn. HIGH SPEED/Shift chỉ có tác dụng khi giữ cùng ENABLE.
- **Giới hạn TEACH:** mọi chuyển động TEACH giữ TCP ≤ 250 mm/s, kể cả jog JOINT ở tư thế duỗi xa. Quãng jog tính theo thời gian thật, không phụ thuộc tần suất cập nhật.
- **TEST START / FWD / BWD** (tr.7): READY + ENABLE (+ INTER LOCK cho TEST) và giữ phím. Tốc độ là giá trị nhỏ hơn giữa tốc độ lập trình và mức tay (INCH chạy như LOW), TCP ≤ 250 mm/s. Không nhân hai hệ số. Nhả phím thì HOLD.
- **Dừng:** HOLD giữ tiến độ; STOP hủy chuyển động, giữ phôi và xóa con trỏ FWD/BWD; E-STOP chốt dừng, Servo OFF và xóa con trỏ; RESET không tự bật Servo. Mở cửa/che màn sáng trong AUTO gây dừng bảo vệ W04; đóng lại, XÁC NHẬN AN TOÀN rồi START.

## Gắp/thả và cấp pin khi TEACH

Chi tiết và bảng tọa độ mẫu ở phần 8.5–8.7 của hướng dẫn.

- **OT#1 = kẹp của R2/R3** (huong_dan_thi_nghiem_robot.pdf tr.3, tr.6). Bật/tắt bằng nút OT#1 trong bảng MACHINE CONTROLLER, trang IN/OUT, hoặc `DOUT OT#(1) ON/OFF` + `TIMER T=0.20` trong JOB. Mỗi robot có I/O riêng.
- **Gắp** khi đầu kẹp chúc thẳng xuống ngay trên pin: lệch ngang < 13 mm, cao −2..+4 mm, xoay ≤ 5°. Pin trên đồ gá chỉ gắp được khi đồ gá mở. Không đạt thì kẹp đóng rỗng, IN#6 OFF, nhật ký ghi lý do.
- **Thả** chỉ trên đồ gá (mở, trống), điểm dừng băng tải (trống) hoặc ô thùng kế tiếp. Chỗ khác: kẹp giữ nguyên, W05, JOB HOLD.
- **MACHINE CONTROLLER** (TEACH và JOB CODE; All_TN-Robot.pdf tr.26): START/STOP băng tải, KẸP/MỞ KẸP đồ gá. Băng tải đưa pin qua cảm biến kiểm tra tới chặn cuối, dừng và bật IN#1; robot nhấc pin thì băng đưa pin kế tiếp. Băng/xi lanh tự dừng nếu sắp chạm robot. Ở PLAY AUTO các nút này bị khóa.
- Tín hiệu dây chuyền được chép vào IN#1–8 của cả ba robot mỗi khi đổi, nên JOB R3 dùng được `WAIT IN#(1)=ON`.
- Sau khi tập, DATA → Khôi phục cảnh trước CHECK AUTO.

## Soạn JOB (tr.14–16)

- Chọn INSERT/MODIFY/DELETE rồi ENTER. INSERT chèn sau dòng con trỏ và bị chặn sau END.
- Khi ô số dòng được chọn, phím số gõ số dòng mới. Số vượt quá độ dài JOB bắt đầu lại từ chữ số vừa bấm.
- **Ghi tư thế hiện tại:** trong TEACH với cùng robot của CODE, nhập `MOVJ P* VJ=20` hoặc `MOVL P* V=100` (có trong INFORM LIST), chọn INSERT/MODIFY rồi ENTER. Hệ thống TEACH điểm trống kế tiếp và thay `P*` bằng mã thật.
- CHECK liệt kê mọi lỗi cú pháp với tên JOB và số dòng, tối đa 20 lỗi.
- MOVJ VJ = 1–100 % tốc độ khớp datasheet. MOVL V = 1–1000 mm/s; vượt giới hạn thì báo lỗi rõ.
- TIMER/WAIT T và NOP hiển thị đúng loại lệnh và không nhân theo SPEED.

## JOB và dữ liệu

Phạm vi lệnh hỗ trợ:
- MOVJ/MOVL, CALL/RET, JUMP, IF/ELSEIF/ELSE/ENDIF, PAUSE.
- DIN/PULSE, DOUT/WAIT và các phép toán trên biến I/B.
- Biến I000–I007, B000–B031; IN/OT 1–8.

Chưa hỗ trợ MOVC/MOVS, PL khác 0, UNTIL và các biến D/R/P.

Ở JOB CODE, OT#1 của R2/R3 đóng/mở kẹp; băng tải và đồ gá điều khiển bằng bảng MACHINE CONTROLLER, không bằng lệnh JOB. Ở AUTO dây chuyền, IN#1–8 do thiết bị điều khiển (xem phần 6.3 của hướng dẫn).

Điểm P000–P019 riêng cho từng robot (R1, R2, R3), lưu TOOL/FORM/Joint/TCP trong trình duyệt theo DH. Thêm khối `limits` vào `config/robot.json` không làm mất điểm đã dạy.
