<div align="center">

![BTL ROBOTIC 261 — Dây chuyền robot xử lý pin](docs/assets/overview.svg)

**Mô phỏng dây chuyền xử lý pin với ba robot 6 bậc tự do chạy song song.**

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-19-149ECA?logo=react&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js-3D-222222?logo=threedotjs&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-7-646CFF?logo=vite&logoColor=white)

[Chạy nhanh](#chạy-nhanh) · [Quy trình](#quy-trình-dây-chuyền) · [TEACH & lưu điểm](#teach--lưu-điểm) · [Cấu trúc code](#cấu-trúc-code) · [Tài liệu](docs/README.md)

</div>

## Hệ thống làm gì?

Pin đi qua cảm biến kiểm tra, được đưa vào đồ gá, lắp và siết bu lông rồi xếp vào thùng thành phẩm. Ba robot phối hợp bằng lịch song song và token liên động; pin lỗi được đẩy sang thùng loại.

| Robot | Công việc | Điểm cần quan sát |
|:---:|---|---|
| **R3** | Gắp pin từ cuối băng tải, cấp vào đồ gá | Cảm biến IN#1, đầu kẹp và vùng đồ gá |
| **R1** | Lắp và siết bu lông từ phía dưới đồ gá | Kẹp đồ gá, bộ cấp bu lông, trục vặn |
| **R2** | Gắp pin đã hoàn tất, xếp vào thùng | Đồ gá đã mở, R3 rời vùng, vị trí xếp thùng |

Có hai cách sử dụng: **AUTO dây chuyền** để theo dõi toàn bộ quy trình, và **TEACH / JOB CODE** để điều khiển, dạy điểm, viết chương trình cho từng robot.

## Chạy nhanh

**Cần:** Python 3.11+ và trình duyệt có WebGL. Bản frontend đã build được giữ trong repo; chỉ sử dụng mô phỏng thì không cần cài Node.js.

```bash
git clone https://github.com/thuan295/BTL-ROBOTIC-261.git
cd BTL-ROBOTIC-261
python tools/launch.py
```

Trên Windows có thể nhấp đúp **[CHAY_WEBSITE.cmd](CHAY_WEBSITE.cmd)**. Giữ cửa sổ Python mở. Địa chỉ mặc định là `http://127.0.0.1:8765/`; nếu bận, launcher chọn cổng khác trong 8765–8784.

> Khi cập nhật source: đóng Python cũ, chạy lại launcher rồi nhấn **Ctrl + F5**. Website cần API Python; GitHub Pages hoặc máy chủ file tĩnh không thay thế backend.

## Quy trình dây chuyền

```mermaid
flowchart LR
    A["Băng tải vào"] --> B{"Kiểm tra pin"}
    B -->|Lỗi| N["Đẩy loại → thùng lỗi"]
    B -->|Đạt| C["IN#1: pin tại điểm dừng"]
    C --> D["R3: gắp và cấp pin"]
    D --> E["Đồ gá kẹp"]
    E --> F["R1: lắp và siết bu lông"]
    F --> G["Đồ gá mở"]
    G --> H["R2: gắp thành phẩm"]
    H --> I["Xếp thùng"]
    style D fill:#fff0d3,stroke:#c48e27,color:#382500
    style F fill:#dfefff,stroke:#3982b9,color:#102c48
    style H fill:#d9f5ee,stroke:#269986,color:#123e34
```

*Sơ đồ thể hiện đường đi của pin. Trong thực thi, các robot có thể làm việc đồng thời với các pin khác nhau theo liên động.*

1. Chọn **PLAY / AUTO**, vào **SETUP** chọn 4, 6 hoặc 8 bu lông.
2. Vào **DATA → Khôi phục cảnh mô phỏng** nếu đã chạy hoặc đã TEACH.
3. Chọn kết quả kiểm tra cho pin kế tiếp: **Đạt / Lỗi**.
4. Nhấn **CHECK IK + VA CHẠM** và chờ kiểm tra hoàn tất.
5. Nhấn **SERVO READY → chọn SPEED → START**.
6. Theo dõi **JOB / SEQUENCE MONITOR**, I/O, số pin và takt trong bảng dây chuyền.

| Điều khiển | Hành vi |
|---|---|
| **HOLD → START** | Tạm dừng và tiếp tục từ tiến độ đang giữ |
| **FWD** | AUTO chạy tới ranh giới đoạn kế tiếp rồi HOLD |
| **STOP** | Kết thúc lượt chạy, giữ phôi; khôi phục cảnh và CHECK trước khi chạy lại AUTO |
| **E-STOP** | Dừng khẩn, Servo OFF; RESET không tự bật Servo |
| **Cửa / màn sáng** | Dừng bảo vệ W04; khôi phục điều kiện, xác nhận an toàn rồi START |

## TEACH & lưu điểm

```mermaid
flowchart LR
    T["Chọn TEACH + R1/R2/R3"] --> R["READY + giữ ENABLE"]
    R --> J["Jog tới tư thế"]
    J --> P["Đặt tên → TEACH vị trí hiện tại"]
    P --> C["EDIT/CODE: gọi Pxxx trong JOB"]
    C --> K["Lưu .jbi → CHECK"]
    K --> V["Thử FWD / TEST START"]
    V --> S["PLAY → READY → START"]
```

- Mỗi robot có bộ điểm **P000–P019** riêng. `P000` của R1 khác `P000` của R2/R3.
- Giữ **Space/ENABLE** để jog sau READY; nhả ENABLE thì chuyển động dừng và Servo tắt.
- Điểm lưu trong **trình duyệt**, JOB `.jbi` lưu trong **robot_programs/**. Chuyển máy cần bảo quản cả hai; file JOB không chứa đủ dữ liệu điểm.
- TEST START trong TEACH cần **READY + ENABLE + INTER LOCK + giữ TEST START**.
- AUTO dùng lịch dây chuyền đã lập sẵn. Điểm tự dạy được gọi trong JOB riêng, không tự thay thế lịch AUTO.

Xem [hướng dẫn Teach Pendant](docs/TEACH-PENDANT.md) và [hướng dẫn đầy đủ, phần 8–13](docs/HUONG-DAN-HE-THONG.md).

## Cấu trúc code

```text
BTL-ROBOTIC-261/
│
├── app.py                    ← API Python + phục vụ giao diện đã build
├── CHAY_WEBSITE.cmd           ← Mở hệ thống trên Windows
├── CHAY_TEST.cmd              ← Chế độ phát triển Python + Vite
│
├── frontend/                 GIAO DIỆN
│   ├── src/                  React, cảnh Three.js, tay dạy, CSS
│   ├── public/               Tài nguyên tĩnh
│   ├── test/                 Kiểm thử frontend
│   ├── dist/                 Bản build để chạy ngay
│   └── package-lock.json     Phiên bản thư viện đã khóa
│
├── robotics/                 ĐIỀU KHIỂN & MÔ PHỎNG
│   ├── core/                 FK/IK, hệ tọa độ, giới hạn, timing
│   ├── cell/                 Dây chuyền, thiết bị, lịch và va chạm
│   ├── pendant/              Logic tay dạy
│   └── inform/               Đọc, CHECK và chạy JOB
│
├── config/                   DH, tốc độ, thiết bị và lịch đã thẩm định
├── robot_programs/           JOB .jbi mẫu và JOB người dùng lưu
├── tests/                    Kiểm thử Python
├── tools/                    Launcher, dev, validator, smoke HTTP
└── docs/                     Hướng dẫn, sơ đồ và bằng chứng kiểm chứng
```

### Tìm đúng file để chỉnh sửa

| Muốn xem hoặc sửa | Bắt đầu tại |
|---|---|
| Khung giao diện, các chế độ và bàn phím pendant | [Factory.jsx](frontend/src/Factory.jsx) |
| Cảnh dây chuyền ba robot | [BatteryLineScene.jsx](frontend/src/BatteryLineScene.jsx) |
| Mô hình cơ khí robot | [IndustrialRobot.js](frontend/src/IndustrialRobot.js) |
| Jog, nhập tọa độ, dạy và lưu điểm | [ManualTeach.jsx](frontend/src/ManualTeach.jsx) |
| JOB editor | [RobotCode.jsx](frontend/src/RobotCode.jsx) |
| Gợi ý khi rê chuột | [ControlHelp.jsx](frontend/src/ControlHelp.jsx) |
| Màu sắc và bố cục | [factory.css](frontend/src/factory.css), [styles.css](frontend/src/styles.css) |
| Kết nối frontend ↔ Python | [api.js](frontend/src/api.js), [app.py](app.py) |
| Chu trình, quyền sở hữu pin và liên động | [battery_line.py](robotics/cell/battery_line.py), [line_schedule.py](robotics/cell/line_schedule.py) |
| FK/IK, giới hạn chuyển động | [kinematics.py](robotics/core/kinematics.py), [limits.py](robotics/core/limits.py) |
| DH và thông số thiết bị | [robot.json](config/robot.json), [battery_line.json](config/battery_line.json) |

### Luồng dữ liệu

```mermaid
flowchart LR
    U["Thao tác người dùng"] --> FE["React / HMI / Pendant"]
    FE --> API["api.js → HTTP API"]
    API --> BE["Python: BatteryLine / Pendant / JOB"]
    CF["config + JOB + điểm dạy"] --> BE
    BE --> SN["Snapshot JSON"]
    SN --> FE
    FE --> SC["Three.js / Bảng trạng thái"]
```

Đọc thêm [bản đồ repository và đối chiếu kiến trúc](docs/REPOSITORY-GUIDE.md). `Factory.jsx` đang dùng **BatteryLineScene.jsx**; file `FactoryScene.jsx` riêng là cảnh trạm cũ.

## Phát triển & kiểm thử

Để sửa frontend, cần Node.js phù hợp với Vite 7: **20.19+ hoặc 22.12+**.

```bash
cd frontend
npm ci
npm test
npm run build
```

Sau đó quay lại thư mục gốc và chạy `python tools/dev.py` để dùng Vite HMR, hoặc mở `CHAY_TEST.cmd` trên Windows.

```bash
# Toàn bộ kiểm thử Python; phần trạm cũ có thể mất nhiều thời gian
python -B -m unittest discover -s tests

# HTTP API + dây chuyền + TEACH qua server cục bộ tạm
python -B tools/smoke_battery_line_http.py

# Tính lại lịch 4/6/8 bu lông, kiểm tra và ghi cache (có thể tốn vài phút)
python -B tools/validate_battery_line.py
```

Khi sửa giao diện, sửa trong **frontend/src/** rồi build; `dist/` là đầu ra. Khi sửa DH, tốc độ hoặc logic điều khiển, cần kiểm chứng lại lịch; không sửa cache để ép CHECK đạt.

## Tài liệu

| Tài liệu | Nội dung |
|---|---|
| [Bắt đầu đọc từ đây](docs/README.md) | Chọn tài liệu theo mục đích sử dụng |
| [Hướng dẫn hệ thống](docs/HUONG-DAN-HE-THONG.md) | Vận hành, I/O, TEACH, JOB và xử lý sự cố |
| [Teach Pendant](docs/TEACH-PENDANT.md) | Các phím, chế độ, tốc độ, OT#1 và Machine Controller |
| [Hình học & tọa độ](docs/GEOMETRY-AND-COORDINATES.md) | DH, hệ quy chiếu và hình học mô hình |
| [Cấu trúc repository](docs/REPOSITORY-GUIDE.md) | Vai trò từng module, lựa chọn file và repo tham khảo |
| [Kiểm tra bản GitHub](docs/GITHUB-VALIDATION.md) | Những gì thực sự đã chạy/đạt, kèm phạm vi |
| [Báo cáo kiểm chứng hệ thống](docs/VALIDATION.md) | Chứng nhận lịch, tốc độ, takt và giới hạn mô phỏng |

<details>
<summary><b>Cập nhật giao diện mới nhất</b></summary>

- Bỏ các tấm hàng rào và cửa vàng trong suốt khỏi cảnh 3D; giữ logic liên động phía Python.
- Tăng chiều cao LCD, làm rõ màu chữ và ô nhập tên điểm.
- Gợi ý xuất hiện ngay cạnh nút đang rê chuột, tự ẩn sau 2 giây và ẩn khi nhấn/rời nút.
- Khi sát mép màn hình, gợi ý đổi phía và không tự bật lại khi con trỏ vẫn trên cùng nút.

</details>

> **Phạm vi:** mô phỏng học tập về hình học, động học và liên động. Kết quả cảm biến/lực siết NG là đầu vào mô phỏng. Không có lực kẹp, tải trọng, mô-men siết, PLC hay mạch an toàn thật. PDF/video và tài liệu xuất sẵn không thuộc bộ mã nguồn chọn lọc này.
