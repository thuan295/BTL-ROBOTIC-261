# Hướng dẫn hệ thống EDU-6R v4.3.0

Cập nhật 05/12/2026. Áp dụng cho dây chuyền robot xử lý pin chạy song song (ba robot R3 ∥ R1 ∥ R2).

# 1. Đọc trước khi sử dụng
Hệ thống EDU-6R mô phỏng một dây chuyền xử lý bộ pin. Băng tải đưa pin qua cảm biến kiểm tra tới chặn cuối băng; R3 gắp pin đặt vào đồ gá; đồ gá kẹp pin vào chuẩn; R1 (gá ngược, làm việc từ dưới đồ gá) lắp và siết bu lông bằng tô vít cấp bu lông tự động; R2 gắp thành phẩm xếp vào thùng. Ba robot chạy song song, đồng bộ bằng tín hiệu liên động.
Tài liệu áp dụng cho bản 4.3.0 ngày 05/12/2026. Khi giao diện hoặc hành vi khác với tài liệu, kiểm tra đúng thư mục project và khởi động lại Python trước khi thao tác tiếp.
Mô hình là EDU-6R phục vụ học tập, không phải CAD hoặc bộ điều khiển MotoMINI/YRC1000micro đã hiệu chuẩn. Tốc độ khớp lấy theo bảng thông số MotoMINI (All_TN-Robot.pdf tr.4, Bảng 1); kích thước tay EDU-6R khác MotoMINI nên có thêm giới hạn tốc độ TCP. Hệ thống không tính lực kẹp, mô-men siết, tải trọng, biến dạng hay mạch an toàn điện thật.
## 1.1 Chọn đúng quy trình

|Bạn muốn làm gì?|Đọc phần nào?|Điểm bắt đầu|
|---|---|---|
|Chạy dây chuyền liên tục|Phần 3, 5 và 6|PLAY, DATA, CHECK|
|Hiểu tốc độ, takt và giới hạn|Phần 7|Bảng giới hạn và SPEED|
|Di chuyển R1 hoặc R2 bằng tay|Phần 8–10|TEACH, chọn robot, READY, ENABLE|
|Lưu và gọi lại điểm dạy|Phần 11|TEACH, bảng điểm|
|Viết và chạy JOB riêng|Phần 12–16|EDIT / CODE|
|Xử lý cảnh báo dây chuyền W01–W04|Phần 6.5 và 19|Bảng dây chuyền dưới cảnh 3D|
|Khắc phục lỗi hoặc mất kết nối|Phần 19|Thông báo trên LCD và cửa sổ Python|

Đọc các quy tắc HOLD, STOP, E-STOP, dừng bảo vệ và RESET trước khi chạy. Các phím dừng và cửa/màn sáng trong mô phỏng không thay thế thiết bị an toàn của robot thật.
## 1.2 Thuật ngữ

|Thuật ngữ|Ý nghĩa trong hệ thống|
|---|---|
|Joint, J1–J6 hoặc S/L/U/R/B/T|Sáu góc khớp robot, hiển thị bằng độ|
|TCP|Điểm làm việc của dụng cụ đang chọn|
|FK / IK|Tính TCP từ góc khớp / tìm góc khớp từ TCP; Python là nguồn tính toán|
|MOVJ / MOVL|Nội suy theo khớp / đường TCP thẳng (lấy mẫu IK)|
|CHECK|Kiểm tra IK, giới hạn tốc độ và va chạm trước khi chạy|
|Làn (lane)|Chuỗi việc của một thiết bị: CONV, R3, FIX, R1, R2|
|Token liên động|Tín hiệu một làn phát ra để làn khác được đi tiếp, ví dụ "đã kẹp"|
|Takt|Thời gian giữa hai thành phẩm liên tiếp|
|Cảm biến quang điểm dừng|Cảm biến trước chặn cuối băng, là IN#1 của dây chuyền|
|FORM|Nhánh tư thế tay robot: FRONT/BACK, UP/DOWN, FLIP/NOFLIP|

# 2. Chuẩn bị và khởi động
## 2.1 Điều kiện trên máy
Giữ nguyên cấu trúc thư mục project. Cần Python 3.11 trở lên và trình duyệt hỗ trợ WebGL như Chrome hoặc Edge. Frontend đã build nằm trong frontend\dist; không cần chạy npm mỗi lần sử dụng.

|Tệp|Vai trò|
|---|---|
|app.py|Máy chủ mô phỏng (phiên bản 4.3.0)|
|config\robot.json|Bảng DH, giới hạn khớp và khối limits (tốc độ theo datasheet, TCP, mức tay)|
|config\battery_line.json|Thông số thiết bị: tốc độ băng tải, thời gian kẹp, trục vặn, bước ren, số lớp thùng|
|config\battery_line_routes.json|Lịch song song đã thẩm định cho 4/6/8 bu lông|
|robot_programs|Các JOB .jbi|
|docs|Hướng dẫn; bản cũ ở docs\archive|

## 2.2 Mở website
1. Mở thư mục project BTL Robot.
2. Nhấp đúp CHAY_WEBSITE.cmd.
3. Giữ cửa sổ Python đang mở trong suốt buổi sử dụng.
4. Chờ trình duyệt mở địa chỉ được in trong cửa sổ. Cổng mặc định là 8765; nếu bận, bộ khởi chạy chọn cổng khác trong khoảng 8765–8784.
5. Chờ cảnh 3D và trạng thái Python xuất hiện. Không mở frontend\dist\index.html bằng file://.
Phiên mới mặc định PLAY và chưa chạy. Sau CHECK hệ thống tắt Servo; phải bật SERVO READY lại trước START.
## 2.3 Khởi chạy bằng lệnh
```text
python tools\launch.py
python tools\launch.py --no-browser
python app.py --port 8765
```
## 2.4 Khi nào cần khởi động lại?
Sau khi cập nhật mã Python, đóng đúng cửa sổ máy chủ rồi chạy lại CHAY_WEBSITE.cmd; giao diện 4.3.0 từ chối backend cũ. F5 tạo phiên mô phỏng mới. Điểm TEACH được phục hồi từ bộ nhớ trình duyệt; JOB .jbi nằm trên đĩa.

# 3. Chạy nhanh dây chuyền
1. Chọn PLAY.
2. Mở SETUP, chọn 4, 6 hoặc 8 bu lông khi dây chuyền đang sẵn sàng.
3. Mở DATA. Nếu đã chạy hoặc đã TEACH, nhấn Khôi phục cảnh mô phỏng: robot về vị trí đỗ, một pin chờ ở đầu băng; điểm dạy và bộ đếm được giữ, Servo tắt.
4. Trong bảng dây chuyền dưới cảnh 3D, chọn kết quả cảm biến kiểm tra cho pin kế tiếp: Đạt hoặc Lỗi.
5. Nhấn CHECK IK + VA CHẠM. Lần đầu sau khi đổi mã/cấu hình có thể mất vài phút; nếu khớp lịch đã thẩm định thì gần như tức thời.
6. Nhấn SERVO READY, chọn SPEED, nhấn START.
7. Quan sát SEQUENCE MONITOR (menu JOB): năm làn chạy song song, làn đang chờ ghi rõ chờ tín hiệu nào. Bảng dây chuyền hiển thị takt và năng suất.
8. HOLD giữ mọi làn; START tiếp tục. STOP kết thúc chu trình và giữ nguyên phôi; muốn chạy lại phải Khôi phục cảnh rồi CHECK.
CHECK không di chuyển robot hay pin. Khôi phục cảnh là thao tác riêng có thay đổi tư thế/phôi.

# 4. Nhận diện giao diện
## 4.1 Cảnh 3D

|Thiết bị|Ý nghĩa|
|---|---|
|Băng tải 1 và 2|Thanh băng chạy cùng tốc độ thật của pin (0.25 m/s), chỉ khi băng có điện|
|Ba cảm biến quang|Có pin đầu vào; kiểm tra (xanh Đạt, đỏ Lỗi); điểm dừng trước chặn cuối (IN#1)|
|Chặn cuối băng|Vật dừng cứng dự phòng, cách mặt pin 5 mm khi pin dừng theo cảm biến|
|Cơ cấu đẩy và thùng lỗi|Đẩy pin Lỗi ra khỏi băng, thùng chứa 3 pin rồi được đổi|
|Đồ gá 3-2-1|Hai gối đỡ, chặn chuẩn mặt −X và −Y, hai xi lanh kẹp đẩy từ +X và +Y (hành trình 30 mm)|
|Bộ cấp bu lông|Cấp bu lông cho tô vít R1; báo sẵn sàng (IN#7)|
|Thùng thành phẩm|Xếp chồng 3 lớp; đầy thì đổi thùng|
|Hàng rào, cửa và màn sáng|Cửa an toàn phía +X và màn sáng ở cửa cấp pin; mở/che gây dừng bảo vệ|

Dùng kéo chuột để xoay, cuộn để thu/phóng; DISPLAY chọn góc nhìn, lưới, trục, vệt TCP và vùng va chạm.
## 4.2 Bảng dây chuyền dưới cảnh 3D
Bảng hiển thị bộ đếm thành phẩm/loại, số pin trong thùng, takt trung bình, takt lý thuyết, năng suất pin/giờ và vị trí từng pin. Các nút: Đạt/Lỗi cho pin kế tiếp; Mở/Đóng cửa an toàn; Che/Giải phóng màn sáng; XÁC NHẬN AN TOÀN; Đổi thùng thành phẩm; Tự đổi thùng; Mô phỏng lực siết NG.
## 4.3 Các vùng Teach Pendant

|Vùng|Nội dung|
|---|---|
|Cụm phía trên|REMOTE, PLAY, TEACH, START, HOLD, STOP, E-STOP|
|Thanh SPEED|Hệ số 10–100% cho chuyển động robot trong PLAY|
|LCD|Trạng thái, menu, SEQUENCE MONITOR, CODE, dữ liệu và lỗi|
|Bàn phím dưới LCD|READY, ENABLE, trục ±, FAST/SLOW, INSERT/MODIFY/DELETE, số|

Trên màn hình rộng từ 1100 px và cao từ 600 px, cảnh 3D và Teach Pendant cùng cao vừa cửa sổ:
- Cụm phím trên, LCD và bàn phím của pendant luôn nằm trong màn hình (đã kiểm tra ở 1366×768 và 1920×1080).
- Chỉ trang nội dung LCD cuộn khi dài, ví dụ bảng TEACH hay MACHINE CONTROLLER. Lăn chuột trên LCD chỉ cuộn LCD, không cuộn cả trang.
- Cột bên trái tự cuộn để xem bảng dây chuyền và readout dưới cảnh 3D; kéo "Chiều cao" để đổi tỉ lệ.
- Thu gọn / Phóng to / Thả nổi nằm trên hàng tiêu đề Teach Pendant.
- Nhật ký phiên ở cuối trang.

## 4.4 Menu chính

|Menu|Vai trò|
|---|---|
|JOB|SEQUENCE MONITOR năm làn song song hoặc nội dung JOB code|
|VARIABLE|I000–I007, B000–B031|
|IN/OUT|Tám đầu vào và tám đầu ra mô phỏng|
|ROBOT / POSITION|Chọn R1/R2/R3 để xem và TEACH|
|SETUP|Số bu lông và bảng DH|
|DISPLAY / UTILITY|Góc nhìn, hiển thị, tài liệu, kết nối lại|
|EDIT / CODE|Soạn, CHECK, lưu và chạy JOB riêng|
|DATA|CHECK IK + VA CHẠM, khôi phục cảnh, trạng thái IN#1–8|

# 5. PLAY, TEACH, REMOTE và các phím dừng
## 5.1 Chọn chế độ
PLAY chạy tự động dây chuyền hoặc JOB code. TEACH dùng để jog, dạy điểm và chạy thử có ENABLE (All_TN-Robot.pdf tr.5–7). REMOTE khóa lệnh tại tay dạy và nhận lệnh qua API của phiên. Đổi chế độ dừng chương trình và tắt Servo.
## 5.2 Phân biệt các lệnh

|Lệnh|Tác dụng|Muốn chạy tiếp|
|---|---|---|
|START|Bắt đầu hoặc tiếp tục dây chuyền đã CHECK|Cần PLAY, Servo ON, mạch an toàn OK|
|HOLD|Đóng băng mọi làn: robot, băng tải, kẹp, trục vặn|START tiếp tục đúng chỗ|
|FWD (PLAY)|Chạy tới khi bất kỳ làn nào xong đoạn hiện tại rồi HOLD|START hoặc FWD tiếp|
|STOP|Kết thúc chu trình, giữ nguyên tư thế và vị trí pin|Khôi phục cảnh, CHECK|
|E-STOP|Dừng khẩn, Servo OFF cả ba robot, trục vặn dừng; van kẹp giữ trạng thái|RESET, READY, Khôi phục cảnh|
|RESET|Nhả chốt E-STOP/ALARM|Không tự bật Servo, không tự di chuyển|
|Dừng bảo vệ|Mở cửa hoặc che màn sáng khi AUTO → HOLD và báo W04|Đóng cửa/giải phóng, XÁC NHẬN AN TOÀN, START|

## 5.3 SERVO READY và ENABLE
Trong PLAY, SERVO READY bật Servo. Trong TEACH cần READY và giữ ENABLE (Space). Nhả ENABLE hoặc rời cửa sổ trình duyệt khi đang TEACH sẽ dừng và tắt Servo. Ở PLAY/REMOTE, rời cửa sổ không làm dây chuyền HOLD; dùng HOLD/STOP/E-STOP khi cần dừng.

# 6. Quy trình dây chuyền song song và liên động
## 6.1 Năm làn

|Làn|Chuỗi việc trong một chu kỳ|
|---|---|
|CONV (băng tải)|Cấp pin → kiểm tra 0.8 s → Đạt: chạy tới điểm dừng, phát "pin tại điểm dừng"; Lỗi: đẩy vào thùng lỗi, cấp pin mới|
|R3 cấp pin|Chờ "pin tại điểm dừng" → hạ, kẹp 0.2 s, nhấc (phát "R3 nhấc pin" để băng cấp pin mới) → mang tới S3 → chờ "đồ gá trống" → đặt pin, mở kẹp, rút (phát "pin đã đặt") → rời vùng đồ gá (phát "R3 rời vùng") → về chờ|
|FIX đồ gá|Chờ "pin đã đặt" → kẹp 0.3 s (phát "đã kẹp") → chờ "siết xong" → mở kẹp (phát "đã mở kẹp")|
|R1 bu lông|Chờ "đã kẹp" → với từng bu lông: tới làn, đưa bu lông vào lỗ, siết (trục quay + tiến theo bước ren), rút → bu lông cuối phát "siết xong"|
|R2 thành phẩm|Chờ "đã mở kẹp" và "R3 rời vùng" → gắp thành phẩm, rời đồ gá (phát "đồ gá trống") → chờ thùng còn chỗ → đặt vào lớp kế tiếp → về chờ S2|

Nhờ liên động, R3 đã chờ sẵn pin mới ở S3 trong lúc R1 siết pin trước; R2 mang thành phẩm đi trong lúc R3 đặt pin mới. R1 đi bu lông theo đường rắn bò và đảo chiều ở chu kỳ kế tiếp nên không có hành trình quay về.
## 6.2 Chứng nhận khi CHECK
CHECK làm ba việc: (1) tính hồ sơ thời gian từng đoạn trong giới hạn tốc độ/gia tốc; (2) quét va chạm từng đoạn với cảnh tĩnh và mọi trạng thái thiết bị có thể gặp; (3) dựng đồ thị thứ tự từ các token liên động, tìm mọi cặp đoạn của hai robot có thể chạy cùng lúc ở bất kỳ SPEED/HOLD/thời gian chờ nào và kiểm tra va chạm robot–robot cho từng cặp. Đồ thị cũng phát hiện khóa chết và đoạn giả định sai trạng thái thiết bị (ví dụ vào đồ gá khi kẹp có thể đang đóng).
Khi chạy, mỗi chu kỳ mô phỏng vẫn kiểm tra tư thế sống của ba robot làm lớp dự phòng. Phát hiện va chạm thì ALARM và Servo OFF.
## 6.3 Bảng I/O dây chuyền
Ở AUTO dây chuyền, IN#1–8 do thiết bị điều khiển (không bấm tay). Bảng có ở DATA.

|Input|Tín hiệu|Tham chiếu|
|---|---|---|
|IN#1|Pin tại điểm dừng (cảm biến quang cuối băng)|All_TN-Robot.pdf tr.26: băng tải dừng khi cảm biến bị che|
|IN#2|Kết quả kiểm tra Đạt (mô phỏng)|Cảm biến kiểm tra|
|IN#3|Có pin trên đồ gá|tr.26: tín hiệu vị trí đặt|
|IN#4|Đồ gá đã kẹp|Cảm biến hành trình xi lanh|
|IN#5|Đồ gá đã mở|Cảm biến hành trình xi lanh|
|IN#6|Đầu kẹp đang giữ pin|Cảm biến kẹp|
|IN#7|Bộ cấp bu lông sẵn sàng / siết đạt|TQ OK|
|IN#8|Cửa đóng và màn sáng thông|Mạch an toàn|

## 6.4 Thiết bị và thời gian công nghệ
Thông số trong config\battery_line.json: băng tải 0.25 m/s; kiểm tra 0.8 s; đẩy pin lỗi 1.2 s; đóng/mở kẹp robot 0.2 s; xi lanh đồ gá 0.3 s; trục vặn 0.5 s với bước ren 0.8 mm × 6 vòng (tiến 4.8 mm, đầu vặn đi lên đúng quãng này khi siết); kiểm tra lực siết 0.05 s; cấp bu lông 0.3 s; thùng 3 lớp, đổi thùng 5 s. Thời gian thiết bị/công nghệ là thời gian thực, không nhân theo SPEED. Sửa file rồi khởi động lại Python; CHECK sẽ thẩm định lại.
## 6.5 Cảnh báo dây chuyền

|Mã|Ý nghĩa|Xử lý|
|---|---|---|
|W01|Pin Lỗi tại cảm biến kiểm tra; cơ cấu đẩy loại pin|Tự động; cảnh báo xóa khi pin Đạt kế tiếp qua kiểm tra|
|W02|Lực siết bu lông không đạt (mô phỏng NG) → HOLD|Kiểm tra, nhấn START: bu lông đó được siết lại|
|W03|Thùng thành phẩm đầy; R2 chờ ở hành lang|Đổi thùng (tự động hoặc nút Đổi thùng); R2 tự đi tiếp|
|W04|Mở cửa an toàn hoặc che màn sáng khi AUTO → dừng bảo vệ|Đóng/giải phóng, XÁC NHẬN AN TOÀN, START|
|W05|TEACH/CODE: tắt OT#1 khi pin chưa nằm đúng chỗ đỡ; kẹp giữ nguyên, JOB HOLD|Hạ pin đúng lên đồ gá mở, điểm dừng băng tải hoặc ô thùng kế tiếp (phần 8.5) rồi tắt OT#1|

# 7. Tốc độ, SPEED và takt
## 7.1 Giới hạn tốc độ đang dùng

|Thông số|Giá trị|Nguồn|
|---|---|---|
|Tốc độ khớp S, L|315 °/s|All_TN-Robot.pdf tr.4, Bảng 1 (MotoMINI)|
|Tốc độ khớp U|420 °/s|Bảng 1|
|Tốc độ khớp R, B, T|600 °/s|Bảng 1|
|Gia tốc khớp|≈3 × tốc độ (945–1800 °/s²)|Giả định; Bảng 1 không có gia tốc|
|MOVL tối đa|1000 mm/s (V=1–1000)|Giới hạn cấu hình|
|TCP khi MOVJ ở PLAY|≤ 2000 mm/s|Giới hạn cấu hình cho tay EDU-6R dài hơn MotoMINI|
|TCP khi TEACH (jog, di chuyển điểm, TEST, FWD/BWD)|≤ 250 mm/s|Tốc độ giảm khi dạy|

Giới hạn nằm trong khối limits của config\robot.json. Bộ định thời chứng minh vận tốc và gia tốc của từng đoạn nằm trong giới hạn kể cả khi đổi SPEED giữa chừng. Đây là giới hạn phần mềm cho mô hình; EDU-6R không phải MotoMINI, nên không coi các số này là thông số đã đo trên robot thật.
## 7.2 SPEED
SPEED 10–100% là hệ số thời gian cho chuyển động robot trong PLAY; 100% là hồ sơ nhanh nhất đã được chứng nhận. Đổi SPEED có chuyển tiếp êm, mất khoảng 1–2 s. Cả ba robot dùng chung hệ số nên giữ đúng thứ tự tương đối. Băng tải, kẹp, trục vặn, kiểm tra, cấp bu lông, TIMER/PULSE/WAIT không nhân theo SPEED.
## 7.3 Takt đo trong mô phỏng

|Số bu lông|Takt đo (4 pin liên tục)|Takt danh định|Năng suất|
|---|---|---|---|
|4|23.85 s|24.06 s|151 pin/giờ|
|6|27.55 s|27.74 s|131 pin/giờ|
|8|31.35 s|31.57 s|115 pin/giờ|

Số liệu từ tools/validate_battery_line.py ngày 05/12/2026, SPEED 100%, va chạm bật, CHECK không dùng cache mất 109–124 s. Takt đo là khoảng giữa hai pin thành phẩm liên tiếp ở chế độ ổn định.
Bản 4.2 chạy tuần tự một chu kỳ 6 bu lông mất 177.8 s. Tăng tốc đến từ: giới hạn khớp theo datasheet, hồ sơ thời gian bớt dè dặt nhưng vẫn được chứng nhận, chỉ lắp/siết một lượt bu lông, đường bu lông rắn bò, và ba robot chạy song song. Takt phụ thuộc thời gian thiết bị trong battery_line.json và chi phí tick của máy.
## 7.4 Tốc độ TEACH (All_TN-Robot.pdf tr.6)
FAST/SLOW đổi qua 4 mức INCH → LOW → MED → HIGH. HIGH SPEED chỉ có tác dụng khi giữ (Shift), cùng ENABLE.

|Mức|JOINT|Tịnh tiến|Quay|
|---|---|---|---|
|INCH|0.1° mỗi lần nhấn|0.2 mm mỗi lần nhấn|0.2° mỗi lần nhấn|
|LOW|3 °/s|10 mm/s|5 °/s|
|MED|10 °/s|40 mm/s|15 °/s|
|HIGH|25 °/s|120 mm/s|40 °/s|
|HIGH SPEED (giữ)|50 °/s|250 mm/s|80 °/s|

Mọi chuyển động TEACH bị giới hạn TCP 250 mm/s: jog JOINT ở tư thế duỗi xa tự giảm tốc. Quãng jog tính theo thời gian thật, không phụ thuộc tần suất cập nhật trình duyệt. TEST START, FWD/BWD chạy với tốc độ nhỏ hơn giữa tốc độ lập trình (VJ/V) và mức tay đang chọn (INCH chạy như LOW), không nhân hai hệ số (tr.7).

# 8. Jog R1, R2, R3 và gắp/thả pin khi TEACH
## 8.1 Jog liên tục
1. Dừng JOB đang chạy. Nếu đang HOLD, nhấn STOP trước khi jog.
2. Nhấn TEACH, chọn đúng R1, R2 hoặc R3 trong LCD.
3. Chọn JOINT để bắt đầu dễ quan sát. Chọn LOW bằng FAST/SLOW (mức hiện tại hiện trên thanh tốc độ).
4. Nhấn SERVO READY.
5. Giữ Space hoặc ENABLE. Kiểm tra trạng thái Servo và robot đích.
6. Giữ một phím trục + hoặc −. Robot chạy trong thời gian giữ.
7. Nhả phím trục để dừng jog trục đó. Nhả ENABLE để dừng và tắt Servo.
8. Đọc lại các góc khớp/TCP để xác nhận chiều vừa di chuyển.
Tốc độ jog theo mức tay ở phần 7.4; TCP không vượt 250 mm/s ở mọi mức. Cả ba robot dạy được: R1 (đầu vặn), R2 (kẹp thành phẩm), R3 (kẹp cấp pin).
Có thể dùng cảm ứng để giữ nhiều trục nếu thiết bị hỗ trợ. Trên chuột thông thường, dùng Space giữ ENABLE rồi chuột nhấn trục. Không cần cố dùng cùng một con trỏ chuột để giữ hai nút riêng biệt.
## 8.2 INCH
Nhấn SLOW tới mức INCH (All_TN-Robot.pdf tr.6). Mỗi lần nhấn phím trục chỉ nhích một bước: JOINT 0.1°; hệ Cartesian 0.2 mm cho tịnh tiến hoặc 0.2° cho quay. Nhấn FAST để trở lại LOW/MED/HIGH.
## 8.3 Va chạm khi jog
Nếu bước tiếp theo chạm vật, backend chặn bước đó. Nhả trục, đọc bộ phận va chạm và chọn chiều đi ra. Không nhấn lặp lại cùng chiều để ép xuyên vật. Nếu chốt ALARM đã bật, RESET trước khi READY.
Jog hoặc nhập vị trí làm hết hiệu lực CHECK JOB trước đó. Sau khi đổi tư thế, phải CHECK lại JOB từ tư thế mới.
## 8.4 Mất focus và watchdog
Trong TEACH, nhả ENABLE, chuyển tab trình duyệt, ẩn cửa sổ hoặc mất focus sẽ gửi yêu cầu dừng. Ở PLAY/REMOTE, rời cửa sổ không HOLD dây chuyền. Tín hiệu ENABLE có watchdog khoảng 0.6 giây. Sau mất kết nối, quan sát lại trạng thái và bật READY/ENABLE theo điều kiện; không giả định chuyển động cũ tự tiếp tục.

## 8.5 Gắp và thả pin bằng OT#1
Giống bài thí nghiệm, đầu tay của robot được bật/tắt bằng output **OT#1** (huong_dan_thi_nghiem_robot.pdf tr.3 và tr.6: nút OT#1, IN/OUT → General Purpose Output). Ở dây chuyền này, OT#1 của R2 và R3 điều khiển bộ kẹp; R1 không có kẹp. Mỗi robot có bộ điều khiển I/O riêng, nên OT#1 của R2 và OT#1 của R3 là hai tín hiệu khác nhau.
Có ba cách bật/tắt OT#1 cho robot đang chọn:
1. Nút **OT#1 kẹp** trong bảng MACHINE CONTROLLER, ngay dưới màn TEACH.
2. Menu IN/OUT → OUTPUT → OT#(1).
3. Trong JOB: DOUT OT#(1) ON / DOUT OT#(1) OFF, thêm TIMER T=0.20 để chờ kẹp đóng hẳn (giống bài mẫu tr.10–11).
Kẹp đóng/mở mất 0.2 s (gripper_s trong config/battery_line.json). Khi kẹp đóng xong, hệ thống kiểm tra có pin nằm đúng giữa hai má không:
|Điều kiện gắp|Giá trị|
|---|---|
|Đầu kẹp|chúc thẳng xuống (Rx = 180°, Ry = 0°, sai lệch ≤ khoảng 8°)|
|Xoay quanh trục đứng|cạnh dài pin nằm giữa hai má, lệch ≤ 5°|
|Lệch ngang so với tâm pin|< 13 mm (cùng giới hạn nam châm ở tr.3)|
|Độ cao đầu kẹp|40 mm trên tâm pin, cho phép −2..+4 mm (cùng khe hở ở tr.3)|
|Pin trên đồ gá|đồ gá phải MỞ KẸP|
Đạt điều kiện thì pin đi theo đầu kẹp và IN#6 của robot đó bật. Không đạt thì kẹp vẫn đóng nhưng không có pin; nhật ký ghi lý do, ví dụ "lệch cao +10.0 mm". Tắt OT#1, chỉnh vị trí rồi bật lại.
Khi tắt OT#1 lúc đang giữ pin, kẹp chỉ mở nếu pin đang nằm đúng trên một chỗ đỡ: đồ gá đang mở và trống, điểm dừng cuối băng tải còn trống, hoặc ô kế tiếp của thùng thành phẩm. Cùng dung sai như khi gắp (cao −2..+6 mm). Ở chỗ khác, kẹp giữ nguyên, OT#1 tự bật lại và báo W05, để pin không rơi; nếu đang chạy JOB thì JOB HOLD.
Robot giữ pin được kiểm tra va chạm cả khối pin khi jog. Hạ pin chạm mặt đỡ thì được, ép xuyên vào thì bị chặn.
## 8.6 Cấp pin bằng băng tải khi TEACH (Machine Controller)
Trong bài thí nghiệm, băng tải do Machine Controller điều khiển độc lập với chế độ robot (All_TN-Robot.pdf tr.26): nhấn Start (DI_0) băng chạy, Stop (DI_1) băng dừng; khi vật che cảm biến (DI_11) băng dừng và báo IN#1 cho robot. Bảng **MACHINE CONTROLLER** mô phỏng đúng chức năng đó trong TEACH và JOB CODE:
|Nút|Tác dụng|
|---|---|
|START băng tải (DI_0)|Cấp pin mới ở đầu băng. Pin qua cảm biến kiểm tra (Đạt/Lỗi chọn ở bảng dưới cảnh 3D), pin lỗi bị đẩy vào thùng lỗi, pin đạt chạy tới chặn cuối và dừng, IN#1 bật|
|STOP băng tải (DI_1)|Dừng băng ngay|
|KẸP / MỞ KẸP đồ gá|Đóng/mở hai xi lanh kẹp trong 0.3 s; IN#4 đã kẹp, IN#5 đã mở|
Khi robot nhấc pin khỏi điểm dừng, băng tải (nếu vẫn START) tự đưa pin kế tiếp. Nếu pin đang chạy sắp chạm R3 đang hạ thấp ở điểm gắp, băng tải tự dừng và ghi nhật ký; nâng R3 lên rồi START lại. Xi lanh kẹp cũng dừng nếu sắp chạm robot. E-STOP dừng băng tải.
Ở PLAY AUTO, băng tải và đồ gá do chương trình dây chuyền điều khiển, các nút này bị khóa. Về PLAY thì băng tải thủ công tự dừng.
IN#1–8 của cả ba bộ điều khiển nhận tín hiệu dây chuyền mỗi khi tín hiệu đổi. Vì vậy JOB của R3 dùng được WAIT IN#(1)=ON để chờ pin. Bấm tay IN# trên trang IN/OUT vẫn có tác dụng cho tới khi tín hiệu thật đổi.
## 8.7 Bài tập: một vòng gắp/thả bằng tay
Tọa độ dưới đây là TCP TOOL 01 trong hệ BASE của từng robot (cách nhập ở phần 10.2), FORM FRONT / DOWN / NOFLIP. Đây là các tư thế chương trình AUTO dùng; đã kiểm tra IK và va chạm. Đi giữa hai vị trí xa nhau thì qua điểm chờ, không MOVJ thẳng khi đang giữ pin.
|Robot · vị trí|X, Y, Z (mm) · Rx, Ry, Rz (°)|
|---|---|
|R3 trên điểm dừng băng tải|−100, −610, −70 · 180, 0, 90|
|R3 gắp ở điểm dừng|−100, −610, −270 · 180, 0, 90|
|R3 điểm chờ S3|100, −360, 330 · 180, 0, 90|
|R3 trên đồ gá|650, 0, 330 · 180, 0, 90|
|R3 đặt lên đồ gá|650, 0, 150 · 180, 0, 90|
|R2 điểm chờ S2|350, −100, 330 · 180, 0, −90|
|R2 trên đồ gá|150, 640, 330 · 180, 0, −90|
|R2 gắp trên đồ gá|150, 640, 150 · 180, 0, −90|
|R2 ra ngoài / hành lang|400, −450, 230 rồi −300, −450, 230 · 180, 0, −90|
|R2 trên thùng|−570, −150, 80 · 180, 0, −90|
|R2 đặt thùng lớp 1 / 2 / 3|−570, −150, −284 / −192 / −100 · 180, 0, −90|
1. TEACH → chọn R3 → SERVO READY. Mở bảng MACHINE CONTROLLER, chọn Đạt cho pin kế tiếp, nhấn START băng tải. Chờ IN#1 "Có pin".
2. Giữ ENABLE, đưa R3 tới "trên điểm dừng" (MOVJ), rồi "gắp ở điểm dừng" (MOVL, mức LOW).
3. Bấm OT#1 kẹp R3. Sau 0.2 s, IN#6 "đang giữ pin".
4. MOVL lên "trên điểm dừng", MOVJ tới S3, MOVJ tới "trên đồ gá", MOVL xuống "đặt lên đồ gá". Đồ gá phải đang MỞ.
5. Bấm OT#1 lần nữa để mở kẹp: pin nằm trên đồ gá, IN#3 bật. MOVL lên "trên đồ gá", MOVJ về S3.
6. Nhấn KẸP đồ gá rồi MỞ KẸP (thử xi lanh). R2 không gắp được pin khi đồ gá đang kẹp.
7. Chọn R2: S2 → "trên đồ gá" → "gắp trên đồ gá" (MOVL) → OT#1 → lên "trên đồ gá" → S2 → "ra ngoài" → "hành lang" → "trên thùng" → "đặt thùng lớp 1" (MOVL) → OT#1 để thả → lên "trên thùng".
8. Dạy các vị trí thành điểm Pxxx khi đúng chỗ để dùng lại trong JOB (phần 11 và 16.5).
9. Xong bài, vào DATA → Khôi phục cảnh trước khi CHECK AUTO. CHECK AUTO từ chối nếu đồ gá còn kẹp, kẹp robot còn đóng hoặc pin không ở đầu băng.
R1 siết bu lông chỉ có trong chu trình AUTO; jog R1 trong TEACH không lắp bu lông. Pin tập bằng tay được R2 gắp dù chưa đủ bu lông.

# 9. Hệ tọa độ, TOOL và FORM

|Lựa chọn|Điều nó quyết định|Điểm dễ nhầm|
|---|---|---|
|JOINT|Trục ± tác động góc J1–J6|Đơn vị độ, không phải mm|
|BASE|Jog theo trục hệ đế robot|R1 gá ngược nên Z BASE khác Z WORLD|
|TOOL|Jog theo hướng dụng cụ hiện tại|Đổi hướng dụng cụ làm đổi hướng trục TOOL|
|USER|Jog theo hệ người dùng định nghĩa trong BASE|Phải áp dụng đủ XYZ và Rx/Ry/Rz|
|WORLD|Hệ chung để bố trí và quan sát trạm|Chọn hiển thị WORLD không đổi hệ nhập tọa độ thủ công|

Gốc ROBOT/BASE nằm trên trục S, cách mặt gá 320 mm dọc Z của robot. Không dùng trực tiếp một tọa độ WORLD đọc được để nhập vào ô ROBOT/BASE.
## 9.1 TOOL 00 và TOOL 01
ROBOT / POSITION cho chọn TCP. TOOL 00 ở mặt bích. TOOL 01 ở điểm làm việc dụng cụ, lệch 113 mm so với mặt bích trên EDU-6R. Đổi TOOL làm đổi tọa độ TCP và dữ liệu liên quan; không làm thay chiều dài cơ khí tay robot.
Điểm dạy lưu TOOL cùng sáu góc khớp và FORM. Khi gọi điểm, hệ thống dùng metadata của điểm. Kiểm tra TOOL trước khi TEACH hoặc dùng MOVL.
## 9.2 FORM và góc định hướng
Hướng dùng Rx/Ry/Rz theo R = Rz × Ry × Rx. FORM gồm FRONT/BACK, UP/DOWN và FLIP/NOFLIP. Cùng một TCP có thể có nhiều nghiệm IK; FORM giúp giữ nhánh tư thế đã chọn.
Nếu MOVL báo đổi nhánh hoặc không giữ được FORM, thêm điểm trung gian ở vùng trống, hoặc chọn MOVJ sau khi kiểm tra đường đi. Không đổi FORM tùy ý chỉ để làm mất thông báo lỗi.
## 9.3 Thiết lập USER
1. Trong TEACH chọn USER.
2. Nhập X, Y, Z bằng mm và Rx, Ry, Rz bằng độ trong hệ BASE.
3. Nhấn Áp dụng USER khi không có chuyển động.
4. Dùng INCH hoặc LOW để kiểm tra từng chiều trục.
5. Đối chiếu số đọc BASE/WORLD trước khi thực hiện chuyển động dài.

# 10. Nhập tọa độ và gọi Home
## 10.1 Di chuyển bằng góc khớp
1. Vào TEACH và chọn robot.
2. Chọn Nhập: Joint / độ; nhấn Lấy vị trí hiện tại.
3. Thay đổi nhỏ một góc trong sáu ô S, L, U, R, B, T.
4. Chọn MOVJ nếu mục tiêu là di chuyển theo khớp.
5. Bật READY, giữ ENABLE, rồi nhấn Di chuyển tới tọa độ.
6. Giữ ENABLE tới khi xong. Nhả ENABLE để hủy phần chuyển động thủ công còn lại.
Giới hạn góc hiện tại: J1 ±170°, J2 ±100°, J3 ±140°, J4 ±180°, J5 ±120°, J6 ±360°. Giá trị ngoài giới hạn bị backend từ chối.
## 10.2 Di chuyển bằng TCP
Chọn ROBOT / BASE TCP. Nhấn Lấy vị trí hiện tại, sửa XYZ bằng mm và Rx/Ry/Rz bằng độ. Xác nhận FORM, TOOL và MOVJ/MOVL. Giữ ENABLE khi phát lệnh di chuyển. Cần kiểm tra cả tư thế đích và đường đi; đích đạt IK không bảo đảm đường đi tránh vật.
Với MOVL, thử thay đổi nhỏ theo một trục trước. Nếu báo không đạt IK, đổi nhánh hoặc va chạm, dùng điểm trung gian hợp lý thay vì tăng tốc hoặc kéo đích xa hơn.
## 10.3 HOME
Work Home là q = 0 của EDU-6R. Nó khác tư thế đỗ AUTO và không phải số liệu Home của MotoMINI. HOME cũng cần READY/ENABLE và đường về phải qua kiểm tra va chạm.
Nếu HOME bị chặn, không vô hiệu hóa kiểm tra. Di chuyển ra vùng trống bằng các điểm đã kiểm tra rồi thử lại. Khôi phục cảnh mô phỏng là thao tác tái tạo kịch bản; không thay HOME trong bài thực hành dạy điểm.

# 11. Dạy, sửa, xóa và lưu điểm
## 11.1 Tạo điểm
1. Chọn robot R1 hoặc R2 trong TEACH.
2. Đưa robot tới tư thế mong muốn bằng jog hoặc nhập tọa độ.
3. Nhả phím chuyển động. Kiểm tra TOOL, FORM và số đọc.
4. Nhập Tên điểm dễ nhận biết, ví dụ TIEP_CAN hoặc RUT_AN_TOAN.
5. Nhấn TEACH vị trí hiện tại.
6. Ghi lại mã P000–P019 mà hệ thống cấp cho robot đó.
Mỗi robot có tối đa 20 điểm độc lập. P000 của R1 không phải P000 của R2. Dữ liệu gồm sáu góc khớp, TCP BASE, TOOL, FORM và tên.
## 11.2 Sửa hoặc đổi tên
Chọn điểm trong danh sách để nạp vào các ô. Sửa dữ liệu rồi nhấn Lưu tọa độ vào Pxxx. Đổi tên bằng ô tên và nút Đổi tên. Chỉ sửa khi không chuyển động. Sửa điểm không tự đưa robot tới điểm đó.
Để thay một điểm bằng tư thế robot đang đứng, chọn điểm, nhấn Lấy vị trí hiện tại và lưu tọa độ vào Pxxx. Đọc lại điểm trước khi CHECK JOB sử dụng nó.
## 11.3 Đi tới và xóa
Chọn MOVJ hoặc MOVL, bật READY, giữ ENABLE rồi nhấn Đi tới. Nhả ENABLE sẽ dừng/hủy phần chuyển động thủ công theo quy tắc TEACH. Xóa loại điểm khỏi danh sách của robot đang chọn; kiểm tra các JOB có dùng điểm đó trước khi xóa.
## 11.4 Sau F5 hoặc đổi trình duyệt
Điểm được lưu trong bộ nhớ trình duyệt theo cấu hình DH và được phục hồi sau F5. Đổi profile, đổi origin/cổng, xóa dữ liệu trình duyệt hoặc đổi DH có thể làm không tìm thấy bộ điểm cũ. File JOB không chứa toàn bộ dữ liệu điểm dạy.
Trước khi chuyển project sang máy khác, sao lưu JOB và ghi lại/bảo quản dữ liệu điểm dạy riêng. Không coi việc sao chép thư mục robot_programs là đã chuyển đủ điểm Pxxx.

# 12. Soạn và lưu JOB
## 12.1 Mở CODE
Nhấn STOP nếu đang có chuyển động, mở EDIT / CODE và chọn Robot đích. Robot đích của CODE quyết định bộ điểm Pxxx và robot thực thi, khác với việc chỉ chọn robot để xem cảnh.
JOB có thể được nhập trực tiếp trong ô Mã điều khiển robot hoặc soạn qua BUFFER. Bản nháp thay đổi sẽ cần CHECK lại; không dùng dấu CHECK OK cũ làm bằng chứng cho nội dung vừa sửa.
## 12.2 Soạn qua BUFFER
1. Chọn dòng làm con trỏ.
2. Nhập lệnh vào ô Lệnh chỉnh sửa, hoặc mở INFORM LIST chọn mẫu.
3. Chọn INSERT để chèn sau dòng đang chọn; MODIFY để thay dòng đang chọn; DELETE để xóa dòng đang chọn.
4. Kiểm tra thông báo BUFFER rồi nhấn ENTER để xác nhận.
5. CANCEL bỏ thao tác buffer chưa xác nhận. ENTER khi chưa chọn thao tác không tự thay nội dung JOB.
INSERT không được chèn sau END (TN tr.14); chọn dòng phía trên END. Khi ô số dòng đang được chọn, phím số gõ số dòng mới; số vượt quá độ dài JOB bắt đầu lại từ chữ số vừa bấm.
Ghi tư thế hiện tại (TN tr.14–15): trong TEACH, chọn cùng robot với CODE, đưa robot tới vị trí cần ghi, nhập lệnh dạng MOVJ P* VJ=20 hoặc MOVL P* V=100 (có trong INFORM LIST), chọn INSERT hoặc MODIFY rồi ENTER. Hệ thống TEACH điểm trống kế tiếp và thay P* bằng mã điểm, ví dụ P003.
Sau khi xác nhận, đọc lại vùng liệt kê mã và nhấn CHECK. Việc gõ trong ô văn bản chính thay đổi bản nháp trực tiếp, không đi qua bước BUFFER.
## 12.3 Nạp, tạo và lưu file
Danh sách Nạp JOB đọc các file .jbi trong robot_programs. JOB mới khởi tạo khung NOP và END. Nhập tên file rồi nhấn Lưu .jbi để ghi vào thư mục này.
Tên hợp lệ bắt đầu bằng chữ hoa; tiếp theo dùng chữ hoa, số, dấu gạch dưới hoặc gạch ngang; phần tên tối đa 32 ký tự, đuôi .jbi. Ví dụ MAIN.jbi, DEMO-IO.jbi, PICK_A1.jbi. Lưu vào tên đã có có thể ghi đè file đó; dùng tên mới để giữ chương trình gốc.
Giới hạn một JOB: tối đa 250 dòng và 12000 ký tự. Một chương trình nạp tối đa 16 JOB. Không dùng đường dẫn thư mục hoặc tên file tùy ý ngoài robot_programs.
## 12.4 DIRECT OPEN
Chọn dòng CALL/JUMP JOB rồi DIRECT OPEN để xem JOB đích; SHIFT + DIRECT OPEN quay lại JOB trước. Chọn dòng MOV Pxxx rồi DIRECT OPEN để xem điểm tương ứng của robot đích.
DIRECT OPEN là thao tác xem/điều hướng. Nếu sửa nội dung JOB đang xem, lưu và CHECK lại chương trình cần chạy. Đừng nhầm nội dung đang mở với JOB đang thực thi; đọc tên JOB và dòng ở khu trạng thái.

# 13. CHECK và chạy JOB
## 13.1 CHECK
Chọn đúng Robot đích, nhập mã rồi nhấn CHECK / Biên dịch. CHECK kiểm tra cú pháp, điểm được tham chiếu, JOB con, nhánh chuyển động và đường đi theo điều kiện mô phỏng hiện có. CHECK không chạy I/O hoặc cộng trừ biến như một lần thực thi.
CHECK liệt kê cùng lúc mọi lỗi cú pháp kèm tên JOB và số dòng (tối đa 20 lỗi), không dừng ở lỗi đầu tiên. Sửa đúng dòng, CHECK lại và chỉ bật Servo/chạy khi trạng thái phù hợp. Điểm chưa TEACH, JOB con không tồn tại hoặc lệnh chưa hỗ trợ phải được xử lý trước.
## 13.2 Chạy trong PLAY
Sau CHECK, chọn PLAY nếu đang TEACH; lưu ý đổi chế độ có thể làm cần CHECK lại. Xác nhận chương trình vẫn CHECK OK, bật SERVO READY, chọn SPEED rồi START. HOLD giữ tiến độ; START tiếp tục. STOP hủy chuyển động; muốn chạy từ đầu cần CHECK lại theo trạng thái hiện tại.
CODE điều khiển một robot được chọn. DOUT không tự tạo bàn giao pin; JOB code không điều khiển băng tải, đồ gá hoặc đổi chủ sở hữu pin. Dùng AUTO để chạy dây chuyền.
## 13.3 TEST START trong TEACH
1. Soạn và CHECK JOB đúng robot.
2. Chuyển TEACH, mở EDIT/CODE để thấy JOB.
3. Bật SERVO READY.
4. Giữ Ctrl tương ứng INTER LOCK và Space tương ứng ENABLE.
5. Đồng thời giữ TEST START.
6. Nhả TEST START, ENABLE hoặc INTER LOCK sẽ HOLD. Giữ đủ các điều kiện lại để tiếp tục.
Tốc độ TEST/FWD/BWD là tốc độ nhỏ hơn giữa tốc độ lập trình và mức tay đang chọn, TCP ≤ 250 mm/s (TN tr.7); không dùng thanh SPEED của PLAY. Đổi mức tay áp dụng từ lệnh MOV kế tiếp.
Nếu robot đã bị jog hoặc đổi tư thế sau CHECK, STOP và CHECK lại. Không dùng TEST START để bỏ qua lỗi CHECK.

# 14. FWD và BWD theo từng chế độ

|Ngữ cảnh|FWD|BWD|
|---|---|---|
|AUTO dây chuyền trong PLAY|Chạy tới khi bất kỳ làn nào xong đoạn hiện tại rồi HOLD|Di chuyển con trỏ xem làn, không chạy ngược|
|JOB CODE trong PLAY|Chạy bước theo logic chương trình|Điều hướng dòng khi chỉnh/xem|
|JOB CODE trong TEACH|Giữ ENABLE và FWD để tới MOV kế tiếp|Giữ ENABLE và BWD để tới MOV trước con trỏ|
|VARIABLE hoặc danh sách|Theo màn hình đang chọn|Có thể chuyển mục trước, không chạy robot|

## 14.1 Chạy tới điểm MOV
Trong CODE đã CHECK, chuyển TEACH và mở editor. Chọn dòng/con trỏ mong muốn, bật READY, giữ ENABLE rồi giữ FWD hoặc BWD. Nhả phím hoặc ENABLE sẽ HOLD; giữ lại cùng thao tác để tiếp tục đoạn đang giữ.
Mặc định chạy tới điểm MOV bỏ qua tác động I/O. INTER LOCK + FWD cho thực thi các dòng dữ liệu trước điểm theo logic đã hỗ trợ. Đọc kỹ đầu ra trước khi dùng tổ hợp này, dù hiện tại chỉ là I/O mô phỏng.
## 14.2 BWD không phải đảo ngược toàn chương trình
BWD chọn một đích MOV trước con trỏ và tạo chuyển động hợp lệ tới đích đó. Nó không đảo lại các lệnh DOUT, không hoàn tác SET/ADD và không đảo ngược bàn giao pin hay dây chuyền AUTO. Đường tới đích vẫn phải qua kiểm tra hình học.
Nếu có lỗi va chạm hoặc mất CHECK, STOP, xử lý tư thế/điểm và CHECK lại. Không đổi robot đích trong lúc còn chuyển động hoặc HOLD.

# 15. Danh mục lệnh INFORM-like
Tập lệnh dưới đây dành cho mô phỏng EDU-6R. Không coi file .jbi này là chương trình có thể nạp trực tiếp vào bộ điều khiển Yaskawa thật.

|Lệnh hoặc mẫu|Ý nghĩa và lưu ý|
|---|---|
|NOP / END|Không thao tác / kết thúc JOB|
|MOVJ P000 VJ=20|Tới điểm đã dạy bằng chuyển động khớp; VJ theo phần trăm danh định|
|MOVL P001 V=30|MOVL tới điểm, V tính mm/s (1–1000)|
|MOVJ HOME VJ=20|Phần mở rộng: tới q=0 sau kiểm tra đường|
|MOVJ J=10,0,0,0,0,0 VJ=20|Phần mở rộng: đích sáu góc bằng độ|
|TIMER T=1|Chờ một giây; hiển thị loại TIMER, SPEED không rút ngắn|
|DOUT OT#(1) ON / OFF|Đặt đầu ra mô phỏng|
|WAIT IN#(1)=ON T=10|Chờ input hoặc timeout rồi HOLD|
|PULSE OT#(1) T=0.2|Bật xung trong thời lượng chỉ định|
|DIN I000 IN#(1)|Đọc input vào biến 0/1|
|SET I000 1 / ADD I000 1|Gán / cộng số hoặc biến|
|SUB, MUL, DIV, AND, OR|Phép toán nguyên/bit theo bộ thông dịch|
|INC I000 / DEC I000 / CLEAR I000|Tăng 1 / giảm 1 / đặt 0|
|CALL JOB:SUB_A / RET|Gọi JOB con / quay về nơi gọi|
|JUMP *LOOP / *LOOP|Nhảy tới nhãn / khai báo nhãn|
|JUMP *LOOP IF I000<3|Nhảy có điều kiện|
|IF I000=1 THEN ... ELSEIF ... ELSE ... ENDIF|Chọn nhánh theo giá trị sống|
|PAUSE|Tạm giữ để người dùng tiếp tục|

Comment bắt đầu bằng dấu nháy đơn '. Có thể dùng điều kiện IN#(1)=ON/OFF hoặc so sánh I/B với số/biến. Biến và I/O được đánh giá khi chạy, không chỉ tại CHECK.
MOVJ/MOVL dùng dừng chính xác; PL=0 được chấp nhận. MOVC, MOVS, PL khác 0, UNTIL và các biến D/R/P chưa hỗ trợ. CHECK phải báo lỗi cho cú pháp chưa hỗ trợ; đừng thêm lệnh với kỳ vọng nó sẽ được bỏ qua.
VJ của MOVJ trong khoảng 1–100 (% tốc độ khớp datasheet). V của MOVL nhận 1–1000 mm/s (movl_max_mm_s trong config\robot.json); V lớn hơn bị CHECK báo lỗi rõ. Tốc độ thực thi còn bị giới hạn bởi tốc độ/gia tốc khớp; nhập V cao không bắt buộc robot đạt mức đó. TIMER/PULSE và timeout có phạm vi được kiểm tra tại backend.

# 16. Bài thực hành JOB
## 16.1 Thực hành I/O không di chuyển
Tạo DEMO-IO.jbi, chọn một robot và nhập:
```text
NOP
SET I000 0
DIN I000 IN#(1)
IF I000=1 THEN
  DOUT OT#(1) ON
ELSE
  DOUT OT#(1) OFF
ENDIF
PULSE OT#(2) T=0.2
END
```
CHECK, bật READY và START. Thay IN#(1) trước khi chạy để so sánh hai nhánh. Đọc I000 và OT#(1); OT#(2) chỉ bật trong thời gian xung. Với R1 chương trình không tác động thiết bị; với R2/R3, OT#(1) đóng/mở kẹp (không có pin dưới kẹp thì kẹp đóng rỗng).
## 16.2 Thực hành WAIT
```text
NOP
WAIT IN#(1)=ON T=10
DOUT OT#(1) ON
END
```
Khi chạy, nếu IN#(1) OFF thì chương trình chờ. Mở IN/OUT, bật IN#(1), quan sát chương trình tiếp tục. Nếu timeout, chương trình HOLD; điều chỉnh input rồi START theo thông báo. SPEED không làm timeout mười giây thành năm giây.
## 16.3 Thực hành CALL và vòng lặp
Lưu SUB_A.jbi trước:
```text
ADD I000 1
RET
END
```
Sau đó tạo DEMO-CALL.jbi:
```text
SET I000 0
*LOOP
CALL JOB:SUB_A
JUMP *LOOP IF I000<3
END
```
CHECK chương trình chính và chạy. Kết quả mong đợi I000 bằng 3. Dùng DIRECT OPEN tại dòng CALL để xem chương trình con, SHIFT + DIRECT OPEN để quay lại. Không tạo CALL đệ quy hoặc vòng gọi lẫn nhau.
## 16.4 Thực hành chuyển động bằng điểm của chính bạn
Dạy hai điểm gần nhau trong vùng trống trên cùng robot, ghi rõ mã điểm được cấp. Trong JOB dùng MOVJ Pxxx VJ=10 tới điểm đầu rồi MOVL Pyyy V=20 tới điểm sau, kết thúc END. Thay Pxxx/Pyyy bằng mã thực tế; không nhập nguyên ký hiệu placeholder.
CHECK từ tư thế hiện tại, chạy thử bằng READY + ENABLE + FWD/BWD trước khi chạy PLAY. Ví dụ chuyển động phụ thuộc điểm đã dạy; không có một bộ góc cố định an toàn cho mọi bố trí trạm.

## 16.5 Thực hành JOB cho R3 gắp pin từ băng tải
Dạy cho R3 năm điểm theo bảng 8.7: P000 trên điểm dừng, P001 gắp ở điểm dừng, P002 điểm chờ S3, P003 trên đồ gá, P004 đặt lên đồ gá (cùng TOOL 01). Mở CODE, chọn Robot đích R3, nhập (thay mã điểm bằng mã thực tế):
```text
NOP
WAIT IN#(1)=ON T=20
MOVJ P000 VJ=20
MOVL P001 V=100
DOUT OT#(1) ON
TIMER T=0.20
MOVL P000 V=100
MOVJ P002 VJ=20
MOVJ P003 VJ=20
MOVL P004 V=100
DOUT OT#(1) OFF
TIMER T=0.20
MOVL P003 V=100
MOVJ P002 VJ=20
END
```
Bỏ điểm chờ P002 thì CHECK báo va chạm: đi MOVJ thẳng từ băng tải sang đồ gá, má kẹp R3 quét qua dầm xi lanh Y của đồ gá.
Bật START băng tải trên bảng MACHINE CONTROLLER (đồ gá phải mở và trống), CHECK JOB rồi chạy bằng FWD trong TEACH hoặc START trong PLAY. Cấu trúc giống bài 4.1.2 ở All_TN-Robot.pdf tr.26: chờ IN#1, tới điểm chuẩn bị, xuống gắp, bật đầu tay, nhấc lên, tới điểm đặt, tắt đầu tay. Nếu điểm dạy lệch quá dung sai ở phần 8.5, R3 kẹp hụt và IN#6 OFF; nếu thả sai chỗ, JOB HOLD với W05.

# 17. VARIABLE và IN/OUT
## 17.1 Biến
VARIABLE cho chọn Integer I000–I007 hoặc Byte B000–B031. Integer trong khoảng −999999999 đến 999999999; Byte trong khoảng 0–255. Chọn biến, nhập giá trị và ENTER để ghi.
Mũi tên lên/xuống chọn biến, PAGE sang nhóm, SELECT/AREA đưa focus vào ô. DELETE đưa giá trị nháp về 0; ENTER/MODIFY mới ghi. CANCEL nạp lại giá trị hiện tại của biến. Khi JOB đang chạy, các thao tác ghi từ bảng biến có thể bị khóa.
Biến thuộc phiên Python. F5 mở phiên mới; không coi giá trị đang thấy là dữ liệu đã lưu xuống file JOB. Đặt SET/CLEAR ở đầu JOB nếu bài thực hành cần trạng thái ban đầu xác định.
## 17.2 I/O
IN#(1–8) là input mô phỏng, OT#(1–8) là output mô phỏng. R1, R2, R3 mỗi robot có một bộ I/O riêng; trang IN/OUT hiện bộ của robot đang dạy (TEACH) hoặc robot của JOB (CODE). Ở AUTO dây chuyền, IN#1–8 do thiết bị dây chuyền điều khiển theo bảng phần 6.3. Ở TEACH/CODE, tín hiệu dây chuyền được chép vào IN# mỗi khi đổi; bấm tay có tác dụng tới lần đổi kế tiếp. OT#1 của R2/R3 đóng/mở kẹp (phần 8.5). Nhấn IN để giả lập cảm biến cho WAIT hoặc DIN. Input có thể thay đổi khi JOB đang WAIT. Output bị khóa thao tác tay khi chương trình chạy; HOLD/dừng trước khi can thiệp theo giao diện.
DOUT với biến cần giá trị 0 hoặc 1 khi dùng như tín hiệu. Giá trị khác hoặc phép toán tràn phải được xử lý; không giả định hệ thống sẽ tự cắt giá trị đúng ý người viết.
PULSE giữ thời lượng theo tiến trình chương trình. HOLD tạm dừng tiến trình xung, STOP dập output xung đang hoạt động theo bộ thông dịch. DOUT ON thông thường là trạng thái chương trình; quan sát và đặt OFF rõ ràng khi bài yêu cầu.
I/O không nối PLC, không xác nhận lực siết và không thay cho cảm biến thật. Riêng OT#1 của R2/R3 có tác dụng thật trong mô phỏng: đóng/mở kẹp và chuyển pin theo dung sai phần 8.5.

# 18. Tra cứu toàn bộ nhóm phím

|Phím|Cách sử dụng|
|---|---|
|MAIN MENU|Về màn hình thao tác chính|
|AREA|Chuyển vùng nhập ở CODE; cuộn vùng ở màn hình khác|
|PAGE / SHIFT + PAGE|Đổi trang/dòng theo màn hình; CODE tiến/lùi khoảng 10 dòng|
|Mũi tên|Chọn dòng/mục; trái/phải dịch con trỏ ở ô đang chọn|
|SELECT|Chọn dòng, nạp lệnh vào buffer hoặc focus ô|
|CANCEL|Bỏ buffer/chỉnh nháp theo màn hình; không hủy toàn bộ JOB đã lưu|
|DIRECT OPEN|Xem JOB hoặc điểm tại dòng đang chọn|
|SHIFT + DIRECT OPEN|Quay lại JOB trước|
|INFORM LIST|Mở danh mục mẫu lệnh cho buffer|
|INSERT / MODIFY / DELETE|Chọn thao tác trên dòng, sau đó ENTER|
|ENTER|Xác nhận thao tác buffer hoặc ghi biến theo màn hình|
|INTER LOCK / Ctrl|Phím bổ trợ, dùng cùng TEST START hoặc FWD theo quy tắc|
|ENABLE / Space|Giữ để cho phép chuyển động TEACH|
|FAST / SLOW|Đổi mức INCH → LOW → MED → HIGH (TN tr.6)|
|HIGH SPEED / Shift|Yêu cầu cấp cao trong thời gian giữ|
|COORD|Luân chuyển JOINT, BASE, TOOL, USER|
|Trục ±|Jog trục ứng với hệ tọa độ đang chọn|
|POSITION|Mở màn hình robot/tọa độ|
|HOME|Yêu cầu về Work Home sau kiểm tra điều kiện|
|TEST START|Giữ để chạy thử khi có READY, ENABLE và INTER LOCK|
|FWD / BWD|Theo phần 14, phụ thuộc AUTO/CODE và PLAY/TEACH|
|INSERT sau END|Bị chặn, có thông báo|
|Bàn phím số, dấu chấm và dấu trừ|Nhập vào trường đang chọn; không tự chạy lệnh|
|STOP / RESET|Theo phần 5; RESET không đưa cảnh về ban đầu|

Một phím có thể bị vô hiệu hóa khi sai chế độ, chưa READY/ENABLE, JOB chưa CHECK, đang chuyển động, đang HOLD, REMOTE hoặc mất Python. Đọc thông báo trước khi thay đổi nhiều thiết lập cùng lúc.

# 19. Xử lý sự cố

|Hiện tượng|Kiểm tra và cách xử lý|
|---|---|
|Trang không mở hoặc ERR_CONNECTION_REFUSED|Mở CHAY_WEBSITE.cmd; dùng đúng cổng in trong cửa sổ; giữ Python đang chạy|
|Python chưa kết nối|Không dùng file://; chọn Kết nối lại Python, kiểm tra máy chủ đúng thư mục/phiên bản|
|START bị khóa|Kiểm tra PLAY, Servo ON, không E-STOP/ALARM, đúng chương trình và CHECK hợp lệ|
|CHECK xong nhưng START không chạy|CHECK tắt Servo; nhấn SERVO READY rồi START|
|Jog không chạy|TEACH, đúng robot, READY và giữ ENABLE; STOP nếu đang HOLD JOB|
|Nhả ENABLE rồi robot không chạy tiếp|READY có thể còn nhưng Servo OFF; giữ ENABLE lại theo thao tác, không tự động resume phần thủ công đã hủy|
|SPEED 100% vẫn giảm tốc|Đang chạm giới hạn khớp/TCP, đang chờ token liên động hoặc thời gian thiết bị; xem phần 6–7|
|Một làn ghi CHỜ trong SEQUENCE MONITOR|Bình thường khi làn khác chưa phát tín hiệu; nếu chờ mãi, xem cảnh báo W01–W04|
|R2 đứng ở hành lang, W03|Thùng đầy; đổi thùng hoặc bật Tự đổi thùng|
|HOLD với W02|Lực siết NG mô phỏng; START để siết lại bu lông đó|
|START báo dừng bảo vệ|Đóng cửa, giải phóng màn sáng, XÁC NHẬN AN TOÀN|
|CHECK lâu|Lần đầu sau đổi mã/cấu hình phải thẩm định lại (vài phút); chạy tools\validate_battery_line.py để lưu sẵn|
|Đổi SPEED chưa thấy nhanh ngay|Bộ chuyển tiếp cần thời gian; giá trị slider là mức đặt|
|HOME/MOVL báo va chạm|Đích hoặc đường đi chạm vật; dùng các điểm trung gian tránh vật sau khi kiểm tra|
|MOVL đổi nhánh hoặc sai FORM|Kiểm tra TOOL/FORM; thêm điểm trung gian hoặc dùng MOVJ phù hợp|
|JOB báo thiếu Pxxx|Chọn đúng robot; TEACH điểm đó; CHECK lại|
|CALL không tìm thấy JOB|Lưu JOB con đúng tên chữ hoa và .jbi trong robot_programs|
|WAIT không kết thúc|Xem IN# và điều kiện thực; bật input cần thiết; xử lý HOLD do timeout|
|Sửa dòng nhưng mã chưa đổi|Chọn INSERT/MODIFY/DELETE và nhấn ENTER; kiểm tra buffer|
|Điểm mất sau đổi cổng/trình duyệt|Kiểm tra origin/profile/DH; dữ liệu điểm thuộc trình duyệt|
|Pin còn ở kẹp sau RESET|RESET không hoàn tác phôi; dùng Khôi phục cảnh nếu muốn tạo lại kịch bản|
|Chạy sau TEACH hoặc STOP|STOP, PLAY, DATA, Khôi phục cảnh, CHECK, READY, START|

## 19.1 Khi có ALARM va chạm
Nhấn dừng phù hợp, đọc tên bộ phận/vật cản, ghi lại robot và công đoạn. RESET nhả chốt theo điều kiện. Không tự bật Servo hoặc tiếp tục vào cùng đường lỗi. Với thử nghiệm AUTO chuẩn, khôi phục cảnh và CHECK lại; với JOB tự dạy, sửa điểm/đường rồi CHECK.
Nếu lỗi lặp lại trên đường chuẩn mà không thay cấu hình, giữ nguyên thông báo và cấu hình để phân tích. Không xóa pin, tắt va chạm hoặc sửa DH chỉ để làm phép chạy qua.
## 19.2 Khi báo phiên không tồn tại
Tải lại trang để tạo phiên mới. Trước F5, lưu JOB nháp nếu có thể. Mỗi tab có phiên vận hành riêng; hai tab không phải hai màn hình điều khiển cùng một trạm vật lý.

# 20. REMOTE và API mô phỏng
Phần này dành cho người tích hợp, không cần cho thao tác thông thường. Máy chủ mặc định chỉ nghe tại 127.0.0.1. REMOTE là điều khiển phần mềm cục bộ, không kết nối robot hay PLC thật.

|Đường dẫn|Công dụng|
|---|---|
|GET /api/health|Đọc app_id, version và định danh thư mục chạy|
|GET /api/programs|Đọc JOB trong robot_programs|
|POST /api/session với {}|Tạo phiên mới; nhận session và state|
|POST /api/state với {}|Đọc trạng thái phiên, cần X-Session-ID|
|POST /api/control|Lệnh giao diện cho phiên, cần X-Session-ID|
|POST /api/tick|Tiến mô phỏng theo thời gian, cần X-Session-ID|
|POST /api/remote|Lệnh ngoài khi phiên đã chọn REMOTE|

Lệnh REMOTE hỗ trợ servo với enabled, swap_start, hold, stop, reset và estop. Qua /api/control còn có lệnh dây chuyền: line_next_quality (pass/fail), safety_input (name door/curtain, value boolean), safety_reset, bin_exchange, torque_ng, line_option (auto_bin). Ví dụ phần JSON của yêu cầu dừng: {"command":"hold"}. Header X-Session-ID phải thuộc phiên cần điều khiển.
Tạo một phiên mới bằng API không điều khiển phiên đã mở trên tab khác. Tích hợp phải quản lý đúng session và vòng tick; trạng thái mô phỏng không tự chạy như một bộ điều khiển vật lý độc lập khi không có tick.
Không dùng API để bỏ liên động. Backend vẫn kiểm tra chế độ, Servo, chốt lỗi và dữ liệu. Khi hết phiên hoặc sai session, tạo phiên/đồng bộ lại theo thiết kế tích hợp.

# 21. Lưu dữ liệu, cập nhật và bảo trì project
## 21.1 Những gì nằm ở đâu?

|Dữ liệu|Vị trí và cách bảo quản|
|---|---|
|JOB đã lưu|robot_programs\*.jbi trên đĩa; sao lưu trước khi ghi đè|
|Điểm dạy Pxxx|Bộ nhớ trình duyệt theo cấu hình DH; cần bảo quản riêng|
|DH và giới hạn khớp|config\robot.json; thay đổi ảnh hưởng IK và điểm|
|Lịch dây chuyền đã thẩm định|config\battery_line_routes.json; gắn với mã nguồn, DH, giới hạn tốc độ và battery_line.json|
|Thông số thiết bị|config\battery_line.json|
|Mã backend|robotics\core, robotics\cell, robotics\pendant, robotics\inform|
|Mã giao diện và build|frontend\src và frontend\dist|
|Tài liệu hiện hành|README.md, docs\TEACH-PENDANT.md và file Word này|

## 21.2 Cập nhật source và build
Trước khi sửa, sao lưu source, config, JOB và điểm dạy cần giữ. Sau sửa Python, chạy kiểm thử rồi khởi động lại đúng máy chủ. Sau sửa React, chạy npm test và npm run build trong frontend. Bản CHAY_WEBSITE dùng dist, không tự đọc trực tiếp src.
Nếu mã nguồn, DH, giới hạn hoặc thông số thiết bị đổi, chạy python -B tools\validate_battery_line.py: CHECK đầy đủ va chạm, chạy 4 sản phẩm liên tục cho 4/6/8 bu lông rồi mới lưu lịch. Không tự đổi chữ ký trong JSON để ép công nhận đường chưa kiểm tra.
## 21.3 Lệnh kiểm tra cho người bảo trì
```text
python -B -m unittest discover -s tests -v
python -B tools\validate_battery_line.py
python tools\smoke_battery_line_http.py
cd frontend
npm test
npm run build
```
Kiểm thử tự động chứng minh các ca phần mềm đã chạy, không thay việc quan sát hình ảnh. Sau thay đổi lớn, kiểm tra UI ở zoom 100%, chữ/nút dừng, một chu kỳ đầy đủ, HOLD/resume, TEACH, điểm sau F5 và CODE.
Bản Word v4.3 được dựng từ chính file này bằng python tools\build_detailed_manual.py (docs\Huong_dan_chi_tiet_he_thong_Robot_thay_pin_v4.3.docx). Sửa nội dung ở file Markdown rồi dựng lại; các bản Word cũ giữ làm tài liệu lịch sử.

# 22. Bài kiểm tra cuối buổi và giới hạn
## 22.1 Một buổi thực hành đầy đủ
1. Mở project đúng thư mục và ghi lại cổng đang chạy.
2. Chạy AUTO vài sản phẩm; đọc takt; thử HOLD rồi START khi R2 đang giữ pin; thử mở cửa an toàn, đổi thùng và lực siết NG.
3. Khôi phục cảnh và kiểm tra cấu hình bu lông khác nếu cần.
4. Vào TEACH, jog R1, R2, R3 độc lập bằng LOW/INCH; dùng R3 gắp một pin từ băng tải đặt lên đồ gá theo phần 8.7.
5. Dạy điểm riêng hai robot, kiểm tra TOOL/FORM và gọi lại điểm.
6. Lưu một JOB mới; CHECK; thử FWD/BWD và TEST START.
7. Chạy bài WAIT/DIN/PULSE để phân biệt dữ liệu phiên với file JOB.
8. Lưu JOB, ghi lại điểm cần giữ, STOP rồi kết thúc máy chủ của buổi làm việc.
## 22.2 Phân biệt các loại bằng chứng
Thông báo CHECK OK là kết quả kiểm tra chương trình/đường đi trong mô hình. Chu kỳ Python đạt là kiểm chứng logic và hình học theo vùng va chạm phần mềm. Quan sát browser cho thấy hình ảnh và thao tác thực tế ở phiên đó. Các bằng chứng này không chứng minh lực siết, độ bền bộ kẹp hoặc an toàn điện của một trạm thật.
## 22.3 Giới hạn cần nhớ
Chưa có mô phỏng tải trọng/lực, mô-men siết thật, PLC/mạch an toàn thật, hiệu chuẩn xung robot thật, toàn bộ INFORM hoặc blending PL khác 0. Kết quả kiểm tra lực siết và cảm biến kiểm tra là đầu vào mô phỏng do người dùng chọn. Đường nối các mẫu IK đã chuyển sang spline C2 được kiểm tra va chạm; chưa có blending qua đích MOV/PL khác 0. Va chạm được kiểm tra bằng hình học xấp xỉ của mô hình. Thời gian chạy thật trên máy còn phụ thuộc chi phí xử lý và tần suất cập nhật.
Tài liệu này mô tả các thao tác và quy tắc đã đối chiếu mã bản 4.3.0. Bản cũ (v3.5, trạm xe/bàn nâng) lưu tại docs\archive.
## 22.4 Nguồn đối chiếu trong project
Tên nút và luồng thao tác: Factory.jsx, ManualTeach.jsx, RobotCode.jsx, PendantData.jsx và CoordinatePanel.jsx. Logic: robotics\pendant\pendant.py, robotics\inform\jobs.py, robotics\core\simulation.py, robotics\cell\battery_line.py, line_schedule.py, line_devices.py và concurrency.py. Tốc độ: robotics\core\limits.py và timing.py. Hình học: robotics\cell\line_devices.py và collision.py. Giao diện dây chuyền: LinePanel.jsx và BatteryLineScene.jsx.
Tài liệu thực hành All_TN-Robot.pdf, huong_dan_thi_nghiem_robot.pdf và MotoLab là nguồn tham khảo thuật ngữ/chức năng. Hành vi vận hành trong file này được xác định theo phần mềm EDU-6R hiện tại, không tự nhận đồng nhất hoàn toàn với thiết bị trong tài liệu tham khảo.
