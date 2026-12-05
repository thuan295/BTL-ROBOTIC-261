<div align="center">

![BTL ROBOTIC 261 — Dây chuyền robot xử lý pin](docs/assets/overview.svg)

**Mô phỏng dây chuyền xử lý pin với ba robot 6 bậc tự do chạy song song.**

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-19-149ECA?logo=react&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js-3D-222222?logo=threedotjs&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-7-646CFF?logo=vite&logoColor=white)

[Giới thiệu](#giới-thiệu-tổng-quan) · [Chạy nhanh](#chạy-nhanh) · [Quy trình](#quy-trình-dây-chuyền) · [TEACH & lưu điểm](#teach--lưu-điểm) · [Tổ chức phần mềm](#cấu-trúc-tổ-chức-phần-mềm) · [Tài liệu](docs/README.md)

</div>

# BTL ROBOTIC 261 — Hệ thống mô phỏng 3D dây chuyền xử lý pin đa robot

## Giới thiệu tổng quan

**BTL ROBOTIC 261** là hệ thống mô phỏng ba chiều trên nền tảng web, tái hiện quá trình **cấp pin, định vị và kẹp chặt, lắp–siết bu lông, phân loại và xếp thành phẩm** trong một dây chuyền tự động. Mô hình tích hợp ba tay máy nối tiếp **EDU-6R, mỗi tay máy có 6 bậc tự do**, phối hợp đồng thời theo lịch chuyển động và tín hiệu liên động:

1. **Robot cấp phôi R3 — đầu công tác dạng kẹp:** gắp pin đã dừng tại cảm biến cuối băng tải, di chuyển qua các vị trí trung gian và đặt pin vào đồ gá định vị 3-2-1. Pin không đạt kết quả kiểm tra được cơ cấu đẩy loại đưa sang thùng lỗi.
2. **Robot lắp ráp R1 — đầu công tác vặn bu lông:** được gá ngược bên dưới đồ gá, thực hiện tiếp cận, lắp và siết các vị trí bu lông khi pin đã được định vị và kẹp chặt; hỗ trợ cấu hình 4, 6 hoặc 8 bu lông.
3. **Robot vận chuyển thành phẩm R2 — đầu công tác dạng kẹp:** tiếp nhận pin sau khi hoàn tất siết và mở đồ gá, đưa pin đến thùng thành phẩm và xếp theo các lớp. Việc đi vào vùng đồ gá phụ thuộc các điều kiện liên động với R1 và R3.

Phần mềm kết hợp **Python** để xử lý trạng thái mô phỏng, tính toán động học và điều phối chuyển động với **React + Three.js** để xây dựng giao diện giám sát, cảnh 3D và tay dạy ảo. **Vite** phục vụ phát triển và đóng gói frontend; khi sử dụng bản đã build, người dùng khởi chạy bằng máy chủ Python đi kèm.

Hệ thống phục vụ học tập và thực hành **động học thuận/ngược, chuyển động MOVJ/MOVL, dạy và lưu điểm, lập trình JOB, giám sát I/O và phối hợp nhiều robot**. Người dùng có thể vận hành dây chuyền tự động hoặc chuyển sang TEACH/JOB CODE để thực hành từng tay máy. Mô hình EDU-6R và các thiết bị là đối tượng mô phỏng; tài liệu thí nghiệm được dùng làm cơ sở tham chiếu về thuật ngữ, thao tác và quy trình.

## Cấu hình và chức năng các phân hệ

| Phân hệ | Chức năng chính |
|---|---|
| **Động học và chuyển động** | Mô hình DH, động học thuận/ngược, chuyển động MOVJ/MOVL, kiểm tra giới hạn khớp và tốc độ TCP. |
| **Điều phối dây chuyền** | Lập lịch song song cho ba robot, quản lý trạng thái pin và đồng bộ các làn băng tải–đồ gá–robot bằng tín hiệu liên động. |
| **Thiết bị và I/O** | Mô phỏng cảm biến, băng tải, cơ cấu loại pin, đầu kẹp, đồ gá, bộ cấp bu lông, trục vặn và thùng thành phẩm. |
| **Teach Pendant và JOB** | Jog theo hệ tọa độ, dạy/lưu điểm riêng cho từng robot, soạn và CHECK chương trình, chạy thử từng bước hoặc chạy JOB. |
| **Giám sát và kiểm tra vận hành** | Hiển thị cảnh 3D, góc khớp/TCP, trạng thái I/O, tiến trình các làn, cảnh báo và kiểm tra va chạm trước khi thực thi. |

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

## Cấu trúc tổ chức phần mềm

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
| **[Tài liệu thí nghiệm Kỹ thuật robot](docs/project-references/All_TN-Robot.pdf)** | **Tài liệu tham chiếu chính** — Bộ môn Điều khiển Tự Động, Trường ĐHBK TP.HCM, 08/2023. Cơ sở đối chiếu về vận hành robot công nghiệp, Teach Pendant, hệ tọa độ, lập trình JOB và phối hợp robot với Machine Controller qua I/O. |
| [Bắt đầu đọc từ đây](docs/README.md) | Chọn tài liệu theo mục đích sử dụng |
| [Hướng dẫn hệ thống](docs/HUONG-DAN-HE-THONG.md) | Vận hành, I/O, TEACH, JOB và xử lý sự cố |
| [Teach Pendant](docs/TEACH-PENDANT.md) | Các phím, chế độ, tốc độ, OT#1 và Machine Controller |
| [Hình học & tọa độ](docs/GEOMETRY-AND-COORDINATES.md) | DH, hệ quy chiếu và hình học mô hình |
| [Cấu trúc repository](docs/REPOSITORY-GUIDE.md) | Vai trò từng module, lựa chọn file và repo tham khảo |

<details>
<summary><b>Cập nhật giao diện mới nhất</b></summary>

- Bỏ các tấm hàng rào và cửa vàng trong suốt khỏi cảnh 3D; giữ logic liên động phía Python.
- Tăng chiều cao LCD, làm rõ màu chữ và ô nhập tên điểm.
- Gợi ý xuất hiện ngay cạnh nút đang rê chuột, tự ẩn sau 2 giây và ẩn khi nhấn/rời nút.
- Khi sát mép màn hình, gợi ý đổi phía và không tự bật lại khi con trỏ vẫn trên cùng nút.

</details>

> **Phạm vi:** mô phỏng học tập về hình học, động học và liên động. Kết quả cảm biến/lực siết NG là đầu vào mô phỏng. Không có lực kẹp, tải trọng, mô-men siết, PLC hay mạch an toàn thật. Tài liệu thí nghiệm gốc được đính kèm để tham chiếu; video và các tài liệu xuất sẵn khác không thuộc bộ mã nguồn chọn lọc này.
