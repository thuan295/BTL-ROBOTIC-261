# EDU-6R — Xưởng robot thay pin xe điện

## Cập nhật bước 1–3 và quy ước tọa độ — 02/12/2026

Giữ nguyên kích thước, DH và Home q=0 của EDU-6R. Đã nối mặt bích–thân kẹp R2 và ray–má kẹp cả khi mở/đóng; thêm kiểm tra va chạm trước chuyển động và khi chạy. Trang ROBOT hiển thị BASE, TOOL 00/01, FORM; readout có lựa chọn BASE/WORLD.

**Đường AUTO cũ có va chạm nên CHECK/START sẽ chặn trước khi robot di chuyển.** Bước 4 (dạy lại quỹ đạo) chưa thuộc đợt sửa này. STOP → TEACH để thao tác tại bàn thí nghiệm; PLAY trở về trạm ở tư thế đỗ đã kiểm tra.

Chi tiết: [GEOMETRY-AND-COORDINATES.md](docs/GEOMETRY-AND-COORDINATES.md). Hướng dẫn Word 17 trang cũ chưa cập nhật theo đợt sửa này.


Hướng dẫn Word đầy đủ: [Huong_dan_su_dung_Website_Robot_va_Teach_Pendant.docx](Huong_dan_su_dung_Website_Robot_va_Teach_Pendant.docx), gồm cách chạy website, các phím và thao tác của Teach Pendant, TEACH R1, TEACH điểm R2 trong CODE, JOB, I/O và xử lý lỗi. R2 hiện chưa có màn hình jog/Joint/Cartesian và quản lý điểm độc lập như R1.

## Một Teach Pendant duy nhất — bố cục theo ảnh tham khảo

Toàn bộ nút nhấn/chế độ/cấu hình nằm trong một vỏ tay dạy. Bên ngoài chỉ còn không gian 3D và số đọc. **Phiên mô phỏng mới mặc định Servo ON, chờ người dùng nhấn START; chuyển PLAY/TEACH/CODE giữ trạng thái Servo.** Sau E-stop/RESET hoặc CHECK IK chuẩn bị lại kịch bản, Servo OFF và cần bật lại.

- Phía trên: REMOTE chỉ quan sát mô phỏng, PLAY / TEACH, START / HOLD và E-stop.
- LCD: hướng dẫn bắt đầu; DATA / EDIT / DISPLAY / UTILITY; JOB / VARIABLE / IN/OUT / ROBOT / SETUP / DISPLAY / UTILITY / CODE; thông báo lỗi phía dưới.
- Bàn phím theo ảnh: MAIN MENU, AREA, PAGE, DIRECT OPEN, SELECT, CANCEL, bốn mũi tên, SHIFT, INTER LOCK; Servo, ENABLE giữ, COORD, FAST/SLOW/HIGH SPEED; jog S/L/U/R/B/T ±; INFORM LIST, TEST START, BWD/FWD, DELETE/INSERT/MODIFY/ENTER, bàn phím số, POSITION/HOME/STOP/RESET và Speed Override.
- VARIABLE có tám thanh ghi nguyên I000–I007. IN/OUT có tám input và tám output mô phỏng. JOB hỗ trợ DOUT, WAIT IN# và SET/ADD bên cạnh MOVJ/MOVL/TIMER.
- TEST START chạy một bước khi giữ ENABLE; nhả ENABLE yêu cầu HOLD. Có thể giữ Space trên ENABLE rồi nhấn TEST START bằng chuột. INTER LOCK khóa chuyển động tại Python; REMOTE đưa về HOLD và chỉ quan sát. Đây là hành vi phần mềm của EDU-6R.
- BWD xem dòng/công đoạn trước, không chạy ngược robot hoặc đảo ngược bàn giao pin. SHIFT + PAGE xem lùi mười dòng trong editor; ENTER áp dụng lệnh đang sửa. Phím không phù hợp chế độ hiện tại được khóa.
- TEACH: nhập Joint/Cartesian, Jog và điểm dạy R1 ngay trong LCD. SETUP giữ đầy đủ vị trí/số bu lông của thí nghiệm R1; khi PLAY thì cấu hình trạm và xem DH. Sửa DH tại config/robot.json.
- DISPLAY: toàn bộ góc nhìn, lưới, TCP/vệt, trục DH, nhãn, vỏ xe và theme. ROBOT/POSITION chọn R1/R2 để quan sát.
- INFORM LIST/CODE: editor và file .jbi trong cùng LCD. UTILITY: tài liệu, kết nối lại Python và theme.
- Có thể thả nổi/ghim cả khung; kéo bằng thanh tiêu đề. FAST/SLOW thay đổi bước jog 1–10; slider SPEED thay đổi Speed Override. Jog chỉ mở khi TEACH + Servo ON.

Kiểm tra browser: một Teach Pendant, một canvas, không có button nằm ngoài khung trong PLAY/TEACH/CODE. Đã thử TEACH, jog S+ (J1 đạt 1°), SETUP R1, CODE, DISPLAY đổi góc nhìn và thả nổi/ghim.

Hướng dẫn từng phím và giới hạn so với ảnh: [docs/TEACH-PENDANT.md](docs/TEACH-PENDANT.md). JOB mẫu có tín hiệu chờ: [robot_programs/IO_DEMO.jbi](robot_programs/IO_DEMO.jbi).

---

## Teach Pendant — JOB CODE và SETUP

Teach Pendant tích hợp PLAY/AUTO, JOB CODE cho R1/R2, lối vào TEACH R1, SETUP, editor INSERT/MODIFY/DELETE, CHECK trước chạy, START/FWD/HOLD/STOP/RESET và E-stop. Lập trình bằng bộ lệnh INFORM-like giới hạn của mô phỏng, không phải assembly x86. REMOTE chỉ giám sát phần mềm; không nhận lệnh qua mạng công nghiệp.

Code mẫu và hướng dẫn: [robot_programs/README.md](robot_programs/README.md), [MAIN.jbi](robot_programs/MAIN.jbi), [TEACH_DEMO.jbi](robot_programs/TEACH_DEMO.jbi). Nạp/lưu .jbi trực tiếp trong thư mục này từ tab CODE. Logic compiler ở robotics/robot_program.py; không eval hoặc chạy mã máy tùy ý.

42 kiểm thử Python đã đạt, gồm kiểm thử chạy code R1/R2, FWD, lỗi cú pháp/giới hạn và E-stop. SETUP cho đổi số bu lông, đọc DH; hình học vẫn chỉnh tại config/robot.json. Xem hướng dẫn để biết các phím/lệnh chưa hỗ trợ.


## Cập nhật giao diện cơ khí và Teach Pendant

Đã đối chiếu lại **hình robot và tay dạy trong PDF trang 3, 5–8, 54, 56**. Chi tiết tại [docs/UI-REFERENCE.md](docs/UI-REFERENCE.md).

- Dùng chung model robot có vỏ bo tròn, cụm khớp/động cơ, mặt bích, dây dẫn và dụng cụ riêng; thay các thanh hộp/khớp cầu của bản xưởng đầu tiên.
- Không gian xưởng có sàn, tường, ô kính, tủ điều khiển, khung gầm/bánh xe, bàn nâng chữ X và giá con lăn. Thêm lớp vỏ xe trong suốt tùy chọn.
- Viewport có Tổng quan / Mặt trước / Từ trên / Cận robot; chọn R1 hoặc R2 để xem TCP WORLD và J1–J6 tương ứng. Bật/tắt lưới, TCP/vệt, trục DH, nhãn và vỏ xe.
- Tay dạy có START/RESUME, HOLD, STOP, RESET, Servo, E-stop, CHECK IK, **FWD một công đoạn**, tab JOB đánh dấu công đoạn thực tế và Speed Override 10–100%.
- Giữ thí nghiệm riêng R1 với đầy đủ nhóm nhập vị trí, Jog và TEACH. Giao diện có theme sáng/tối và bố cục màn hình hẹp.
- Bản sửa đã đạt **33 kiểm thử Python + 4 kiểm thử client API**; kiểm thử mới xác nhận FWD dừng đúng công đoạn và số đọc WORLD trùng frame FK. Build Vite đạt.

Mô hình vẫn là EDU-6R giả lập, không phải CAD MotoMINI. Xem giới hạn mô phỏng và phạm vi kiểm chứng trong `docs/VALIDATION.md`.

---

## Bản v3 — Trạm thay pin gồm hai robot

Source chính: `C:\Users\MinhThuan\Downloads\BTL Robot`. URL test cố định: **http://127.0.0.1:5173/**.

Mặc định mở tổng quan phòng xưởng với khung gầm xe, R1 bu lông, R2 chuyển pin, bàn nâng, hai ô chứa pin và tủ điều khiển. Hình học thu nhỏ phục vụ học tập; đây là thay nguyên bộ pin, bu lông đại diện liên kết pin–khung xe.

### Khởi chạy chu kỳ

1. Mở `CHAY_TEST.cmd` nếu server chưa chạy, vào URL test.
2. Nhấn **Chuẩn bị / kiểm tra IK**: giải IK toàn bộ JOB tháo/lắp R1 và các điểm chuyển pin R2 trước khi chạy. Nút này tạo lại pin cũ trên xe, pin mới trên giá và tư thế ban đầu; Servo OFF.
3. Bật **Servo toàn trạm**, nhấn **Bắt đầu thay pin**.
4. Theo dõi 12 bước, trạng thái pin và góc khớp R2. HOLD/Servo OFF giữ tiến độ; bật Servo rồi Tiếp tục để chạy tiếp.
5. STOP/E-stop hủy chu kỳ, giữ vị trí pin hiện tại. Sau E-stop nhấn RESET, rồi Chuẩn bị để tạo kịch bản mới. RESET không tự di chuyển pin về xe.

### Các phân hệ phối hợp

| Phân hệ | Chức năng |
| --- | --- |
| R1 6R | Tháo toàn bộ bu lông, rút về Home; sau thay pin thực hiện JOB lắp |
| Bàn nâng | Đỡ pin trước tháo, hạ pin sau R1 rút, nâng pin mới, rút sau lắp |
| R2 6R | Nhận pin cũ từ bàn nâng, cất vào giá; lấy pin mới và cấp lên bàn nâng |
| Bộ điều phối Python | Điều khiển tuần tự, kiểm tra đủ bu lông trước bàn giao, chặn lệnh điều khiển riêng |
| Kho pin mô hình | Hai mã PACK-OLD/PACK-NEW; mỗi pin chỉ có một chủ thể/vị trí tại một thời điểm |

Chu trình: kiểm tra giả định → đỡ pin → R1 tháo → hạ pin → R2 nhận/cất pin cũ → R2 lấy/cấp pin mới → nâng/căn chỉnh → R1 lắp → rút bàn nâng → hoàn tất.

### Kỹ thuật và giới hạn

- `robotics/station.py`: FSM toàn trạm, IK 6D R2, nội suy quintic theo khớp và bàn nâng. Hai robot dùng cùng cấu hình DH trong `config/robot.json`, mỗi robot có trạng thái khớp riêng.
- `frontend/src/Factory.jsx`: phòng xưởng, mô hình thiết bị và điều khiển toàn trạm; chỉ dựng ma trận FK Python.
- R1 được đặt ngược bằng biến đổi thế giới `T(0,0,0.865) Rx(180°)`. R2 có đế `T(1.4,0,0) Rz(180°)`; tọa độ theo mét. Bố trí xưởng cố định, tâm pin `(610,0)` mm; khi vào xưởng, vị trí/yaw đã chỉnh trong thí nghiệm R1 trở về mặc định. Số bu lông và tốc độ được giữ.
- Pin bám TCP R2 bằng ma trận offset kẹp; nhả tại bàn nâng/giá, không dùng animation phôi độc lập với robot.
- Quy trình đang tuần tự với vùng bàn giao dành cho từng cơ cấu. Đã có kiểm tra va chạm hình học tại CHECK và từng bước chạy. Đường cũ chạm vật bị chặn; chưa hoàn thiện lại quỹ đạo toàn trạm (bước 4). Các đoạn R2 là MOVJ, không cam kết đường TCP thẳng.
- Xe đã có mặt/được định vị và cách ly điện là các giả định kịch bản. Chưa có mô phỏng điện cao áp, đầu nối, SOC, sạc, lực kẹp, tải trọng, mô-men siết hay động lực học.
- **Mở thí nghiệm riêng R1** khi trạm Sẵn sàng để dùng giao diện học tập cũ. Sau chu kỳ hãy Chuẩn bị lại trước khi đổi chế độ; đổi chế độ giữ trạng thái Servo hiện tại.
- Mỗi tab là một phiên; F5 tạo lại phiên với Servo ON, chưa chạy JOB. Source UI cập nhật qua Vite; backend tự khởi động lại khi sửa Python.

### Xác nhận bản v3

31 kiểm thử Python (gồm 4 kiểm thử mới về chu kỳ/giữ pin/HOLD/E-stop/chặn lệnh riêng) và 4 kiểm thử client API đạt. Build Vite đạt. Đã mở URL 5173 trong trình duyệt, xác nhận phòng 3D, nút chuẩn bị, Servo, START và HOLD. Chưa xác nhận chu kỳ đầy đủ bằng quan sát liên tục trong trình duyệt; chu kỳ đầy đủ đã kiểm thử trong Python. Chưa chạy debug trực tiếp Visual Studio.

Phần dưới mô tả chi tiết chức năng thí nghiệm riêng R1 được giữ lại.

---

**Python + React + Three.js · Robot 6R cấu hình được · Teach Pendant · MOVJ / MOVL**

Website mô phỏng một cánh tay robot sáu khớp quay làm việc trên bộ pin đặt trên bàn gá: tiếp cận, định vị dụng cụ, tháo/lắp từng bu lông, rút dụng cụ và về Home. Người học có thể chạy tự động, chạy từng bước, điều khiển thủ công và lưu các điểm dạy.

Python tính toán động học và điều phối trạng thái. React quản lý bảng điều khiển; Three.js chỉ dựng hình theo ma trận FK do Python trả về. Các khối chức năng, thuật toán và giao diện có comment tiếng Việt.

## 🚀 Khởi chạy nhanh — nên dùng cách này

### URL chạy test với tự cập nhật

**http://127.0.0.1:5173/** — chạy `CHAY_TEST.cmd` hoặc `python dev.py` tại thư mục project.

- React/Three.js dùng Vite HMR, chỉnh giao diện sẽ cập nhật ngay; có thể F5 để tải lại.
- Sửa `app.py`, `robotics/*.py` hoặc `config/*.json` sẽ tự khởi động lại Python. Giao diện kết nối lại bằng phiên mới với Servo ON, chờ START.
- Không cần build lại khi đang chạy test. Giữ supervisor chạy; URL cố định ở cổng 5173.
- Chế độ test cần Node.js và `frontend/node_modules` (`npm ci` nếu chưa có). Log và PID ở `.dev/`.
- Muốn dừng server chạy nền: tạo file rỗng `.dev/stop.request`; supervisor sẽ dừng cả Vite và Python do nó tạo.

### Chạy bản build đóng gói

**Giải nén toàn bộ project, nhấp đúp `CHAY_WEBSITE.cmd` và giữ cửa sổ server mở.**

Script tự chọn Python, bật server và mở đúng địa chỉ trình duyệt. Không mở trực tiếp file HTML để chạy mô phỏng.

Yêu cầu: **Python 3.11+**, trình duyệt hỗ trợ WebGL. Bản React/Three.js đã build ở `frontend/dist`, chạy offline, không tải CDN. Backend dùng thư viện chuẩn, không cần pip install.

Nếu dùng terminal, mở tại thư mục project:

```powershell
python launch.py
```

Mặc định website ở **http://127.0.0.1:8765/**. Khi cổng bận, launcher tìm cổng trống trong 8765–8784 và tự mở địa chỉ tương ứng. Chỉ dùng lại server cùng project/cùng phiên bản; không tắt chương trình khác. Đóng cửa sổ server hoặc Ctrl+C sẽ dừng Python.

Chạy thủ công khi cần chọn cổng:

```powershell
python app.py --port 8765
```

## 🌟 Các Phân Hệ & Tính Năng Kỹ Thuật Chính

### 1. Mô hình động học FK / IK và nội suy quỹ đạo

- **Robot 6R EDU-6R:** bảng DH tiêu chuẩn trong `config/robot.json`; cho phép sửa chiều dài, góc xoắn, offset và giới hạn J1–J6. Đây là hình học giả lập, không phải MotoMINI đã hiệu chuẩn.
- **Động học thuận (FK):** chuỗi `Rz(theta) Tz(d) Tx(a) Rx(alpha)`, trả đủ các hệ trục `{0}…{6}` và tư thế TCP. Nội bộ dùng mét/radian; UI dùng mm/độ.
- **Động học nghịch (IK):** Damped Least Squares, Jacobian sai phân và sai số hướng SO(3); nghiệm phải đạt cả vị trí/hướng và nằm trong giới hạn khớp. Dung sai chấp nhận: vị trí <0,4 mm, hướng <0,004 rad. Đây là dung sai thuật toán, không phải độ chính xác robot thật.
- **MOVJ:** nội suy trong không gian khớp, không bảo đảm TCP đi thẳng.
- **MOVL lấy mẫu:** XYZ theo đường thẳng, hướng nội suy trục-góc ngắn nhất; giải IK trước với bước không quá 5 mm / 2°, sau đó nội suy góc giữa các mẫu. Kiểm thử đường đại diện đạt sai lệch ngang <0,5 mm; không cam kết sai số này cho mọi cấu hình DH.
- **Quintic:** hàm `s(t)=10t³−15t⁴+6t⁵` cho vận tốc/gia tốc tham số bằng 0 ở hai đầu đoạn. Speed Override 10–100% thay đổi thời gian chuyển động.

### 2. Teach Pendant và điều khiển thủ công

- **TEACH / PLAY:** điều khiển thủ công hoặc chạy JOB; Servo ON/OFF, START, HOLD, STOP, HOME, RESET và EMERGENCY STOP.
- **Joint Jog:** tăng/giảm J1–J6 theo bước 1°, 5°, 10°; nhập đủ sáu góc rồi Set Position.
- **Cartesian Control:** nhập X/Y/Z, Roll/Pitch/Yaw theo hệ đế; chọn MOVJ hoặc MOVL. Hướng tuân theo `Rz(Yaw) Ry(Pitch) Rx(Roll)`.
- **BASE / TOOL Jog:** tịnh tiến hoặc xoay theo hệ đế hoặc hệ dụng cụ. Ví dụ, ở tư thế Home dụng cụ hướng xuống, TOOL Z+ làm TCP đi xuống trong hệ đế.
- **Position Registers:** TEACH bắt tư thế hiện tại vào tối đa 20 điểm P000…P019; đổi tên, xóa, FWD tới điểm. Dữ liệu được lưu trong trình duyệt theo dấu vân tay cấu hình DH và được Python kiểm tra khi nạp lại.
- **Dock / Float:** ghim tay cầm bên phải hoặc thả nổi; kéo thanh tiêu đề để di chuyển cửa sổ nổi. Các nút dùng cùng một bộ điều khiển, không tạo phiên robot thứ hai.

### 3. JOB tháo/lắp bu lông và giám sát bước thực thi

- **REMOVE-BOLT:** chuẩn bị các bu lông đã lắp và mô phỏng tháo lần lượt.
- **INSTALL-BOLT:** chuẩn bị các bu lông chưa lắp và mô phỏng lắp lần lượt.
- **JOB Monitor:** xem các bước MOVJ / MOVL / TIMER do FSM Python tạo ra; đánh dấu dòng thực sự đang chạy. Đây là màn hình giám sát, chưa phải trình soạn thảo/chạy mã INFORM tự do.
- **CHECK IK:** kiểm tra toàn bộ các mục tiêu trước, không bật Servo hoặc chạy chuyển động.
- **FWD · 1 bước:** chạy đến hết một bước rồi HOLD. Nhấn FWD lần nữa để qua bước tiếp theo hoặc START/Tiếp tục để chạy liên tục.
- **HOLD:** giữ nguyên vị trí và tiến độ. **STOP:** hủy quỹ đạo, giữ các bu lông đã xử lý; START lập lại đường đi cho phần còn lại.
- Thay đổi **4/6/8 bu lông**, tâm pin X/Y và góc yaw. Đổi JOB hoặc Apply/Chuẩn bị lại pin đưa các bu lông về trạng thái đầu của kịch bản.

### 4. Môi trường 3D, telemetry và trạng thái vận hành

- Robot, đầu vặn, bộ pin, bàn gá, đánh dấu bu lông và vệt TCP.
- Xoay/zoom bằng chuột; góc nhìn Phối cảnh / Từ trên / Mặt trước.
- Bật/tắt lưới, hệ trục đế/TCP, **DH 0–6** và vệt quỹ đạo.
- Readout TCP và sáu góc khớp từ FK Python; thanh trạng thái Servo/Mode/JOB/Path/Points và nhật ký từng thao tác.
- Theme **SCADA tối / sáng**, responsive; UI không bịa thông số cảm biến, lực siết, OEE hoặc dữ liệu robot thật.

### 5. Kết nối Python và xử lý lỗi vận hành

- Nhận diện đúng API bằng `/api/health`; tự kết nối cùng origin hoặc Python cổng 8765 khi giao diện chạy qua localhost Live Server.
- CORS chỉ nhận giao diện HTTP ở localhost/127.0.0.1/::1, có preflight cho header phiên. Không mở CORS cho website Internet hoặc origin `null`.
- Khi Python chưa chạy: hiển thị hướng dẫn `CHAY_WEBSITE.cmd` thay thông báo mơ hồ “Failed to fetch”. Trang tự thử lại.
- Khi mất server: khóa thao tác, báo trạng thái cũ; sau kết nối lại tạo phiên mới với Servo ON, chờ START.
- Mỗi tab/phiên có trạng thái riêng. Điểm TEACH có thể nạp lại từ localStorage; tư thế vận hành/JOB không tự khôi phục.
- E-stop ngắt Servo và hủy quỹ đạo, có chốt giữ. Reset nhả chốt nhưng vẫn để Servo OFF. Đây là mô phỏng phần mềm, không phải hệ thống an toàn máy công nghiệp.

## 🧭 Giao diện và quy trình sử dụng

1. Mở `CHAY_WEBSITE.cmd` → tab **Tự động**.
2. Chọn JOB → tùy chỉnh pin nếu cần → **CHECK IK** để xem chương trình.
3. Bật **Servo ON** → **START** hoặc **FWD · 1 bước**.
4. Quan sát số bu lông đã xử lý, dòng JOB đang sáng và tư thế TCP.
5. STOP trước khi đổi chế độ hoặc thiết lập. Tab **Thủ công** dùng Joint/Cartesian; tab **TEACH** lưu điểm.

| Nút | Hành vi |
| --- | --- |
| Servo OFF khi đang chạy | Chuyển sang HOLD; bật lại Servo rồi Tiếp tục |
| Hold / Tiếp tục | Giữ/chạy tiếp đúng bước đang dở |
| Stop | Hủy phần đường đi chưa chạy; giữ tư thế và bu lông đã xử lý |
| Home | Về q=0; offset DH vẫn có tác dụng |
| Reset | Hủy đường đi, giữ tư thế, nhả E-stop và để Servo OFF |
| Emergency Stop | Dừng mô phỏng, Servo OFF, chốt giữ cho tới Reset |
| FWD tới điểm TEACH | Di chuyển MOVJ đến góc khớp của điểm, cần TEACH + Servo ON |

## 🛠 Mở bằng Visual Studio / VS Code

**Visual Studio:** cài workload **Python development**, mở `EVBatteryRobot.sln`, chọn interpreter Python 3.11+, đặt `launch.py` làm Startup File nếu cần rồi F5/Ctrl+F5. Source có `.pyproj` và các module để đặt breakpoint ở FK/IK/FSM.

**VS Code:** mở cả thư mục project, chọn interpreter Python và dùng `.vscode/launch.json`.

Bộ bàn giao chưa được chạy/debug trực tiếp bằng Visual Studio trên máy người dùng; đã kiểm tra XML và các đường dẫn module của project.

### Nếu dùng Live Server

1. Bật Python bằng `python app.py` tại thư mục project, giữ cửa sổ chạy mở. Python cần ở cổng 8765.
2. Mở **`index.html` ở thư mục gốc** bằng Live Server. Trang này nạp bản build `frontend/dist/index.html`.
3. Hoặc mở trực tiếp **`frontend/dist/index.html` qua Live Server**. Assets đã dùng đường dẫn tương đối.
4. Không dùng Live Server để mở `frontend/index.html`: đó là file nguồn JSX dành cho Vite.

Mở file HTML bằng double click (`file://`) chỉ nhận được hướng dẫn chạy, không thể tự bật tiến trình Python từ trình duyệt.

## 📁 Cấu Trúc Thư Mục Dự Án

```text
EVBatteryRobot/
├── CHAY_WEBSITE.cmd             # Chạy một lần bấm, mở đúng URL
├── start.cmd                    # Chọn Python Launcher hoặc python trong PATH
├── launch.py                    # Kiểm tra server/cổng, bật ứng dụng, mở trình duyệt
├── app.py                       # HTTP API, CORS localhost, phiên độc lập
├── index.html                   # Trang vào cho Live Server / hướng dẫn file://
├── EVBatteryRobot.sln/.pyproj    # Solution và project Python Visual Studio
├── .vscode/launch.json          # Cấu hình debug VS Code
├── config/robot.json            # DH giả lập, offset, giới hạn khớp
├── robotics/
│   ├── model.py                 # Đọc và kiểm tra cấu hình
│   ├── kinematics.py            # FK, IK DLS, SO(3), lấy mẫu MOVL
│   └── simulation.py            # FSM, Quintic, JOB, FWD, TEACH, Jog
├── frontend/
│   ├── src/main.jsx             # Giao diện chính và vòng đời kết nối
│   ├── src/Workcell.jsx         # Scene Three.js / DH / quỹ đạo
│   ├── src/PendantTools.jsx     # JOB Monitor, TEACH, Jog, hỗ trợ kết nối
│   ├── src/api.js               # Handshake, Live Server fallback, hàng đợi API
│   ├── src/styles.css           # Theme SCADA, Dock/Float, responsive
│   ├── dist/                    # Bản build kèm sẵn, chạy offline
│   └── test/api.test.mjs         # Kiểm thử các đường kết nối frontend
├── tests/                       # Kiểm thử Python toán học, FSM, HTTP, CORS
└── docs/                        # Đối chiếu tài liệu, kiểm thử, giấy phép thư viện
```

## 🧪 Phát triển và kiểm thử

Chỉ cần Node.js khi sửa/build giao diện; không cần Node để chạy bản build đã kèm.

```powershell
cd frontend
npm ci
npm test
npm run build
cd ..
python -m unittest discover -s tests -v
python launch.py
```

Khi phát triển bằng Vite: terminal một `python app.py`; terminal hai vào `frontend`, chạy `npm run dev`. API được proxy về Python 8765.

**Kết quả hiện tại: 42 kiểm thử Python + 4 kiểm thử client API đạt.** Xem `docs/VALIDATION.md` để phân biệt kiểm thử tự động, kiểm tra trình duyệt và những phần chưa xác nhận.

## 📚 Tài liệu và phạm vi tham khảo

- **Nguồn chính:** `All_TN-Robot.pdf`, Thí nghiệm Kỹ thuật robot, ĐHBK TP.HCM, T8/2023. Các trang Teach Pendant, điều khiển máy tính và yêu cầu xây dựng DH/FK được đối chiếu trong `docs/REFERENCE.md`.
- **Tham khảo cách tổ chức tính năng/giao diện:** [KTROBOHK261](https://github.com/lequocthanh-tech/KTROBOHK261#-các-phân-hệ--tính-năng-kỹ-thuật-chính), chỉ phần “Các Phân Hệ & Tính Năng Kỹ Thuật Chính” và giao diện/nút điều khiển. Bản này áp dụng những ý tưởng phù hợp cho một trạm pin; không sao chép dây chuyền đa robot hoặc tự nhận đã triển khai các phân hệ vision/PLC/va chạm của repo.
- Framework được đóng gói kèm và giấy phép ở `docs/THIRD_PARTY_NOTICES.txt`.

## Giới hạn mô phỏng

Chỉ mô phỏng công đoạn bu lông trên bộ pin mô hình 400×300×80 mm, mặt trên cao 420 mm. Chưa có động lực học, lực/mô-men siết, ren vật lý, chứng nhận đường đi an toàn, điều khiển robot thật, camera hoặc dây chuyền sản xuất. IK số có thể không tìm được nghiệm dù tồn tại nghiệm; các tổ hợp DH/vị trí pin khác cần kiểm tra lại.

Các điểm TEACH lưu ở trình duyệt và origin đang dùng. Điểm của cổng Live Server 5500 không tự xuất hiện ở origin Python 8765; đó là cơ chế phân vùng localStorage của trình duyệt.

## Thư mục source đang sử dụng

Source chính và mọi thay đổi tiếp theo nằm tại `C:\Users\MinhThuan\Downloads\BTL Robot`.

URL test cố định: **http://127.0.0.1:5173/**. Server phát triển phải chạy từ chính thư mục này để F5/HMR nhận đúng source mới nhất.
