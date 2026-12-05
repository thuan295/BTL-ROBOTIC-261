# JOB điều khiển robot trên Teach Pendant

Đây là bộ lệnh **INFORM-like giới hạn dành cho mô phỏng EDU-6R**, không phải assembly x86 và không tương thích đầy đủ file .JBI của Yaskawa. Không gửi các file này lên robot thật.

Thư mục: `C:\Users\MinhThuan\Downloads\BTL Robot\robot_programs`.

## Chạy trên website

1. F5 ở http://127.0.0.1:5173/.
2. Khi trạm sẵn sàng, chọn **JOB CODE** trên Teach Pendant.
3. Chọn R1/R2, nạp MAIN.jbi hoặc gõ code. Nhấn **CHECK / Biên dịch**.
4. Phiên mới mặc định Servo ON; START chạy liên tục, FWD chạy một lệnh rồi HOLD. START tiếp tục; STOP/RESET/E-stop hủy chương trình, cần CHECK lại để chạy từ đầu. RESET/E-stop vẫn tắt Servo.
5. Nút **Lưu .jbi** ghi trực tiếp vào thư mục này. Đổi tên để tạo JOB mới, tên dạng DEMO_01.jbi. Lưu có thể ghi đè file cùng tên. Nút Đọc lại cập nhật các file đã sửa bằng Visual Studio.

## Cú pháp hỗ trợ

| Lệnh | Ý nghĩa |
| --- | --- |
| NOP | Bước rỗng |
| MOVJ HOME VJ=20 | Nội suy khớp về q=0, VJ từ 1 đến 100% tốc độ tham chiếu mô phỏng |
| MOVJ J=10,0,0,0,0,0 VJ=20 | Sáu góc khớp theo độ; J= là mở rộng của mô phỏng |
| MOVJ P000 VJ=20 | Đi tới điểm TEACH của robot đã chọn |
| MOVL P001 V=30 | Lấy mẫu đường thẳng TCP tới điểm TEACH, V tính mm/s, 1–500 |
| TIMER T=1 | Chờ 1 giây mô phỏng; khoảng 0.05–60 giây |
| WAIT T=1 | Chờ thời gian mô phỏng (0.05–60 giây) |
| DOUT OT#(1) ON | Đặt output mô phỏng 1–8 thành ON/OFF hoặc theo thanh ghi (`B000–B031`/`I000–I007`) |
| PULSE OT#(1) T=0.5 | Phát xung output trong 0.05–60 giây (không nhân Speed Override) |
| DIN B000 IN#(1) | Đọc trạng thái input 1–8 vào thanh ghi |
| WAIT IN#(1)=ON T=10 | Chờ input sống (hoặc so sánh với thanh ghi); timeout 0.05–60 giây → HOLD, có thể bỏ T |
| SET / ADD / SUB / MUL / DIV / AND / OR | Phép toán trên thanh ghi nguyên `I000–I007` (±999999999) và byte `B000–B031` (0–255) |
| INC / DEC / CLEAR | Tăng 1, giảm 1 hoặc đặt về 0 cho thanh ghi `I000–I007` / `B000–B031` |
| *LABEL / JUMP *LABEL | Nhảy tới nhãn trong cùng JOB (hỗ trợ điều kiện hậu tố `IF <điều kiện>`) |
| CALL JOB:NAME / JUMP JOB:NAME / RET | Gọi/nhảy sang file `.jbi` khác trong `robot_programs/` (tối đa 16 JOB lồng nhau) |
| IF ... THEN / ELSEIF ... THEN / ELSE / ENDIF | Rẽ nhánh theo `IN#(1–8)` hoặc so sánh thanh ghi `I000–I007` / `B000–B031` |
| PAUSE | Tạm dừng chương trình (tương đương HOLD) |
| MOVJ / MOVL ... PL=0 | Hỗ trợ dừng chính xác `PL=0` (chưa hỗ trợ PL blending > 0) |
| END | Kết thúc JOB, bắt buộc |

Comment bắt đầu bằng dấu nháy đơn. Có thể có số dòng bốn chữ số ở đầu mỗi dòng. Tối đa 250 dòng/12000 ký tự. Bộ CHECK giải toàn bộ IK/MOVL trước khi đưa lệnh vào hàng đợi. Speed Override vẫn tác động lên thời gian thực thi; VJ không phải vận tốc động cơ thực.

## Các chức năng trên tay dạy

- PLAY/AUTO: chu trình thay pin; JOB CODE: lập trình riêng R1 hoặc R2; TEACH R1: điều khiển thủ công và lưu điểm R1. REMOTE chỉ quan sát mô phỏng, chặn lệnh vận hành cho đến khi trở về PLAY.
- SETUP: chọn 4/6/8 bu lông khi AUTO sẵn sàng, xem DH; chỉnh hình học tại config/robot.json rồi tải lại. Không có editor DH trực tiếp trên UI.
- CODE: chọn robot, nạp/lưu file, INSERT/MODIFY/DELETE, danh sách lệnh và số dòng đang chạy.
- TEACH điểm trong CODE bắt tư thế hiện tại của robot đã CHECK gần nhất. Đổi robot cần CHECK trước khi bắt điểm. Điểm R1 dùng chung với thí nghiệm; điểm R2 ở trong phiên, chưa lưu bền qua F5.
- File code lưu trên đĩa; bản nháp chưa Lưu có thể mất khi F5. Đổi tab trong tay dạy giữ bản nháp.
- Chạy code không gắn/thả pin, không điều khiển bàn nâng và không chạy xen chu trình thay pin. Quay về AUTO chuẩn bị lại kịch bản ban đầu.

VARIABLE và IN/OUT dùng chung dữ liệu cho R1/R2 trong phiên. Input có thể đổi trong lúc WAIT; output/thanh ghi chỉ sửa khi HOLD hoặc đã dừng. CHECK không ghi output hoặc thanh ghi. WAIT IN# dùng thời gian chờ không nhân Speed Override; HOLD/Servo OFF dừng bộ đếm. Timeout đưa về HOLD; đổi input rồi START để tiếp tục. Dữ liệu I/O không tự điều khiển kẹp pin hoặc bàn nâng; không lưu bền qua F5. STOP/E-stop hủy hàng đợi, giữ dữ liệu I/O hiện tại.

Thử IO_DEMO.jbi: CHECK → START → IN/OUT; OT#(1) sáng, JOB chờ IN#(1). Bật IN#(1): JOB ghi I000=2, chạy R1 tới J1=10°, tắt OT#(1) rồi về HOME. Chọn R1 khi chạy ví dụ này.

Các phím điều hướng, numpad, sửa dòng, INTER LOCK, ENABLE/TEST START, USER frame, kiểm tra va chạm quét và `JUMP`/`CALL`/`IF` đã được nối chức năng phần mềm; xem [README chính](../README.md) và [hướng dẫn từng phím](../docs/TEACH-PENDANT.md). BWD chỉ xem dòng trước. Chưa hỗ trợ PL blending (> 0), chạy lùi vật lý, Enable Switch ba vị trí, PLC/I/O thật hoặc mô phỏng tải trọng/lực siết.

## Nguồn đối chiếu

- Ảnh Teach Pendant do người dùng cung cấp.
- Yaskawa: https://knowledge.motoman.com/hc/en-us/articles/33634309555730-Programming-Languages-Developer-Tools
- Tài liệu INFORM: https://knowledge.motoman.com/hc/en-us/articles/4408154827415-YRC1000micro-INFORM-LANGUAGE

INFORM thật lưu JOB .JBI, dùng các lệnh MOVJ/MOVL; cú pháp HOME/J= và phần định nghĩa điểm trong project này là quy ước riêng để học tập. Các file mẫu không phải bản xuất controller hãng.
