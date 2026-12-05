# Hướng dẫn hệ thống EDU-6R v3.5.0

Cập nhật 04/12/2026.

# 1. Đọc trước khi sử dụng
Hệ thống EDU-6R mô phỏng một trạm thay bộ pin xe điện. R1 tháo và lắp bu lông liên kết pin với xe; bàn nâng đỡ, hạ và nâng pin; R2 chuyển pin giữa bàn nâng và giá chứa. Người vận hành có thể chạy toàn trạm, điều khiển từng robot trong TEACH hoặc viết JOB cho một robot.
Tài liệu áp dụng cho bản 3.5.0 ngày 04/12/2026 trong thư mục C:\Users\MinhThuan\Downloads\BTL Robot. Khi giao diện hoặc hành vi khác với tài liệu, kiểm tra đúng thư mục và khởi động lại Python trước khi thao tác tiếp.
Mô hình là EDU-6R phục vụ học tập, không phải CAD hoặc bộ điều khiển MotoMINI đã hiệu chuẩn. Các trạng thái xe, cách ly điện, pin và bu lông là trạng thái mô phỏng. Hệ thống chưa tính tải trọng, lực kẹp, mô-men siết hoặc điện cao áp.
## 1.1 Chọn đúng quy trình
|Bạn muốn làm gì?|Đọc phần nào?|Điểm bắt đầu|
|Chạy một lần thay pin hoàn chỉnh|Phần 3, 5 và 6|PLAY, DATA, CHECK|
|Di chuyển R1 hoặc R2 bằng tay|Phần 8–10|TEACH, chọn robot, READY, ENABLE|
|Lưu và gọi lại điểm dạy|Phần 11|TEACH, bảng điểm|
|Viết và chạy JOB riêng|Phần 12–16|EDIT / CODE|
|Hiểu SPEED và lý do robot giảm tốc|Phần 7|Thanh SPEED và loại chuyển động|
|Khắc phục lỗi hoặc mất kết nối|Phần 19|Thông báo trên LCD và cửa sổ Python|
Đọc các quy tắc HOLD, STOP, E-STOP và RESET trước khi chạy. Các phím dừng trong mô phỏng không thay thế thiết bị an toàn của robot thật.
## 1.2 Thuật ngữ
|Thuật ngữ|Ý nghĩa trong hệ thống|
|Joint, J1–J6 hoặc S/L/U/R/B/T|Sáu góc khớp robot, hiển thị bằng độ|
|TCP|Điểm làm việc của dụng cụ đang chọn|
|FK|Tính vị trí và hướng từ góc khớp; Python là nguồn tính toán|
|IK|Tìm góc khớp từ vị trí và hướng TCP mong muốn|
|MOVJ|Nội suy trong không gian khớp; TCP không bắt buộc đi thẳng|
|MOVL|Đường TCP được lấy mẫu theo chuyển động thẳng rồi giải IK|
|CHECK|Kiểm tra chương trình hoặc đường đi trước khi chạy|
|JOB|Chương trình văn bản dùng tập lệnh INFORM-like giới hạn|
|FORM|Nhánh tư thế tay robot: FRONT/BACK, UP/DOWN, FLIP/NOFLIP|

# 2. Chuẩn bị và khởi động
## 2.1 Điều kiện trên máy
Giữ nguyên cấu trúc thư mục project. Bản sử dụng thông thường cần Python 3.11 trở lên và trình duyệt hỗ trợ WebGL như Chrome hoặc Edge. Frontend đã build nằm trong frontend\dist; không cần chạy npm mỗi lần sử dụng.
Các thành phần quan trọng: app.py là máy chủ; tools\launch.py là bộ khởi chạy; config\robot.json chứa DH; config\cell_routes.json chứa đường chuẩn; robot_programs chứa JOB; docs chứa hướng dẫn; frontend\src chứa mã giao diện.
## 2.2 Mở website theo cách thông thường
1. Mở thư mục C:\Users\MinhThuan\Downloads\BTL Robot.
2. Nhấp đúp CHAY_WEBSITE.cmd.
3. Giữ cửa sổ Python đang mở trong suốt buổi sử dụng.
4. Chờ trình duyệt mở địa chỉ HTTP được in trong cửa sổ. Cổng mặc định là 8765.
5. Nếu cổng 8765 đã bị ứng dụng khác sử dụng, bộ khởi chạy có thể chọn cổng khác trong khoảng 8765–8784. Dùng đúng địa chỉ nó thông báo.
6. Chờ cảnh 3D và trạng thái từ Python xuất hiện. Không mở trực tiếp frontend\dist\index.html bằng file://.
Phiên mới mặc định PLAY, Servo ON và chờ lệnh. Robot chưa tự chạy. Sau CHECK, hệ thống tắt Servo; muốn chạy phải bật SERVO READY lại.
## 2.3 Khởi chạy bằng lệnh
```text
cd "C:\Users\MinhThuan\Downloads\BTL Robot"
python tools\launch.py
```
Để chỉ mở máy chủ mà không tự mở trình duyệt, dùng python tools\launch.py --no-browser. Để chọn cổng cụ thể, dùng python app.py --port 8765, rồi tự mở địa chỉ tương ứng.
## 2.4 Khi nào cần tải lại hoặc khởi động lại?
Sau thay đổi mã Python, đóng đúng cửa sổ máy chủ của project rồi chạy lại CHAY_WEBSITE.cmd. Sau thay đổi giao diện, cần build lại frontend và tải lại trang. F5 tạo phiên mô phỏng mới, không tiếp tục chuyển động của phiên cũ.
Điểm TEACH có thể được phục hồi từ bộ nhớ trình duyệt. JOB đã lưu thành file .jbi nằm trên đĩa. Bản nháp chưa lưu, thanh ghi I/B và I/O của phiên không nên được coi là dữ liệu đã sao lưu.

# 3. Chạy nhanh một chu kỳ thay pin
Thực hiện tuần tự dưới đây khi mới mở website. Khi đang có JOB HOLD, nhấn STOP trước khi chuyển sang kịch bản mới.
1. Chọn PLAY.
2. Mở SETUP và chọn 4, 6 hoặc 8 bu lông khi trạm ở trạng thái cho phép cấu hình.
3. Mở DATA. Nếu đã thao tác TEACH hoặc đã chạy một chu kỳ, nhấn Khôi phục cảnh mô phỏng để đưa robot và phôi về đầu kịch bản. Thao tác này giữ điểm dạy và tắt Servo.
4. Nhấn CHECK IK + VA CHẠM. Chờ hoàn tất; không nhấn START trong lúc CHECK.
5. Nếu CHECK lỗi, đọc thông báo và xử lý theo phần 19. Không bỏ kiểm tra va chạm để ép chạy.
6. Sau CHECK đạt, nhấn SERVO READY để bật Servo.
7. Chọn SPEED thấp để quan sát lần đầu; sau đó tăng theo nhu cầu. SPEED có chuyển tiếp êm, không đổi tức thời.
8. Nhấn START. Theo dõi công đoạn trên JOB, robot đang làm việc, vị trí PACK-OLD/PACK-NEW và bàn nâng.
9. Muốn quan sát một tình huống, nhấn HOLD. Nhấn START để tiếp tục từ trạng thái đang giữ.
10. Chờ công đoạn Hoàn tất. Pin cũ phải ở giá pin cũ; pin mới phải ở xe; R2 không giữ pin; bàn nâng rút xuống; các bu lông đã được lắp.
11. Để chạy lần nữa: STOP, PLAY, DATA, Khôi phục cảnh mô phỏng, CHECK, SERVO READY, START.
CHECK giữ nguyên tư thế hiện tại và kiểm tra đường đi; CHECK không phải nút đưa robot hay pin về đầu kịch bản. Khôi phục cảnh là thao tác riêng có thay đổi tư thế/phôi.
Kết quả quan sát mong đợi là sự phối hợp lần lượt giữa R1, bàn nâng và R2. Chọn robot để xem không làm robot đó tự chuyển động.

# 4. Nhận diện giao diện
## 4.1 Cảnh và số đọc
Vùng 3D thể hiện xe, hai robot, bàn nâng và giá pin. Dùng kéo chuột để xoay, cuộn để thu/phóng. Mở DISPLAY để chọn góc Phối cảnh, Mặt trước, Từ trên hoặc Cận robot.
Chọn R1/R2 để đọc đúng robot. Bảng FK READOUT hiển thị TCP và sáu góc khớp. Bộ chọn ROBOT / BASE và WORLD chỉ thay hệ tọa độ hiển thị, không phát lệnh di chuyển.
PACK-OLD là pin cũ; PACK-NEW là pin mới. Dòng trạng thái cho biết pin ở xe, bàn nâng, R2 hoặc giá. BÀN NÂNG là phần trăm hành trình mô phỏng, không phải chiều cao đo bằng cảm biến thật.
## 4.2 Các vùng Teach Pendant
|Vùng|Nội dung|Cách dùng|
|Cụm điều khiển phía trên|REMOTE, PLAY, TEACH, START, HOLD, STOP, E-STOP|Chọn chế độ và quản lý chuyển động|
|Thanh SPEED|Mức đặt 10–100% cho PLAY|Đổi tốc độ khi chạy có chuyển tiếp|
|LCD|Trạng thái, menu, JOB, CODE, dữ liệu và lỗi|Cuộn bên trong để đọc nội dung|
|Bàn phím dưới LCD|READY, ENABLE, trục ±, chỉnh JOB, số và các phím phụ|Dùng theo chế độ đang chọn|
|Thông báo|Lỗi nghiệp vụ, va chạm, Servo và hướng dẫn|Đọc trước khi thử lại lệnh|
Thả nổi cho phép di chuyển khung tay dạy; kéo ở thanh tiêu đề. Ghim trả khung về bố cục chính. Khi cuộn trong tay dạy, cụm điều khiển trên được giữ để thuận tiện dừng.
## 4.3 Menu chính
|Menu hoặc nhãn|Vai trò|
|JOB|Theo dõi 12 công đoạn AUTO hoặc nội dung JOB code|
|VARIABLE|Xem và sửa I000–I007, B000–B031|
|IN/OUT|Mô phỏng tám đầu vào và tám đầu ra|
|ROBOT / POSITION|Chọn R1/R2, xem tọa độ, chọn TOOL, vào TEACH|
|SETUP|Cấu hình số bu lông và xem DH|
|DISPLAY|Góc nhìn, lưới, TCP/vệt, trục DH, nhãn, vỏ xe, vùng va chạm|
|UTILITY|Hướng dẫn bắt đầu, tài liệu tham khảo, kết nối lại, giao diện sáng/tối|
|EDIT / CODE|Soạn, CHECK, lưu và chạy JOB riêng|
|DATA|Chuẩn bị trạm, CHECK IK + VA CHẠM, khôi phục cảnh|

# 5. PLAY, TEACH, REMOTE và các phím dừng
## 5.1 Chọn chế độ
PLAY dành cho chạy tự động toàn trạm hoặc JOB code. TEACH dành cho jog, dạy điểm và thử chuyển động có ENABLE. REMOTE khóa lệnh di chuyển tại tay dạy và cho phép bộ điều khiển ngoài gửi lệnh qua API của phiên.
Đổi TEACH/PLAY/REMOTE dừng JOB, tắt Servo và không tự chạy lại. Đừng dùng đổi chế độ như cách tiếp tục một JOB đang HOLD; muốn tiếp tục đúng tiến độ hãy giữ chế độ và dùng START theo điều kiện của chế độ đó.
## 5.2 Phân biệt các lệnh
|Lệnh|Tác dụng|Muốn chạy tiếp|
|START|Bắt đầu hoặc tiếp tục chương trình hợp lệ|Cần đúng chế độ, Servo ON và CHECK khi được yêu cầu|
|HOLD|Giữ tư thế và tiến độ; giữ trạng thái phôi|START tiếp tục phần còn lại|
|STOP|Hủy chuyển động đang xếp; giữ trạng thái vật đang có|Chuẩn bị/CHECK lại trước khi chạy từ đầu|
|E-STOP|Dừng và chốt dừng khẩn; Servo OFF cả hai robot|RESET, xử lý trạng thái, bật READY và chuẩn bị lại|
|RESET|Nhả chốt lỗi/dừng khẩn theo điều kiện|Không tự bật Servo, không tự về Home hoặc đưa pin về đầu|
|Khôi phục cảnh mô phỏng|Tái tạo đầu kịch bản và tắt Servo|CHECK, READY, START|
HOLD, STOP, E-STOP và nhả ENABLE ưu tiên dừng theo quy tắc vận hành. Không hiểu tính liên tục của quỹ đạo thông thường thành cam kết phanh êm cho các lệnh dừng này.
## 5.3 SERVO READY và ENABLE
Trong PLAY, SERVO READY bật Servo để chuẩn bị chạy. Trong TEACH cần READY và giữ ENABLE; nhả ENABLE sẽ dừng chuyển động thủ công và tắt Servo, nhưng trạng thái READY có thể vẫn được giữ cho lần nhấn kế tiếp.
Space là phím tắt ENABLE. Khi con trỏ đang nằm trong ô văn bản, Space có thể được xử lý như nhập liệu. Đưa focus ra khỏi editor trước khi dùng phím tắt điều khiển.

# 6. Mười hai công đoạn AUTO
|Bước|Công đoạn|Điều cần quan sát|
|1|Kiểm tra điều kiện|Xác nhận điều kiện kịch bản mô phỏng|
|2|Đỡ pin cũ|Bàn nâng đi lên đỡ pin trước khi tháo bu lông|
|3|R1 tháo bu lông|Đầu vặn tiếp cận, thao tác và rút khỏi từng vị trí|
|4|Hạ pin cũ|Pin đã tháo liên kết đi xuống cùng bàn nâng|
|5|R2 nhận pin cũ|TCP và kẹp đến đúng vị trí; pin chuyển sang R2|
|6|R2 cất pin cũ|Pin đi theo kẹp tới giá pin cũ|
|7|R2 lấy pin mới|R2 tiếp cận và nhận pin mới từ giá|
|8|R2 cấp pin mới|Đặt pin lên bàn nâng rồi rút về vị trí tránh|
|9|Nâng và căn chỉnh|Bàn nâng đưa pin mới lên vị trí lắp|
|10|R1 lắp bu lông|Lắp đủ số lượng đã cấu hình|
|11|Rút bàn nâng|Bàn nâng rời khỏi pin đã lắp|
|12|Hoàn tất|Pin cũ trên giá, pin mới trên xe, không pin nào còn ở R2|
FWD trong AUTO thực hiện trọn một công đoạn rồi HOLD. Một công đoạn R1 có thể gồm nhiều lần tiếp cận và thao tác bu lông; FWD không đồng nghĩa một mẫu IK hay một dòng MOV.
BWD hoặc mũi tên trên màn hình công đoạn chỉ chuyển con trỏ để xem. START vẫn tiếp tục trạng thái thực, không nhảy robot tới công đoạn được bấm chọn.
Nếu dừng khi R2 đang giữ pin, pin vẫn thuộc R2. RESET không tự thả pin. Muốn quay lại đầu kịch bản, dùng thao tác khôi phục cảnh rõ ràng sau khi đã dừng và xử lý chốt lỗi.

# 7. SPEED, vận tốc và độ mượt
## 7.1 Quy tắc SPEED của bản 3.4
SPEED là hệ số thời gian 10–100% cho chuyển động PLAY. 100% tương ứng hồ sơ đã tính giới hạn, không phải nhân đôi vận tốc cơ sở. Ví dụ ổn định ở 50% thì phần chuyển động thường mất khoảng gấp đôi 100%; tổng chu kỳ còn có thời gian chờ, thao tác và chuyển bước nên không nhất thiết đúng gấp đôi.
Khi đổi SPEED trong chuyển động, vận tốc thay đổi dần qua bộ chuyển tiếp. Giá trị trên thanh trượt là mức đặt; không phải số đo vận tốc tức thời của TCP. Chuyển tiếp có thể mất vài giây. Không bấm START lặp lại vì thấy mức đặt chưa thể hiện ngay bằng mắt.
TIMER, PULSE, WAIT timeout và thời gian thao tác bu lông không bị rút ngắn theo SPEED. HOLD/Servo OFF vẫn tạm ngừng tiến trình theo quy tắc chương trình.
## 7.2 Tại sao MOVL có thể chậm ở một số điểm?
MOVL được biểu diễn bằng các mẫu IK. Bản v3.5 nối các mẫu bằng spline khớp C2, giữ liên tục vị trí, vận tốc và gia tốc tại các nút. Các mẫu thẳng hàng dùng cùng hồ sơ quintic. Không bắt robot dừng ở mọi mẫu IK nội bộ; các đích MOV vẫn là dừng chính xác.
Đường cong mới được kiểm tra va chạm trực tiếp trước khi chạy và kiểm tra lại khi cảnh thay đổi. Không tái sử dụng chứng nhận của đường gấp khúc cho một đường cong khác. Giới hạn khớp và ngân sách gia tốc cho chuyển tiếp SPEED vẫn được giữ.
Thời lượng danh định SPEED 100%: 4 bu lông khoảng 6 phút 01 giây; 6 bu lông khoảng 6 phút 52 giây; 8 bu lông khoảng 7 phút 54 giây. Đây là số tính từ hồ sơ và công đoạn, chưa phải phép đo thời gian trên trình duyệt.

### 7.2.1 Rê chuột để tra cứu cách dùng
Rê chuột lên bất kỳ nút nào để xem chức năng/cách dùng và chế độ/công đoạn hiện tại. Nút đang khóa cũng giải thích điều kiện cần như READY/ENABLE, CHECK, dừng JOB, xử lý ALARM hoặc chờ phản hồi. Trợ giúp FWD/BWD, START và chỉnh dòng thay đổi giữa AUTO, CODE và TEACH. Có thể dùng Tab để focus và Escape để ẩn.
Thanh SPEED hiển thị cả mức đặt và hệ số đang áp dụng. Khi cập nhật hệ thống, phải đóng Python cũ rồi chạy lại CHAY_WEBSITE.cmd; F5 chỉ tải lại giao diện. Giao diện mới sẽ báo lỗi rõ nếu backend chưa đúng v3.5.

## 7.3 Những giới hạn đang dùng
|Thông số hồ sơ PLAY|Giá trị trong mô phỏng|
|Vận tốc J1–J3|Không quá 1.5 rad/s, khoảng 85.94°/s|
|Vận tốc J4–J6|Không quá 2 rad/s, khoảng 114.59°/s|
|Gia tốc J1–J3|Giới hạn cấu hình 3 rad/s²|
|Gia tốc J4–J6|Giới hạn cấu hình 4 rad/s²|
|Mức lập thời gian TCP tuyến tính|Tối đa danh định 0.30 m/s, còn phụ thuộc V và khớp|
|Mức lập thời gian góc TCP|Danh định 2 rad/s, còn phụ thuộc đường đi|
Đây là giới hạn phần mềm cho mô hình, không phải đặc tính nhà sản xuất hoặc phép đo phần cứng. Giới hạn TCP trong tính thời gian dùng mẫu FK; không xem bảng này như chứng nhận đo vận tốc TCP liên tục của robot thật.
## 7.4 Tốc độ TEACH
Thanh SPEED của PLAY không thay FAST/SLOW trong TEACH. Jog dùng LOW/MED/HIGH; HIGH SPEED tăng cấp trong khi giữ. Chạy thử JOB bằng TEST START hoặc FWD/BWD có hồ sơ tốc độ thủ công và chuyển tiếp riêng. Khi nhả HIGH SPEED, yêu cầu quay lại cấp đã chọn; giảm tốc có chuyển tiếp.
Khi cần dừng ngay theo quy tắc vận hành, nhả điều khiển hoặc dùng HOLD/STOP/E-STOP phù hợp; không kéo SPEED thấp thay cho lệnh dừng.

# 8. Jog R1 và R2
## 8.1 Jog liên tục
1. Dừng JOB đang chạy. Nếu đang HOLD, nhấn STOP trước khi jog.
2. Nhấn TEACH, chọn đúng R1 hoặc R2 trong LCD.
3. Chọn JOINT để bắt đầu dễ quan sát. Chọn LOW bằng FAST/SLOW.
4. Nhấn SERVO READY.
5. Giữ Space hoặc ENABLE. Kiểm tra trạng thái Servo và robot đích.
6. Giữ một phím trục + hoặc −. Robot chạy trong thời gian giữ.
7. Nhả phím trục để dừng jog trục đó. Nhả ENABLE để dừng và tắt Servo.
8. Đọc lại các góc khớp/TCP để xác nhận chiều vừa di chuyển.
Có thể dùng cảm ứng để giữ nhiều trục nếu thiết bị hỗ trợ. Trên chuột thông thường, dùng Space giữ ENABLE rồi chuột nhấn trục. Không cần cố dùng cùng một con trỏ chuột để giữ hai nút riêng biệt.
## 8.2 INCH
Bật INCH ON để mỗi lần nhấn chỉ nhích một bước. Ở JOINT là 0.1°. Ở hệ Cartesian là 0.2 mm cho tịnh tiến hoặc 0.2° cho quay. Nhấn thêm lần nữa để nhích tiếp; không hiểu INCH thành tốc độ mm/s.
## 8.3 Va chạm khi jog
Nếu bước tiếp theo chạm vật, backend chặn bước đó. Nhả trục, đọc bộ phận va chạm và chọn chiều đi ra. Không nhấn lặp lại cùng chiều để ép xuyên vật. Nếu chốt ALARM đã bật, RESET trước khi READY.
Jog hoặc nhập vị trí làm hết hiệu lực CHECK JOB trước đó. Sau khi đổi tư thế, phải CHECK lại JOB từ tư thế mới.
## 8.4 Mất focus và watchdog
Nhả ENABLE, chuyển tab trình duyệt, ẩn cửa sổ hoặc mất focus sẽ gửi yêu cầu dừng. Tín hiệu ENABLE có watchdog khoảng 0.6 giây. Sau mất kết nối, quan sát lại trạng thái và bật READY/ENABLE theo điều kiện; không giả định chuyển động cũ tự tiếp tục.

# 9. Hệ tọa độ, TOOL và FORM
|Lựa chọn|Điều nó quyết định|Điểm dễ nhầm|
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
Lỗi được gắn với tên JOB/dòng khi có thể. Sửa đúng dòng, CHECK lại và chỉ bật Servo/chạy khi trạng thái phù hợp. Điểm chưa TEACH, JOB con không tồn tại hoặc lệnh chưa hỗ trợ phải được xử lý trước.
## 13.2 Chạy trong PLAY
Sau CHECK, chọn PLAY nếu đang TEACH; lưu ý đổi chế độ có thể làm cần CHECK lại. Xác nhận chương trình vẫn CHECK OK, bật SERVO READY, chọn SPEED rồi START. HOLD giữ tiến độ; START tiếp tục. STOP hủy chuyển động; muốn chạy từ đầu cần CHECK lại theo trạng thái hiện tại.
CODE điều khiển một robot được chọn. DOUT không tự tạo bàn giao pin; JOB code không tự điều khiển bàn nâng hoặc đổi chủ sở hữu pin. Dùng AUTO để chạy quy trình thay pin toàn trạm.
## 13.3 TEST START trong TEACH
1. Soạn và CHECK JOB đúng robot.
2. Chuyển TEACH, mở EDIT/CODE để thấy JOB.
3. Bật SERVO READY.
4. Giữ Ctrl tương ứng INTER LOCK và Space tương ứng ENABLE.
5. Đồng thời giữ TEST START.
6. Nhả TEST START, ENABLE hoặc INTER LOCK sẽ HOLD. Giữ đủ các điều kiện lại để tiếp tục.
Tốc độ TEST dùng cấp thủ công, không dùng trực tiếp thanh SPEED của PLAY. Có thể giữ HIGH SPEED/Shift để yêu cầu cấp cao hơn trong phạm vi mô phỏng; chuyển tiếp tốc độ vẫn có giới hạn.
Nếu robot đã bị jog hoặc đổi tư thế sau CHECK, STOP và CHECK lại. Không dùng TEST START để bỏ qua lỗi CHECK.

# 14. FWD và BWD theo từng chế độ
|Ngữ cảnh|FWD|BWD|
|AUTO toàn trạm trong PLAY|Chạy hết một công đoạn rồi HOLD|Di chuyển con trỏ xem công đoạn|
|JOB CODE trong PLAY|Chạy bước theo logic chương trình|Điều hướng dòng khi chỉnh/xem|
|JOB CODE trong TEACH|Giữ ENABLE và FWD để tới MOV kế tiếp|Giữ ENABLE và BWD để tới MOV trước con trỏ|
|VARIABLE hoặc danh sách|Theo màn hình đang chọn|Có thể chuyển mục trước, không chạy robot|
## 14.1 Chạy tới điểm MOV
Trong CODE đã CHECK, chuyển TEACH và mở editor. Chọn dòng/con trỏ mong muốn, bật READY, giữ ENABLE rồi giữ FWD hoặc BWD. Nhả phím hoặc ENABLE sẽ HOLD; giữ lại cùng thao tác để tiếp tục đoạn đang giữ.
Mặc định chạy tới điểm MOV bỏ qua tác động I/O. INTER LOCK + FWD cho thực thi các dòng dữ liệu trước điểm theo logic đã hỗ trợ. Đọc kỹ đầu ra trước khi dùng tổ hợp này, dù hiện tại chỉ là I/O mô phỏng.
## 14.2 BWD không phải đảo ngược toàn chương trình
BWD chọn một đích MOV trước con trỏ và tạo chuyển động hợp lệ tới đích đó. Nó không đảo lại các lệnh DOUT, không hoàn tác SET/ADD và không tự đảo ngược bàn giao pin hay chu kỳ AUTO. Đường tới đích vẫn phải qua kiểm tra hình học.
Nếu có lỗi va chạm hoặc mất CHECK, STOP, xử lý tư thế/điểm và CHECK lại. Không đổi robot đích trong lúc còn chuyển động hoặc HOLD.

# 15. Danh mục lệnh INFORM-like
Tập lệnh dưới đây dành cho mô phỏng EDU-6R. Không coi file .jbi này là chương trình có thể nạp trực tiếp vào bộ điều khiển Yaskawa thật.
|Lệnh hoặc mẫu|Ý nghĩa và lưu ý|
|NOP / END|Không thao tác / kết thúc JOB|
|MOVJ P000 VJ=20|Tới điểm đã dạy bằng chuyển động khớp; VJ theo phần trăm danh định|
|MOVL P001 V=30|MOVL tới điểm, V tính mm/s trong tính thời gian|
|MOVJ HOME VJ=20|Phần mở rộng: tới q=0 sau kiểm tra đường|
|MOVJ J=10,0,0,0,0,0 VJ=20|Phần mở rộng: đích sáu góc bằng độ|
|TIMER T=1|Chờ một giây mô phỏng; SPEED không rút ngắn|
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
VJ của MOVJ trong khoảng 1–100. V của MOVL trong cú pháp hiện tại nhận 1–500 mm/s nhưng tốc độ thực thi còn bị giới hạn bởi hồ sơ và khớp; nhập V cao không bắt buộc robot chạy đạt mức đó. TIMER/PULSE và timeout có phạm vi được kiểm tra tại backend.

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
CHECK, bật READY và START. Thay IN#(1) trước khi chạy để so sánh hai nhánh. Đọc I000 và OT#(1); OT#(2) chỉ bật trong thời gian xung. Chương trình không gắp hoặc di chuyển pin.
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

# 17. VARIABLE và IN/OUT
## 17.1 Biến
VARIABLE cho chọn Integer I000–I007 hoặc Byte B000–B031. Integer trong khoảng −999999999 đến 999999999; Byte trong khoảng 0–255. Chọn biến, nhập giá trị và ENTER để ghi.
Mũi tên lên/xuống chọn biến, PAGE sang nhóm, SELECT/AREA đưa focus vào ô. DELETE đưa giá trị nháp về 0; ENTER/MODIFY mới ghi. CANCEL nạp lại giá trị hiện tại của biến. Khi JOB đang chạy, các thao tác ghi từ bảng biến có thể bị khóa.
Biến thuộc phiên Python. F5 mở phiên mới; không coi giá trị đang thấy là dữ liệu đã lưu xuống file JOB. Đặt SET/CLEAR ở đầu JOB nếu bài thực hành cần trạng thái ban đầu xác định.
## 17.2 I/O
IN#(1–8) là input mô phỏng, OT#(1–8) là output mô phỏng. Nhấn IN để giả lập cảm biến cho WAIT hoặc DIN. Input có thể thay đổi khi JOB đang WAIT. Output bị khóa thao tác tay khi chương trình chạy; HOLD/dừng trước khi can thiệp theo giao diện.
DOUT với biến cần giá trị 0 hoặc 1 khi dùng như tín hiệu. Giá trị khác hoặc phép toán tràn phải được xử lý; không giả định hệ thống sẽ tự cắt giá trị đúng ý người viết.
PULSE giữ thời lượng theo tiến trình chương trình. HOLD tạm dừng tiến trình xung, STOP dập output xung đang hoạt động theo bộ thông dịch. DOUT ON thông thường là trạng thái chương trình; quan sát và đặt OFF rõ ràng khi bài yêu cầu.
I/O không nối PLC, không tự thay đổi chủ sở hữu pin, không xác nhận lực siết và không thay cho cảm biến thật.

# 18. Tra cứu toàn bộ nhóm phím
|Phím|Cách sử dụng|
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
|FAST / SLOW|Tăng/giảm cấp tốc độ thủ công|
|HIGH SPEED / Shift|Yêu cầu cấp cao trong thời gian giữ|
|COORD|Luân chuyển JOINT, BASE, TOOL, USER|
|Trục ±|Jog trục ứng với hệ tọa độ đang chọn|
|POSITION|Mở màn hình robot/tọa độ|
|HOME|Yêu cầu về Work Home sau kiểm tra điều kiện|
|TEST START|Giữ để chạy thử khi có READY, ENABLE và INTER LOCK|
|FWD / BWD|Theo phần 14, phụ thuộc AUTO/CODE và PLAY/TEACH|
|Bàn phím số, dấu chấm và dấu trừ|Nhập vào trường đang chọn; không tự chạy lệnh|
|STOP / RESET|Theo phần 5; RESET không đưa cảnh về ban đầu|
Một phím có thể bị vô hiệu hóa khi sai chế độ, chưa READY/ENABLE, JOB chưa CHECK, đang chuyển động, đang HOLD, REMOTE hoặc mất Python. Đọc thông báo trước khi thay đổi nhiều thiết lập cùng lúc.

# 19. Xử lý sự cố
|Hiện tượng|Kiểm tra và cách xử lý|
|Trang không mở hoặc ERR_CONNECTION_REFUSED|Mở CHAY_WEBSITE.cmd; dùng đúng cổng in trong cửa sổ; giữ Python đang chạy|
|Python chưa kết nối|Không dùng file://; chọn Kết nối lại Python, kiểm tra máy chủ đúng thư mục/phiên bản|
|START bị khóa|Kiểm tra PLAY, Servo ON, không E-STOP/ALARM, đúng chương trình và CHECK hợp lệ|
|CHECK xong nhưng START không chạy|CHECK tắt Servo; nhấn SERVO READY rồi START|
|Jog không chạy|TEACH, đúng robot, READY và giữ ENABLE; STOP nếu đang HOLD JOB|
|Nhả ENABLE rồi robot không chạy tiếp|READY có thể còn nhưng Servo OFF; giữ ENABLE lại theo thao tác, không tự động resume phần thủ công đã hủy|
|SPEED 100% vẫn giảm tốc|Đang vào điểm gãy, gần giới hạn khớp hoặc thực hiện TIMER/thao tác; xem phần 7|
|Đổi SPEED chưa thấy nhanh ngay|Bộ chuyển tiếp cần thời gian; giá trị slider là mức đặt|
|HOME/MOVL báo va chạm|Đích hoặc đường đi chạm vật; dùng các điểm trung gian tránh vật sau khi kiểm tra|
|MOVL đổi nhánh hoặc sai FORM|Kiểm tra TOOL/FORM; thêm điểm trung gian hoặc dùng MOVJ phù hợp|
|JOB báo thiếu Pxxx|Chọn đúng robot; TEACH điểm đó; CHECK lại|
|CALL không tìm thấy JOB|Lưu JOB con đúng tên chữ hoa và .jbi trong robot_programs|
|WAIT không kết thúc|Xem IN# và điều kiện thực; bật input cần thiết; xử lý HOLD do timeout|
|Sửa dòng nhưng mã chưa đổi|Chọn INSERT/MODIFY/DELETE và nhấn ENTER; kiểm tra buffer|
|Điểm mất sau đổi cổng/trình duyệt|Kiểm tra origin/profile/DH; dữ liệu điểm thuộc trình duyệt|
|Pin còn ở kẹp sau RESET|RESET không hoàn tác phôi; dừng và dùng Khôi phục cảnh nếu muốn tạo lại kịch bản|
|Chạy sau TEACH không đúng đầu kịch bản|STOP, PLAY, DATA, Khôi phục cảnh, CHECK, READY, START|
## 19.1 Khi có ALARM va chạm
Nhấn dừng phù hợp, đọc tên bộ phận/vật cản, ghi lại robot và công đoạn. RESET nhả chốt theo điều kiện. Không tự bật Servo hoặc tiếp tục vào cùng đường lỗi. Với thử nghiệm AUTO chuẩn, khôi phục cảnh và CHECK lại; với JOB tự dạy, sửa điểm/đường rồi CHECK.
Nếu lỗi lặp lại trên đường chuẩn mà không thay cấu hình, giữ nguyên thông báo và cấu hình để phân tích. Không xóa pin, tắt va chạm hoặc sửa DH chỉ để làm phép chạy qua.
## 19.2 Khi báo phiên không tồn tại
Tải lại trang để tạo phiên mới. Trước F5, lưu JOB nháp nếu có thể. Mỗi tab có phiên vận hành riêng; hai tab không phải hai màn hình điều khiển cùng một trạm vật lý.

# 20. REMOTE và API mô phỏng
Phần này dành cho người tích hợp, không cần cho thao tác thông thường. Máy chủ mặc định chỉ nghe tại 127.0.0.1. REMOTE là điều khiển phần mềm cục bộ, không kết nối robot hay PLC thật.
|Đường dẫn|Công dụng|
|GET /api/health|Đọc app_id, version và định danh thư mục chạy|
|GET /api/programs|Đọc JOB trong robot_programs|
|POST /api/session với {}|Tạo phiên mới; nhận session và state|
|POST /api/state với {}|Đọc trạng thái phiên, cần X-Session-ID|
|POST /api/control|Lệnh giao diện cho phiên, cần X-Session-ID|
|POST /api/tick|Tiến mô phỏng theo thời gian, cần X-Session-ID|
|POST /api/remote|Lệnh ngoài khi phiên đã chọn REMOTE|
Lệnh REMOTE hỗ trợ servo với enabled, swap_start, hold, stop, reset và estop. Ví dụ phần JSON của yêu cầu dừng: {"command":"hold"}. Header X-Session-ID phải thuộc phiên cần điều khiển.
Tạo một phiên mới bằng API không điều khiển phiên đã mở trên tab khác. Tích hợp phải quản lý đúng session và vòng tick; trạng thái mô phỏng không tự chạy như một bộ điều khiển vật lý độc lập khi không có tick.
Không dùng API để bỏ liên động. Backend vẫn kiểm tra chế độ, Servo, chốt lỗi và dữ liệu. Khi hết phiên hoặc sai session, tạo phiên/đồng bộ lại theo thiết kế tích hợp.

# 21. Lưu dữ liệu, cập nhật và bảo trì project
## 21.1 Những gì nằm ở đâu?
|Dữ liệu|Vị trí và cách bảo quản|
|JOB đã lưu|robot_programs\*.jbi trên đĩa; sao lưu trước khi ghi đè|
|Điểm dạy Pxxx|Bộ nhớ trình duyệt theo cấu hình DH; cần bảo quản riêng|
|DH và giới hạn khớp|config\robot.json; thay đổi ảnh hưởng IK và điểm|
|Đường chuẩn đã kiểm tra|config\cell_routes.json; gắn với mã nguồn/hình học hiện tại|
|Mã backend|robotics\core, robotics\cell, robotics\pendant, robotics\inform|
|Mã giao diện và build|frontend\src và frontend\dist|
|Tài liệu hiện hành|README.md, docs\TEACH-PENDANT.md và file Word này|
## 21.2 Cập nhật source và build
Trước khi sửa, sao lưu source, config, JOB và điểm dạy cần giữ. Sau sửa Python, chạy kiểm thử rồi khởi động lại đúng máy chủ. Sau sửa React, chạy npm test và npm run build trong frontend. Bản CHAY_WEBSITE dùng dist, không tự đọc trực tiếp src.
Nếu mã nguồn/hình học làm hết hiệu lực đường chuẩn, dùng python -B tools\validate_cell.py để tạo lại sau kiểm tra dày. Không tự đổi chữ ký trong JSON để ép công nhận đường chưa kiểm tra.
## 21.3 Lệnh kiểm tra cho người bảo trì
```text
python -B -m unittest discover -s tests -v
python -B tools\validate_cell.py
cd frontend
npm test
npm run build
```
Kiểm thử tự động chứng minh các ca phần mềm đã chạy, không thay việc quan sát hình ảnh. Sau thay đổi lớn, kiểm tra UI ở zoom 100%, chữ/nút dừng, một chu kỳ đầy đủ, HOLD/resume, TEACH, điểm sau F5 và CODE.
Bản Word v3.4 có nguồn tạo trong tools\build_detailed_manual.py và là tài liệu lịch sử trước thay đổi SPEED/hover v3.5. Nội dung vận hành cũng được lưu ở docs\HUONG-DAN-HE-THONG.md để đồng bộ các định dạng.

# 22. Bài kiểm tra cuối buổi và giới hạn
## 22.1 Một buổi thực hành đầy đủ
1. Mở project đúng thư mục và ghi lại cổng đang chạy.
2. Chạy AUTO một chu kỳ; thử HOLD rồi START khi R2 đang giữ pin.
3. Khôi phục cảnh và kiểm tra cấu hình bu lông khác nếu cần.
4. Vào TEACH, jog R1 và R2 độc lập bằng LOW/INCH.
5. Dạy điểm riêng hai robot, kiểm tra TOOL/FORM và gọi lại điểm.
6. Lưu một JOB mới; CHECK; thử FWD/BWD và TEST START.
7. Chạy bài WAIT/DIN/PULSE để phân biệt dữ liệu phiên với file JOB.
8. Lưu JOB, ghi lại điểm cần giữ, STOP rồi kết thúc máy chủ của buổi làm việc.
## 22.2 Phân biệt các loại bằng chứng
Thông báo CHECK OK là kết quả kiểm tra chương trình/đường đi trong mô hình. Chu kỳ Python đạt là kiểm chứng logic và hình học theo vùng va chạm phần mềm. Quan sát browser cho thấy hình ảnh và thao tác thực tế ở phiên đó. Các bằng chứng này không chứng minh lực siết, độ bền bộ kẹp hoặc an toàn điện của một trạm thật.
## 22.3 Giới hạn cần nhớ
Chưa có mô phỏng tải trọng/lực, hiệu chuẩn xung robot thật, toàn bộ INFORM hoặc blending PL khác 0. Đường nối các mẫu IK đã chuyển sang spline C2 được kiểm tra va chạm; chưa có blending qua đích MOV/PL khác 0. Va chạm được kiểm tra bằng hình học xấp xỉ của mô hình. Thời gian chạy thật trên máy còn phụ thuộc chi phí xử lý và tần suất cập nhật.
Tài liệu này mô tả các thao tác và quy tắc đã đối chiếu mã bản 3.5.0. Không sử dụng tài liệu cũ để suy ra rằng BWD chỉ xem dòng trong mọi chế độ hoặc rằng SPEED 100% luôn làm toàn chu kỳ nhanh gấp đôi 50%.
## 22.4 Nguồn đối chiếu trong project
Tên nút và luồng thao tác: Factory.jsx, ManualTeach.jsx, RobotCode.jsx, PendantData.jsx và CoordinatePanel.jsx. Logic: robotics\pendant\pendant.py, robotics\inform\jobs.py, robotics\core\simulation.py và robotics\cell\station.py. Tốc độ: robotics\core\timing.py. Hình học: robotics\cell\layout.py và collision.py.
Tài liệu thực hành All_TN-Robot.pdf, huong_dan_thi_nghiem_robot.pdf và MotoLab là nguồn tham khảo thuật ngữ/chức năng. Hành vi vận hành trong file này được xác định theo phần mềm EDU-6R hiện tại, không tự nhận đồng nhất hoàn toàn với thiết bị trong tài liệu tham khảo.
