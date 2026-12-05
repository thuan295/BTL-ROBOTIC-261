# EDU-6R — Dây chuyền robot xử lý pin · v4.2.0



## v4.2: cấp pin song song và AUTO LOOP

START trong AUTO chạy vòng lặp; STOP mới hủy chu trình, giữ nguyên tư thế và cả pin đang xử lý/pin chờ. HOLD giữ tiến độ; E-STOP vẫn ngắt toàn trạm. Không sửa các JOB CODE do người dùng tự soạn.

Sau khi R3 nâng pin khỏi vùng lấy (TCP trên 750 mm), băng tải cấp tiếp một pin, qua kiểm tra rồi dừng ở cảm biến cuối chờ R3. Có tối đa một pin đệm trên băng tải; R1/R2 vẫn xử lý pin trước. Pin đệm Lỗi được loại riêng, không đưa vào đồ gá. Chọn Đạt/Lỗi ở mục Pin cấp tiếp áp dụng cho pin được sinh sau lựa chọn; không đổi ngầm kết quả của pin đã vào dây chuyền.

Đồ gá có gối đỡ hở phía dưới (giữ trống trục bu lông), chân đế và dầm liên kết, cùng hai má kẹp bên. Chỉ đóng kẹp sau khi R3 đặt pin và rút đầu kẹp lên; chỉ cho R1 xử lý bu lông khi đã kẹp. Mở kẹp trước R2 lấy thành phẩm. Kết cấu và các vị trí má kẹp dùng chung cho cảnh 3D và kiểm tra va chạm. Đây là mô phỏng hình học/liên động, chưa tính lực siết, biến dạng, lực kẹp hoặc sức chứa thùng thực.

CHECK vẫn giữ nguyên phôi/tư thế. Bộ thẩm định kiểm tra hai chu kỳ nối tiếp ở 4/6/8 bu lông, gồm pin cấp song song và STOP. Sau cập nhật phải khởi động lại Python; frontend/backend cùng phiên bản 4.2.0.

## Bản v4.1: CHECK và bố cục phòng

- CHECK tái sử dụng đường đã kiểm tra dày khi mã nguồn, DH, tư thế và kết cấu khớp. Khi phải tạo đường mới, các spline trùng trong cùng bối cảnh được tái sử dụng; không quét phương án ghép chậm hơn. Bộ sinh lưu nguyên tử từng cấu hình sau khi cả preflight và chu kỳ thực thi đã qua, không đợi đủ cả 4/6/8. Lần CHECK phải dựng lại do thay đổi nguồn/tư thế vẫn có thể tốn thời gian; không tắt va chạm để làm nhanh.
- Kéo đường phân cách dùng requestAnimationFrame và cập nhật CSS trực tiếp; chỉ chốt React state khi thả chuột. Canvas cũng gom thay đổi kích thước theo khung hình. Nhấp đúp đường phân cách để khôi phục, dùng phím trái/phải khi focus để thay đổi chiều rộng.
- Khung băng tải xanh theo ảnh tham khảo, thêm phông phòng và thiết bị phụ trợ ngoài vùng thao tác. Kích thước robot, đồ gá và băng tải hoạt động giữ nguyên. Các khối kiến trúc nền không phải mô hình an toàn hay bản CAD phòng thật.
- Video được giải mã và kiểm tra thêm bằng phát hiện thay đổi cảnh trên toàn bộ thời lượng (ngưỡng 0.04): không tìm được chuyển cảnh robot. Không dùng video này để xác nhận nhịp robot hoặc tuyên bố tái tạo đúng phòng trong video.
- Sau cập nhật cần đóng Python cũ và chạy lại CHAY_WEBSITE.cmd; frontend v4.1 từ chối kết nối backend v4.0 để tránh chạy CHECK bằng mã cũ.

## Dây chuyền mới (04/12/2026)

Cảnh mặc định đã thay xe và bàn nâng bằng hai băng tải, cảm biến mô phỏng, đồ gá cố định và ba robot. R3 lấy pin đạt từ băng tải vào đồ gá; R1 tháo rồi lắp lại bu lông; R2 đặt thành phẩm vào thùng riêng. Thùng lỗi đặt cạnh vị trí kiểm tra. Cảnh và khối va chạm dùng chung kết cấu từ `robotics/cell/battery_line.py`.

1. Chọn **Đạt · Cho qua** hoặc **Lỗi · Loại bỏ** trong bảng PIN dưới cảnh. Kết quả này do người dùng chọn cho từng pin, không phải phép đo thật.
2. Vào **DATA → CHECK IK + VA CHẠM**, sau đó **SERVO READY → START**. CHECK giữ nguyên robot và pin; sau CHECK Servo OFF.
3. Pin Đạt qua vùng kiểm tra rồi được R3 cấp vào trạm R1. Pin Lỗi hiện **WARNING W01: Pin sai vị trí trên băng tải — loại khỏi dây chuyền.** Cơ cấu đẩy đưa pin vào thùng lỗi; ba robot không gắp pin lỗi. Warning xuất hiện khi kiểm tra, giữ đến sản phẩm tiếp theo hoặc khôi phục cảnh.
4. **HOLD** giữ tiến độ; START tiếp tục. STOP hủy chu kỳ và giữ nguyên phôi. E-STOP ngắt chuyển động cả ba robot; RESET không tự di chuyển hoặc bật Servo.
5. Sau hoàn tất chọn **Pin tiếp theo**, chọn kết quả kiểm tra cho pin mới rồi CHECK / SERVO READY / START. Bộ đếm giữ trong phiên. Mỗi chu kỳ hiển thị một pin đang xử lý; các thùng chưa mô phỏng xếp chồng và giới hạn sức chứa.

R1 và R2 giữ TEACH / CODE. R3 hiện chạy tự động theo chu trình; chọn R3 trong ROBOT để xem FK, tọa độ và khớp. Bảng DH và giới hạn robot không đổi; vị trí bệ R2/R3 được bố trí riêng cho dây chuyền. Tài liệu Word cũ chưa cập nhật cho v4.

Các đường 4/6/8 bu lông đã được kiểm tra dày và lưu tại `config/battery_line_routes.json`. CHECK chỉ tái sử dụng khi mã Python, DH, kết cấu và tư thế ban đầu khớp. Nếu sửa nguồn hoặc cấu hình, chạy `python -B tools/validate_battery_line.py` để kiểm tra và tạo lại; không bỏ qua va chạm. Kiểm thử nhánh và dừng: `python -B -m unittest discover -s tests -p test_battery_line.py -v`.

Chạy bằng **CHAY_WEBSITE.cmd** như trước. Nếu Python cũ vẫn chạy, đóng tiến trình mô phỏng cũ rồi mở lại; frontend v4 yêu cầu backend v4. `frontend/dist` là bản build phục vụ trực tiếp.

## Tham khảo lịch sử v3.5 (cảnh xe / bàn nâng cũ)

Bản sửa tốc độ chuyển động và hướng dẫn rê chuột (04/12/2026) giữ nguyên kích thước, bảng DH, giới hạn khớp và Work Home q=0 của hai robot EDU-6R. Các số liệu Home của MotoMINI không được áp vào mô hình này.

## Khởi chạy

Nhấp đúp **CHAY_WEBSITE.cmd** và giữ cửa sổ Python mở. Website mặc định: **http://127.0.0.1:8765/**. Hoặc chạy `python tools/launch.py` trong thư mục project. Bản build nằm ở `frontend/dist`; backend chỉ dùng thư viện chuẩn Python 3.11+.

Để phát triển giao diện, dùng `CHAY_TEST.cmd` / `python tools/dev.py` tại cổng 5173. Sau khi sửa Python khi chạy trực tiếp `app.py`, cần khởi động lại server; sau khi sửa React cần `npm run build` trong `frontend` để cập nhật bản đóng gói.

## Chạy toàn trạm

1. Mở phiên mới: PLAY, Servo ON, robot chờ lệnh; chưa tự chạy.
2. **DATA → CHECK IK + VA CHẠM**. CHECK giữ nguyên tư thế và chưa chạy robot. Sau CHECK, Servo OFF.
3. Nhấn **SERVO READY**, rồi **START**. Theo dõi 12 công đoạn và vị trí duy nhất của từng bộ pin.
4. **HOLD** giữ tư thế, bu lông và pin; **START** tiếp tục đúng đoạn còn lại. **FWD** trong PLAY chạy một công đoạn rồi HOLD.
5. **STOP** hủy chuyển động, giữ hiện trạng phôi. **E-STOP** ngắt Servo của cả hai robot, chốt dừng; **RESET** không di chuyển robot hay pin và không tự bật Servo.
6. Để chạy chu kỳ mới sau STOP/hoàn tất hoặc sau khi TEACH đã đổi tư thế: **STOP → PLAY → DATA → Khôi phục cảnh mô phỏng → CHECK → SERVO READY → START**. Khôi phục cảnh là thao tác tái tạo kịch bản, giữ các điểm dạy; được tách khỏi CHECK để tránh dịch chuyển tư thế âm thầm.

Có các cấu hình 4, 6, 8 bu lông tại SETUP. SPEED là mức ghi đè 10–100% trong PLAY. Các đoạn vào/rút bu lông và tiếp cận/đặt pin dùng MOVL; chuyển vùng trống R1 dùng MOVJ. SPEED 100% chạy hồ sơ danh định đã giới hạn; đổi mức đặt có chuyển tiếp êm. TIMER/PULSE/WAIT timeout và thao tác bu lông không nhân theo SPEED. MOVL dùng spline khớp C2 đi qua các mẫu IK, không dừng tại từng mẫu nội bộ; các đích MOV vẫn dừng chính xác. Đường cong mới được kiểm tra va chạm trực tiếp bằng chia nhỏ bao điều khiển Bezier, không dùng chứng nhận của đường gấp khúc cũ. Giữ các giới hạn vận tốc/gia tốc và ngân sách cho đổi SPEED. HOLD, STOP, E-STOP và nhả ENABLE ưu tiên dừng, không thuộc cam kết chuyển tiếp êm thông thường.

### SPEED và hướng dẫn rê chuột v3.5

- Mức đặt SPEED áp dụng vào chuyển động đang chạy, có chuyển tiếp êm khoảng 1–2 giây; xem dòng **Hệ số đang áp dụng** để phân biệt với mức đặt. TEACH dùng FAST/SLOW/HIGH SPEED riêng.
- Rê chuột lên nút, kể cả nút đang khóa, để xem chức năng/cách dùng, điều kiện đang thiếu và chế độ/công đoạn hiện tại. Dùng Tab để đọc khi focus; Escape ẩn trợ giúp. Hướng dẫn không che/cản thao tác nút.
- FWD/BWD có hướng dẫn khác nhau giữa AUTO, CODE và TEACH. Các phím BUFFER, điểm dạy, biến/I/O và camera cũng có mô tả theo màn hình.
- Giao diện từ chối ghép với Python cũ. Sau cập nhật: dừng mô phỏng, đóng cửa sổ Python cũ, chạy lại **CHAY_WEBSITE.cmd** và dùng đúng địa chỉ mới mở. Chỉ F5 không thay mã backend đang chạy.
- Thời lượng danh định SPEED 100%: 4 bu lông khoảng 6 phút 01 giây; 6 bu lông khoảng 6 phút 52 giây; 8 bu lông khoảng 7 phút 54 giây. Đây là tổng hồ sơ và thời gian công đoạn, không phải phép đo trọn chu kỳ trên browser.

### Bố trí cơ khí hiện tại

- Xe và các giá đỡ xe nâng thêm 400 mm. Giá R1 nâng tương ứng; mặt gá R1 tại WORLD `(610, -500, 1400)` mm, gá ngược Rx=180°. Trụ giá đặt lùi để tránh vùng quét cánh tay.
- R2 có mặt gá WORLD `(1435, 0, 0)` mm, quay Rz=180°. Khoảng lùi cuối cùng 35 mm cho phép tiếp cận thẳng đứng từ trên pin sau khi xe đã nâng cao.
- Bàn nâng dùng hai càng đỡ hở, có cột nâng phía sau; các làn dưới cột bu lông được để trống. Mặt đỡ di chuyển từ Z=190 đến 820 mm, hành trình 630 mm.
- Pin thấp có TCP gắp Z=290 mm. R2 tiếp cận thẳng từ Z=400 mm; nâng/chuyển qua vùng phía sau xe, xoay dụng cụ trong vùng trống rồi tới giá pin. Pin bám đúng TCP trong suốt quá trình giữ.

Nguồn bố trí chung: `robotics/cell/layout.py`. Cảnh Three.js nhận cùng dữ liệu với tính va chạm; không dùng một tấm kín nhưng cho phép đi xuyên trong phần tính toán.

## TEACH cho R1 và R2

1. Nhấn **TEACH**: dừng JOB đang chạy và tắt Servo. Chọn **R1** hoặc **R2** ngay trong LCD; giữ cảnh xưởng.
2. Nhấn **SERVO READY**, rồi **giữ Space / ENABLE**. Servo chỉ ON khi đã READY và đang giữ ENABLE. Nhả ENABLE: dừng chuyển động, Servo OFF; READY được giữ để lần nhấn ENABLE sau có thể tiếp tục thao tác.
3. Giữ phím trục ± để jog liên tục. Có thể giữ nhiều trục bằng cảm ứng. **INCH ON**: mỗi lần nhấn đi 0.1° ở JOINT, hoặc 0.2 mm / 0.2° ở hệ Cartesian.
4. **COORD** chọn JOINT / BASE / TOOL / USER. Với USER, nhập XYZ và Rx/Ry/Rz của hệ USER trong BASE. Phép quay jog diễn ra quanh TCP, không làm TCP quay vòng quanh gốc BASE/USER.
5. **FAST/SLOW** chọn LOW/MED/HIGH. **HIGH SPEED** / Shift chỉ có hiệu lực khi giữ. Slider SPEED của PLAY được tách khỏi tốc độ thao tác TEACH.
6. Dùng **Lấy vị trí hiện tại**, nhập Joint (độ) hoặc TCP trong **ROBOT/BASE** (mm/độ), chọn MOVJ/MOVL, rồi giữ ENABLE khi nhấn **Di chuyển tới tọa độ**. Chuyển động được kiểm tra đường đi trước khi chạy; nhả ENABLE hủy phần chuyển động thủ công còn lại.
7. **TEACH vị trí hiện tại** lưu điểm. Chọn điểm để xem, đổi tên, sửa tọa độ hoặc xóa. **Đi tới** dùng TOOL đã lưu; MOVL phải giữ đúng tư thế/FORM, nếu không sẽ yêu cầu thêm điểm trung gian hoặc MOVJ.

Mỗi robot có tối đa 20 điểm P000–P019 độc lập. Điểm lưu cả sáu góc khớp, TCP trong BASE, TOOL và FORM. Dữ liệu lưu trên trình duyệt theo cấu hình DH, khôi phục sau F5. Đây là góc khớp mô phỏng, không phải bộ đếm xung PULSE đã hiệu chuẩn của Yaskawa.

### Chạy thử JOB trong TEACH

Trong CODE, chọn đúng robot, nhập JOB rồi CHECK. Chuyển TEACH và bật SERVO READY; giữ đồng thời **Ctrl (INTER LOCK) + Space (ENABLE)**, rồi giữ **TEST START**. Nhả một trong ba phím thì HOLD; giữ lại đủ ba phím để tiếp tục. Tốc độ chạy thử bị giới hạn theo cấp tốc độ thủ công.

INTER LOCK là phím bổ trợ, không phải khóa cấm mọi chuyển động. Khi JOB đang HOLD cần STOP trước khi jog. Jog/nhập vị trí làm hết hiệu lực CHECK trước đó; phải CHECK lại JOB từ tư thế mới. Đổi TEACH/PLAY/REMOTE dừng JOB, tắt Servo và không tự chạy tiếp.

Trong CODE + TEACH, READY + giữ ENABLE + giữ FWD/BWD chạy tới MOV kế tiếp/trước con trỏ; nhả để HOLD. BWD không hoàn tác dữ liệu hoặc bàn giao pin. Trong AUTO, BWD chỉ xem công đoạn. INSERT/MODIFY/DELETE dùng buffer và ENTER để xác nhận. JOB hỗ trợ CALL/RET, JUMP, IF/ELSEIF/ELSE/ENDIF, DIN/PULSE, phép toán Integer/Byte bên cạnh MOVJ/MOVL và I/O; chưa có MOVC/MOVS hoặc blending PL khác 0.

## Hệ tọa độ

- ROBOT/BASE có gốc trên trục S tại cao độ trục L: cách mặt gá 320 mm dọc Z của hệ robot. WORLD dùng bố trí cảnh; R1 được gá ngược nên Z BASE của R1 ngược Z WORLD.
- Rx/Ry/Rz là góc quanh trục cố định, `R = Rz · Ry · Rx`.
- TOOL 00 ở mặt bích; TOOL 01 ở TCP dụng cụ lắp sẵn, cách mặt bích 113 mm theo Z TOOL trên EDU-6R. Đây không phải kích thước dụng cụ MotoMINI.
- Work Home là q=0, khác tư thế đỗ của AUTO; đường về Home cũng phải qua kiểm tra va chạm.
- FORM: FRONT/BACK, UP/DOWN, FLIP/NOFLIP; FLIP khi trục R vượt ±90°. FORM và TOOL được lưu cùng vị trí ROBOT để không tự đổi nhánh tư thế đã dạy.

## Dừng, mất kết nối và va chạm

Nhả phím, chuyển tab/ẩn cửa sổ hoặc mất focus sẽ gửi yêu cầu dừng. Tín hiệu giữ ENABLE có watchdog 0.6 giây; gói tin phím đến trễ không được bật lại chuyển động sau lệnh nhả. F5 mở phiên mới, không tự tiếp tục JOB cũ.

Va chạm khi jog chặn bước gây va chạm; có thể chọn chiều tránh vật. Va chạm khi chạy chương trình hoặc bàn giao pin gây ALARM, Servo OFF cả hai robot, giữ nguyên tư thế/chủ sở hữu phôi; cần RESET trước khi bật Servo. Việc gắp/nhả chỉ đổi trạng thái sở hữu khi TCP đã đúng vị trí, hướng và hình học sau bàn giao hợp lệ.

Vùng kiểm tra gồm vỏ tay, động cơ, dây, cổ tay, dụng cụ, pin đang giữ, robot còn lại, xe, bàn nâng và giá đỡ. Mỗi tick kiểm tra tư thế sống; chỉ tái sử dụng kết quả quét khi đường và cảnh vẫn khớp, nếu đổi thì quét lại các đoạn đã đi qua. Các đường chuẩn đã thẩm định có trong `config/cell_routes.json`, ràng buộc theo mã nguồn hình học và DH để CHECK nhanh; khi cấu hình đổi, hệ thống tính/kiểm tra lại.

Để dựng lại đường chuẩn, chạy `python tools/validate_cell.py`. Tệp chỉ được ghi sau khi cả 4/6/8 bu lông đều qua kiểm tra hình học dày; không tắt kiểm tra khi robot chạy.

## REMOTE và API cục bộ

REMOTE khóa lệnh chuyển động tại tay dạy. Bộ điều khiển ngoài có thể gửi POST `/api/remote` với `X-Session-ID` của phiên, JSON `command` là `servo` (kèm `enabled`), `swap_start`, `hold`, `stop`, `reset` hoặc `estop`. Chỉ nhận khi đã chọn REMOTE. Đây là API mô phỏng trên localhost, không nối PLC hoặc robot thật.

## Kiểm tra và giới hạn

- Backend: `python -B -m unittest discover -s tests -v`.
- Frontend: vào `frontend`, chạy `npm test` và `npm run build`.
- Kiểm thử chu kỳ đầy đủ sử dụng va chạm ON mặc định, cả 4/6/8 bu lông; kiểm tra HOLD/resume, liên tục góc khớp, trạng thái phôi và bu lông cuối chu kỳ. Các kiểm thử FSM cũ có thể cô lập va chạm để kiểm tra riêng điều phối; không dùng chúng làm bằng chứng hình học.
- Test frontend đối chiếu các đỉnh mesh robot với vùng va chạm, gồm động cơ/cổ tay/dây; kiểm tra nối mặt bích–kẹp và ray–má kẹp.
- Va chạm hình học không thay cho kiểm chứng lực, tải trọng, mô-men siết, điện cao áp hay đo lường robot thật. Những tín hiệu xe/cách ly điện trong chu kỳ là giả định mô phỏng.

Tài liệu tham khảo: All_TN-Robot.pdf; huong_dan_thi_nghiem_robot.pdf; HUONG_DAN_SU_DUNG trong dự án BTL_KTRB/MotoLab. Hướng dẫn Word 17 trang và các mô tả UI trước v3.2 là tài liệu lịch sử, chưa phản ánh đầy đủ thao tác mới. Hướng dẫn chi tiết hiện hành: [HUONG-DAN-HE-THONG.md](docs/HUONG-DAN-HE-THONG.md). Bản Word v3.4 trong docs là tài liệu của phiên bản trước khi sửa tốc độ; quy tắc SPEED/hover mới theo hướng dẫn hiện hành. README là phần bắt đầu nhanh. [README cũ](docs/archive/README-before-3.2.md).
