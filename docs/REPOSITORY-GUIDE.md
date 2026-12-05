# Cấu trúc repository và frontend

Bản chọn lọc từ `BTL Robot final`, ngày 05/12/2026, phiên bản 4.3.0. Thư mục nguồn gốc được giữ nguyên; việc chuẩn bị GitHub thực hiện trong checkout Git riêng.

## Thành phần được đưa lên

```text
BTL-ROBOTIC-261/
├── app.py                       # HTTP API theo phiên + phục vụ frontend đã build
├── CHAY_WEBSITE.cmd              # Khởi chạy bản dùng thông thường
├── CHAY_TEST.cmd                 # Chế độ phát triển: Python + Vite
├── requirements.txt             # Backend chỉ dùng thư viện chuẩn Python
├── config/
│   ├── robot.json               # DH, giới hạn khớp/TCP, tốc độ tay
│   ├── battery_line.json        # Thời gian và thông số thiết bị mô phỏng
│   └── battery_line_routes.json # Lịch song song và chứng nhận đã tính
├── robotics/
│   ├── core/                    # FK/IK, tọa độ, giới hạn và hồ sơ chuyển động
│   ├── cell/                    # Dây chuyền, thiết bị, lịch, liên động, va chạm
│   ├── pendant/                 # Trạng thái và điều khiển tay dạy
│   └── inform/                  # Đọc, CHECK và thực thi JOB
├── frontend/
│   ├── src/                     # React, Three.js và CSS có thể chỉnh sửa
│   ├── public/                  # Tài nguyên tĩnh
│   ├── test/                    # Test frontend bằng Node.js
│   ├── dist/                    # Bản build để chạy ngay bằng Python
│   ├── package.json
│   ├── package-lock.json        # Cài lại bằng npm ci
│   └── vite.config.js
├── robot_programs/              # JOB .jbi mẫu
├── tests/                       # Kiểm thử Python của BTL Robot
├── tools/                       # Khởi chạy, dev, validator, smoke HTTP, dựng Word hiện tại
└── docs/                        # Bắt đầu từ docs/README.md; banner/sơ đồ trong assets/
```

File `battery_line_routes.json` chiếm phần lớn dung lượng repository. File này được giữ để CHECK dây chuyền ba robot dùng lại lịch đã thẩm định, tránh tính lại va chạm tốn thời gian. Không sửa các số liệu trong cache để ép CHECK đạt. Chứng nhận phụ thuộc mã nguồn/cấu hình; thay đổi liên quan phải kiểm chứng lại. `.gitattributes` giữ nguyên byte của mã `robotics/` vì chữ ký lịch băm trực tiếp nội dung Python, bao gồm kiểu xuống dòng.

## Frontend hiện tại: đọc file nào trước

| Vai trò | File |
|---|---|
| Khởi tạo React, kết nối và cập nhật trạng thái | `frontend/src/main.jsx` |
| HTTP API, phiên, kiểm tra phiên bản, lệnh ưu tiên | `frontend/src/api.js` |
| Khung HMI, chọn chế độ và robot, bàn phím tay dạy | `frontend/src/Factory.jsx` |
| Cảnh dây chuyền 3 robot đang dùng | `frontend/src/BatteryLineScene.jsx` |
| Hình học và cập nhật mô hình robot | `frontend/src/IndustrialRobot.js` |
| Bảng dây chuyền, sequence monitor, I/O, Machine Controller | `frontend/src/LinePanel.jsx` |
| Jog/dạy điểm, tọa độ và dữ liệu tay dạy | `ManualTeach.jsx`, `PendantTools.jsx`, `CoordinatePanel.jsx`, `PendantData.jsx` trong `frontend/src/` |
| Soạn và kiểm tra JOB | `frontend/src/RobotCode.jsx`, `frontend/src/jobEditor.js` |
| Bố cục, màu sắc, trạng thái hiển thị | `frontend/src/styles.css`, `frontend/src/factory.css` |

`Factory.jsx` đang import `BatteryLineScene.jsx` dưới tên `FactoryScene`. File riêng `frontend/src/FactoryScene.jsx` là cảnh trạm hai robot cũ, không phải cảnh dây chuyền đang được import. `Workcell.jsx` phục vụ nhánh giao diện robot đơn. Chúng được giữ cùng mã hiện tại để không lược bỏ các chế độ/nguồn hữu ích khi bảo trì.

Luồng dữ liệu: thao tác React → `api.js` → `app.py` → `BatteryLine`/Pendant/JOB → snapshot JSON → React và cảnh Three.js. Động học và liên động chạy bằng Python; cảnh 3D thể hiện trạng thái từ backend. Các tấm hàng rào vàng và cửa vàng đã được bỏ khỏi lớp hiển thị; hình học va chạm và tín hiệu liên động phía Python vẫn được giữ.

## Khảo sát cách tổ chức repository tham khảo

Đối chiếu README và cây thư mục của hai repository ngày 05/12/2026. Khảo sát tập trung vào cách giới thiệu, phân nhóm chức năng, trình bày cấu trúc và hướng dẫn vận hành; không phải kiểm chứng các tính năng của hai ứng dụng trong trình duyệt.

| Repository | Cách tổ chức quan sát được | Cách áp dụng vào phần tài liệu BTL ROBOTIC 261 |
|---|---|---|
| [KTROBOHK261](https://github.com/lequocthanh-tech/KTROBOHK261) | Mở đầu bằng mô tả ứng dụng và vai trò ba robot, tiếp theo là phân hệ kỹ thuật, cây thư mục, khởi chạy và kịch bản vận hành. Module JavaScript được chia theo `kinematics`, `robots`, `hardware`, `hmi-scada`, `physics`, `vision`, `scene` và các nhóm chức năng khác. | Bổ sung phần giới thiệu tổng quan, mô tả lần lượt R3/R1/R2, gom chức năng theo phân hệ rồi mới trình bày vận hành và tổ chức phần mềm. |
| [Web3D_4Robot_RotaryCell](https://github.com/phamvietqn0810/Web3D_4Robot_RotaryCell) | README đi từ tóm tắt dây chuyền tới khởi chạy, vận hành, giao diện, TEACH, cấu trúc thư mục và xử lý sự cố. Mã chia `js/control`, `js/kinematics`, `js/robots`, `js/scene`, `js/ui`, `js/utils`, `js/vision`; CSS được tách theo vai trò. | Giữ sơ đồ trình tự và luồng TEACH; trình bày hướng dẫn theo từng tác vụ, giải thích trách nhiệm các thư mục trong cây cấu trúc. |

BTL ROBOTIC 261 giữ kiến trúc React/Three.js kết hợp API Python và cấu hình EDU-6R. Những thông số, thương hiệu robot, 60 FPS, thị giác máy, PLC hoặc giao tiếp mạng được mô tả trong repo tham khảo không được đưa vào README như tính năng của BTL ROBOTIC 261. Phần mô tả dự án được đối chiếu với hướng dẫn và mã hiện tại; tài liệu thí nghiệm gốc là nguồn tham chiếu chính về thuật ngữ và quy trình.

## File không tải lên

- `frontend/node_modules`, `__pycache__`, `.venv`, log, `.dev`, cấu hình IDE/agent riêng của máy.
- PDF bổ trợ, video phòng thí nghiệm, Word xuất sẵn và ảnh tài liệu cũ. Riêng `docs/project-references/All_TN-Robot.pdf` được đính kèm làm tài liệu tham chiếu chính.
- `config/cell_routes.json`: cache trạm hai robot cũ không còn khớp chữ ký mã nguồn hiện tại (kiểm tra `cell_plan.compiled` cho 4/6/8 bu lông đều không dùng được cache). Mã nguồn trạm cũ vẫn giữ; nếu chạy chế độ/test liên quan, phần mềm phải tự tính lại tuyến. Cache dây chuyền ba robot hiện tại được giữ và đã qua smoke HTTP.
- Các công cụ xuất/chụp tài liệu cũ; giữ `tools/build_detailed_manual.py` dùng Markdown hiện tại (cần `python-docx` nếu muốn xuất Word).
- Các nguồn tham chiếu dạng văn bản trong `docs/project-references` chỉ phục vụ đối chiếu; không phải bộ test độc lập. PDF bổ trợ/video cần được cung cấp riêng khi cần tra cứu; tài liệu chính `All_TN-Robot.pdf` đã có trong repository. Manifest là thông tin bản đầy đủ, không khẳng định các file nhị phân đó có trong repository.

## Chạy sau khi clone

Cần Python 3.11+ và trình duyệt có WebGL. Chạy `python tools/launch.py` hoặc nhấp đúp `CHAY_WEBSITE.cmd`; launcher mặc định dùng cổng 8765 và tìm cổng khác nếu bận. Giữ cửa sổ Python mở.

Để sửa frontend, cài Node.js phù hợp với Vite 7 (20.19+ hoặc 22.12+), rồi chạy:

```text
cd frontend
npm ci
npm test
npm run build
```

Muốn Vite HMR, quay lại thư mục gốc rồi chạy `python tools/dev.py` hoặc `CHAY_TEST.cmd`. Không dùng `python -m http.server` thay cho API Python. GitHub lưu mã nguồn; chưa cấu hình xuất bản một website hoạt động trên GitHub Pages.

Kiểm thử mã hiện tại: `python -B -m unittest discover -s tests`. Kiểm tra HTTP đầy đủ: `python -B tools/smoke_battery_line_http.py`. Tính lại và ghi chứng nhận: `python -B tools/validate_battery_line.py` (có thể tốn vài phút). Test mô phỏng không phải bằng chứng robot/PLC thật hoạt động.
