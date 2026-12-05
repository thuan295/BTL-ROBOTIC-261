# Kiểm chứng bản EDU-6R v2.0.0

Ngày kiểm tra: **30/11/2026**, Asia/Saigon. Source và ZIP này gồm Python + React/Three.js, không phải hệ thống robot thật.

## 1. Lỗi kết nối được xác định

Người dùng xác nhận mở HTML trực tiếp hoặc dùng Live Server. Bản cũ gọi `/api` tương đối nhưng chỉ Python mới cung cấp API. Tại thời điểm điều tra không có server ở 8765/5173. Hai điều kiện này giải thích lỗi không kết nối/Failed to fetch khi giao diện được mở ngoài server Python.

Bản v2 bổ sung launcher, nhận diện API, fallback localhost cho Live Server, CORS/preflight giới hạn localhost, assets tương đối, thông báo có hướng xử lý và thử lại tự động.

## 2. Kiểm thử tự động

| Nhóm | Kết quả |
| --- | --- |
| `python -m unittest discover -s tests -v` | **27/27 PASS**, Python 3.14.4 |
| `npm test` | **4/4 PASS**, Node.js 24.15.0 |
| `npm run build` | **PASS**, Vite 7.3.8 |
| FK, RPY, IK vị trí + hướng, góc pi, mục tiêu không tìm được nghiệm | PASS |
| Tháo/lắp 4/6/8 bu lông, yaw pin ±15°, không chạy một phần JOB lỗi | PASS |
| HOLD/tiếp tục, Servo OFF, STOP phần còn lại, E-stop/Reset | PASS |
| FWD dừng sau đúng một bước và START tiếp tục | PASS |
| MOVL đường đại diện | Sai lệch ngang đường TCP <0,5 mm, đích trong dung sai IK |
| BASE Z+ và TOOL Z+ tại Home | Chuyển động khác chiều như hình học hệ dụng cụ |
| TEACH, đổi tên, gọi điểm, xóa, nạp lại | PASS; mã P giữ nguyên qua nạp lại và không chấp nhận mã trùng |
| Live Server CORS OPTIONS/POST và phiên riêng | HTTP thật PASS |
| Origin ngoài localhost / origin null | Từ chối HTTP 403 |
| Launcher nhận đúng app, phiên bản và instance project | PASS qua health check |
| Client API cùng origin / static-origin fallback / file:// / lỗi mạng / HTTP 400 | PASS qua kiểm thử client |

## 3. Đã kiểm tra trực tiếp trên trình duyệt

- Mở **http://127.0.0.1:5500/frontend/dist/index.html** trên server tĩnh cổng 5500 và kết nối thành công Python **http://127.0.0.1:8765**. Readout và mô hình hiển thị.
- CHECK IK tạo danh sách 25 bước cho sáu bu lông mà không tự chạy.
- FWD chạy xong bước 000 rồi HOLD, đúng dòng highlight; Tiếp tục hoàn tất chu trình **6/6 bu lông** và về Home.
- TEACH lưu “Home kiểm tra”; tải lại trang vẫn phục hồi được điểm và mặc định Servo OFF.
- Đã bấm Dock/Float và quay lại Dock, thấy cùng một tay cầm; chưa kiểm tra thao tác kéo Float trên mọi thiết bị.
- TOOL Z+ bước 5 mm tại Home: Z readout từ khoảng 555,7 xuống 550,7 mm.
- Bật DH 0–6, chuyển theme sáng/tối và quan sát thay đổi giao diện.
- Đã dừng server Python khi server tĩnh vẫn chạy: trang hiển thị hướng dẫn CHAY_WEBSITE.cmd. Sau khi bật Python lại, trang tự kết nối, khởi tạo phiên với Servo OFF.
- Mở **http://127.0.0.1:5500/**: index ở thư mục gốc nạp bản build qua iframe và kết nối Python online.
- Quan sát bố cục desktop 1440×1000 và mobile 390×844; DOM không tràn ngang. Đã tách JOB Monitor để tránh khoảng trống bên trong bảng điều khiển.
- Những lần kiểm tra bản đầu trước nâng cấp cũng đã xác nhận E-stop/Reset, thao tác Joint J1=10°, Cartesian IK tới X≈630 mm và hai JOB 4/4. Sau nâng cấp, các quy tắc này tiếp tục được bộ kiểm thử Python bao phủ.

Khi mở qua server tĩnh, phép dò `/api/health` ở origin tĩnh có thể trả 404 trước khi client tìm đúng Python 8765. Đây là bước nhận diện, không phải lỗi nghiệp vụ hay mất kết nối còn tồn tại.

## 4. Giới hạn bằng chứng

- Trình duyệt công cụ kiểm thử không cho điều hướng `file://`; không vượt qua chính sách này. Hướng dẫn khi mở file trực tiếp được kiểm tra qua source HTML và unit test client, chưa được mở thực qua trình duyệt kiểm thử.
- Chưa mở/debug solution bằng Visual Studio thực tế. XML và đường dẫn các module được kiểm tra; cần workload Python development.
- Không có chứng cứ robot thật, lực siết, va chạm, hiệu chuẩn, tải trọng hoặc hệ thống tham khảo KTROBOHK261 đang chạy đúng mọi tính năng. Repo đó được đọc theo phạm vi README và UI/nút nhấn do người dùng yêu cầu.
- Không kiểm tra mọi DH/pose pin/trình duyệt/GPU. MOVL là lấy mẫu IK, không phải bảo đảm đường thẳng giải tích cho mọi cấu hình.
- React 19.3.1, Three.js 0.181.2 đóng gói offline. Vite còn advisory chunk Three.js >500 kB trước gzip; build thành công.

Các server kiểm thử được dừng sau kiểm tra. Để sử dụng, nhấp đúp CHAY_WEBSITE.cmd và giữ cửa sổ server mở.


## Bản v3 — hai robot và bàn nâng

Ngày 30/11/2026: 31 kiểm thử Python + 4 kiểm thử client API đạt; npm run build đạt. Kiểm thử mới trong tests/test_station.py đi hết 12 bước và kiểm tra quyền sở hữu pin, bu lông, HOLD/Servo OFF, E-stop và khóa lệnh riêng. Trình duyệt xác nhận scene WebGL và chuẩn bị/Servo/START/HOLD; chưa quan sát đầy đủ chu kỳ bằng trình duyệt. Xem README mục v3 để biết giới hạn mô phỏng.


## Giao diện cơ khí / Teach Pendant — 30/11/2026

- Đã render và đọc hình PDF trang 3, 6, 8, 56; đối chiếu thêm ảnh trang 5, 54. Bảng đối chiếu ở UI-REFERENCE.md.
- 33 kiểm thử Python và 4 kiểm thử client API đạt. Hai kiểm thử mới xác nhận FWD/HOLD giữa các công đoạn và tọa độ WORLD theo frame của R1/R2.
- Sau khi chỉnh điểm đỗ và đường rút R2, chạy lại cả 6 kiểm thử trạm: đạt; có khẳng định R2 đã về điểm đỗ trước công đoạn nâng pin và lắp bu lông.
- Build Vite của model robot cơ khí, scene xưởng và HMI đạt.
- Browser localhost 5173: đọc được Python online; model mới hiển thị cả ở xưởng và thí nghiệm R1; chọn R1/R2 đổi số đọc; preset Cận robot hoạt động; kiểm tra theme sáng/tối và bố cục 720 px. Tại viewport mặc định 1280 px, không phát hiện tràn ngang (scrollWidth 1265 <= innerWidth 1280).
- Đã kiểm tra CHECK IK, Servo ON, FWD dừng ở công đoạn tiếp theo và hiển thị HOLD; tab JOB hiển thị danh sách thực thi; E-stop chuyển Servo OFF và báo dừng khẩn.
- Đã quan sát một chu kỳ đầy đủ tới HOÀN TẤT trong trình duyệt: pin cũ ở giá trả, pin mới trên xe, bàn nâng hạ. Đường rút về điểm đỗ R2 được bổ sung sau lượt quan sát này và đã qua kiểm thử Python; ghi nhận lượt trình duyệt cuối bên dưới.
- Các ảnh/mô hình không chứng minh khả năng chịu tải, va chạm, thông số hãng hoặc an toàn máy thật. Đây là mô hình EDU-6R, không phải CAD MotoMINI.


Lượt trình duyệt cuối đã chạy tới HOÀN TẤT sau chỉnh đường rút R2: xác nhận J1 R2=-90°, J2–J6=0 trong lúc R1 lắp; cuối chu kỳ PACK-OLD ở giá trả, PACK-NEW trên xe và bàn nâng 0%. Đã kiểm tra ảnh toàn trang. Phát hiện callback ResizeObserver cũ khi đổi màn hình và thêm guard hủy; chỉ mount một chế độ 3D tại một thời điểm. Sửa phép cuộn JOB để dòng thực thi nằm trong vùng danh sách.

Sau sửa thu hồi scene: đã chuyển Xưởng → Thí nghiệm R1 → Xưởng trên browser; DOM có đúng 1 canvas, không có WebGL error và không ghi nhận console error mới. Trang bàn giao ở Sẵn sàng, Servo OFF.


## Teach Pendant / JOB code

37 kiểm thử Python và 4 kiểm thử frontend API đạt; build Vite đạt. Đã gọi API thật để chuyển code và CHECK R2. Trình duyệt đã mở JOB CODE, nạp danh sách file, CHECK, bật Servo, START chạy MAIN đến hoàn tất và lưu WEB_DEMO.jbi vào thư mục robot_programs. Đã tắt Servo sau kiểm tra. Chưa kiểm chứng JBI controller thật; danh sách lệnh giới hạn ở robot_programs/README.md.


## Một Teach Pendant theo ảnh người dùng

Browser xác nhận .tp-device=1, canvas=1, button ngoài khung=0 trong PLAY/TEACH/CODE. Đã kiểm tra nhập Joint/Cartesian, SETUP, phím S+ (J1 đạt 1°), chuyển CODE, DISPLAY đổi góc nhìn và thả nổi/ghim. Thông báo lỗi đưa vào LCD. Lần này chỉ refactor frontend; backend giữ nguyên.
