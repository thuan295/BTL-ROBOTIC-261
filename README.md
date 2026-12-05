# EDU-6R — Dây chuyền robot xử lý pin · v4.3.0

Mô phỏng học tập một dây chuyền xử lý bộ pin với ba robot 6 bậc EDU-6R chạy song song:

1. Băng tải đưa pin qua cảm biến kiểm tra.
2. Pin dừng trước chặn cuối băng nhờ cảm biến quang điểm dừng (IN#1).
3. R3 gắp pin đặt vào đồ gá 3-2-1 có xi lanh kẹp.
4. R1, gá ngược dưới đồ gá, lắp và siết bu lông bằng tô vít cấp bu lông tự động.
5. R2 gắp thành phẩm xếp chồng vào thùng.

Pin lỗi bị cơ cấu đẩy loại vào thùng lỗi. Hướng dẫn đầy đủ: [docs/HUONG-DAN-HE-THONG.md](docs/HUONG-DAN-HE-THONG.md). Thao tác tay dạy: [docs/TEACH-PENDANT.md](docs/TEACH-PENDANT.md). Kết quả kiểm chứng: [docs/VALIDATION.md](docs/VALIDATION.md).


## Mã nguồn trên GitHub

Bản chọn lọc từ **BTL Robot final**, cập nhật ngày 05/12/2026. Bao gồm thay đổi bỏ các tấm hàng rào và cửa vàng trong suốt khỏi cảnh 3D; logic liên động và kiểm tra va chạm vẫn giữ nguyên.

- [Cấu trúc mã nguồn, frontend và đối chiếu repo tham khảo](docs/REPOSITORY-GUIDE.md).
- [Kết quả kiểm tra bản tải lên: 35 test backend, 18 test frontend, build và API](docs/GITHUB-VALIDATION.md).
- Có sẵn `frontend/dist` để chạy bằng Python, không cần cài Node.js khi chỉ sử dụng.
- Khi sửa giao diện: `cd frontend`, chạy `npm ci`, rồi `npm run build`.
- Mô phỏng cần API Python; GitHub Pages hoặc Live Server chỉ phục vụ file tĩnh không thay thế backend.
- PDF/video tham chiếu, Word xuất sẵn, ảnh tài liệu cũ, thư viện cài đặt và dữ liệu tạm không nằm trong bản tải lên này.

## Khởi chạy

Nhấp đúp **CHAY_WEBSITE.cmd** và giữ cửa sổ Python mở. Địa chỉ mặc định là http://127.0.0.1:8765/; nếu cổng bận, bộ khởi chạy chọn cổng khác trong khoảng 8765–8784.

Có thể chạy `python tools/launch.py` thay cho file .cmd. Backend chỉ cần Python 3.11+ (thư viện chuẩn); `frontend/dist` là bản build sẵn.

Sau khi cập nhật lên 4.3.0, đóng Python cũ rồi chạy lại. Giao diện 4.3.0 từ chối backend cũ.

## Chạy dây chuyền

1. **PLAY → SETUP**: chọn 4/6/8 bu lông.
2. **DATA → Khôi phục cảnh** (nếu đã chạy).
3. Chọn kết quả cảm biến kiểm tra cho pin kế tiếp.
4. **CHECK IK + VA CHẠM**.
5. **SERVO READY → START**.

SEQUENCE MONITOR (menu JOB) hiện năm làn CONV/R3/FIX/R1/R2 và tín hiệu mỗi làn đang chờ. Bảng dưới cảnh 3D hiện takt, năng suất, các nút cửa an toàn, màn sáng, đổi thùng và mô phỏng lực siết NG.

| Lệnh | Tác dụng |
|---|---|
| HOLD | Đóng băng mọi làn; START tiếp tục |
| FWD | Chạy tới ranh giới đoạn kế tiếp của bất kỳ làn nào rồi HOLD |
| STOP | Kết thúc chu trình, giữ phôi; chạy lại cần Khôi phục cảnh + CHECK |
| E-STOP | Servo OFF cả ba robot, trục vặn dừng; RESET không tự bật Servo |
| Mở cửa / che màn sáng | Dừng bảo vệ W04; đóng lại, XÁC NHẬN AN TOÀN rồi START |

Cảnh báo:

| Mã | Ý nghĩa |
|---|---|
| W01 | Pin lỗi, bị loại |
| W02 | Lực siết NG → HOLD, START để siết lại |
| W03 | Thùng đầy, R2 chờ đổi thùng |
| W04 | Dừng bảo vệ |
| W05 | TEACH/CODE: không mở kẹp vì pin chưa nằm trên chỗ đỡ |

## Có gì mới trong v4.3

### Tốc độ

- Giới hạn khớp lấy theo All_TN-Robot.pdf tr.4, Bảng 1: S/L 315 °/s, U 420 °/s, R/B/T 600 °/s.
- Thêm giới hạn TCP:
  - MOVL tối đa 1000 mm/s;
  - MOVJ ≤ 2000 mm/s;
  - TEACH ≤ 250 mm/s.
- Gia tốc là giả định vì Bảng 1 không có, và được ghi rõ trong `config/robot.json`.
- Hồ sơ thời gian được chứng nhận, kể cả khi đổi SPEED giữa chừng.

### Song song

- Ba robot chạy đồng thời, liên động bằng token: pin tại điểm dừng, R3 nhấc pin, đồ gá trống, đã kẹp, siết xong, đã mở kẹp, R3 rời vùng.
- CHECK chứng nhận mọi cặp đoạn có thể chạy cùng lúc không va chạm, với mọi SPEED/HOLD (`robotics/cell/concurrency.py`).

### Thiết bị mới

- Cảm biến quang điểm dừng và chặn cuối băng.
- Đồ gá định vị 3-2-1 với hai xi lanh kẹp có cảm biến hành trình.
- Đóng/mở kẹp robot có thời gian.
- Bộ cấp bu lông và trục vặn tiến theo bước ren.
- Thùng thành phẩm xếp 3 lớp, có đổi thùng.
- Hàng rào, cửa an toàn và màn sáng.
- Bảng I/O IN#1–8 dẫn TN tr.21/26.
- Thông số thiết bị trong `config/battery_line.json`.

### Sửa logic vật lý

- Bu lông chỉ lắp/siết một lượt; bản cũ tháo rồi lắp lại.
- Pin dừng ở cảm biến thay vì chồi ra khỏi đầu băng.
- Thanh băng chạy đúng tốc độ pin.
- Thành phẩm được giữ trong thùng.

### Teach Pendant

| Sửa | Đối chiếu |
|---|---|
| FAST/SLOW có 4 mức INCH/LOW/MED/HIGH | TN tr.6 |
| TEST/FWD/BWD chạy min(tốc độ lập trình, mức tay), không nhân hai hệ số | TN tr.7 |
| Jog không phụ thuộc tần suất poll | |
| TIMER/NOP không còn bị coi là MOVJ | |
| MOVL V vượt giới hạn báo lỗi rõ | |
| CHECK liệt kê mọi lỗi kèm số dòng | |
| INSERT bị chặn sau END; ghi tư thế hiện tại bằng `P*` | TN tr.14–15 |
| Rời cửa sổ không HOLD dây chuyền PLAY | |
| TEACH cả R3; OT#1 đóng/mở kẹp R2/R3 với dung sai gắp/thả | Hướng dẫn TN tr.3, tr.6, tr.10–11 |
| Bảng MACHINE CONTROLLER: băng tải START/STOP tới IN#1, kẹp/mở đồ gá khi TEACH/CODE | TN tr.26 |
| STOP/E-STOP xóa con trỏ FWD/BWD | |

### Takt đo trong mô phỏng (SPEED 100%)

| Bu lông | Takt | Năng suất |
|---|---|---|
| 4 | 23.9 s | 151 pin/giờ |
| 6 | 27.6 s | 131 pin/giờ |
| 8 | 31.4 s | 115 pin/giờ |

Bản 4.2 chạy tuần tự một chu kỳ 6 bu lông mất 177.8 s. Số liệu từ `tools/validate_battery_line.py`, mô phỏng, không phải đo trên robot thật.

## Kiểm tra

```text
python -B -m unittest discover -s tests -v
python -B tools/validate_battery_line.py      # CHECK đầy đủ + 4 sản phẩm liên tục, ghi lịch đã thẩm định
python tools/smoke_battery_line_http.py
cd frontend && npm test && npm run build
python tools/build_detailed_manual.py         # tùy chọn: cần cài python-docx, dựng Word từ Markdown
```

Lịch song song đã thẩm định nằm trong `config/battery_line_routes.json`. Khóa của lịch gồm chữ ký mã nguồn, DH, giới hạn tốc độ và thông số thiết bị. Sửa một trong các thứ đó thì chạy lại validator; không tắt kiểm tra va chạm.

## Giới hạn

Đây là mô phỏng hình học, động học và liên động. Hệ thống không có:
- lực kẹp, mô-men siết thật hay tải trọng;
- PLC hay mạch an toàn thật;
- hiệu chuẩn robot thật.

Kết quả cảm biến kiểm tra và lực siết NG là đầu vào mô phỏng do người dùng chọn. EDU-6R không phải MotoMINI: chỉ tốc độ khớp được lấy từ Bảng 1; DH, Work Home và TCP giữ theo `config/robot.json`. Lịch sử phiên bản trước nằm ở [docs/archive/README-v4.2.md](docs/archive/README-v4.2.md).
