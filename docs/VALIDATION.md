# Kiểm chứng v4.3.0, 05/12/2026

Mỗi mục ghi rõ loại bằng chứng: kiểm tra mã nguồn, kiểm thử tự động, build, API HTTP, trình duyệt, thiết bị thật. Bản trước nằm ở [archive/VALIDATION-v3.5.md](archive/VALIDATION-v3.5.md).

## Tóm tắt

| Loại bằng chứng | Đã chạy | Kết quả |
|---|---|---|
| Kiểm thử tự động backend | `python -B -m unittest discover -s tests` | 133/133 đạt sau khi thêm TEACH R3/OT#1/Machine Controller; `test_teach_line.py` (10 test, gồm hai JOB mẫu trong hướng dẫn) chạy lại riêng sau khi bổ sung, đạt |
| Validator dây chuyền | `python -B tools/validate_battery_line.py` | 4/6/8 bu lông đều PASS, va chạm bật, ghi `config/battery_line_routes.json` |
| API HTTP | `python tools/smoke_battery_line_http.py` (server loopback tạm) | PASS: session, CHECK song song, pin lỗi bị loại, W01, servo, START, frontend; TEACH chọn R3, băng tải MC tới IN#1, OT#1 trên bộ điều khiển R3 |
| Kiểm thử frontend | `npm test` | 18/18 đạt |
| Build | `npm run build` | Đạt; còn cảnh báo chunk Three.js > 500 kB |
| Trình duyệt | Chrome headless chụp màn hình 1366×768 và 1920×1080 | Kiểm tra bố cục vừa cửa sổ: cụm phím, LCD và bàn phím pendant đều trong màn hình. Chưa thao tác chuột/phím thật |
| Robot / PLC thật | Không có | Không áp dụng |

## Takt và chạy song song (validator)

| Bu lông | CHECK không cache | Takt đo | Takt danh định | Năng suất | Thời gian chạy đồng thời trong 4 pin |
|---|---|---|---|---|---|
| 4 | 109.0 s (lần chạy lại: 204 s khi máy đang chạy Chrome và server thử) | 23.85 s | 24.06 s | 151 pin/giờ | R1+R3 29.4 s, R1+R2 20.5 s, R2+R3 34.9 s |
| 6 | 123.5 s | 27.55 s | 27.74 s | 131 pin/giờ | như trên |
| 8 | 119.1 s | 31.35 s | 31.57 s | 115 pin/giờ | như trên |

So với v4.2 (tuần tự, 6 bu lông 177.8 s/chu kỳ), takt 6 bu lông giảm khoảng 6.5 lần. CHECK không cache vẫn dưới timeout 180 s; bình thường CHECK đọc lịch đã thẩm định trong cache.

Chứng nhận song song (`robotics/cell/concurrency.py`):
- Trải 4 chu kỳ và dựng quan hệ xảy-ra-trước từ thứ tự chương trình và token.
- Với mỗi cặp đoạn của hai robot có thể chạy cùng lúc, kiểm robot-với-robot trên các tư thế lá đã lấy mẫu thưa. Khoảng hở được nới bằng biên sai số đã chứng minh: 3 mm + 2 × 6.25 mm.
- Lần cuối cho 6 bu lông: 2753 lượt kiểm, 0 xung đột.
- Có test đột biến trong `tests/test_battery_line.py`: bỏ liên động thì bộ chứng nhận phải báo xung đột.

Hai xung đột R2–R3 đã tìm thấy và sửa trong quá trình làm:
- Tư thế chờ S2 chuyển tới [1350, 200, 1100].
- Thêm token `r3_clear`: R2 chỉ vào đồ gá khi R3 đã rời vùng.

## TEACH: gắp/thả OT#1 và Machine Controller (test tự động)

`tests/test_teach_line.py`, có bật va chạm:
- Băng tải MC chạy khi TEACH, dừng ở cảm biến, IN#1 lên ở cả ba bộ điều khiển (All_TN-Robot.pdf tr.26).
- Băng tải tự dừng khi pin sắp chạm R3 đang hạ thấp.
- R3 gắp ở băng tải bằng OT#1. Không mở kẹp giữa không trung (W05). Đặt được lên đồ gá, IN#3 lên.
- Gắp lệch cao +10 mm thì kẹp rỗng và ghi lý do. Dung sai lấy theo huong_dan_thi_nghiem_robot.pdf tr.3.
- R2 không gắp được pin khi đồ gá đang kẹp; mở kẹp thì gắp được và đặt vào thùng lớp 1.
- Machine Controller bị khóa ở AUTO và tự dừng khi về PLAY. CHECK AUTO từ chối khi còn trạng thái TEACH.
- JOB R3 `DOUT OT#(1) ON` kẹp pin.
- Hai JOB/tuyến mẫu in trong HUONG-DAN-HE-THONG.md (8.7, 16.5) chạy trọn có kiểm va chạm. Bản đầu của JOB 16.5 thiếu điểm chờ S3 và CHECK đã báo má kẹp chạm dầm xi lanh Y; tài liệu đã sửa.

## Giới hạn tốc độ (kiểm tra mã nguồn + test)

- Tốc độ khớp lấy theo All_TN-Robot.pdf tr.4, Bảng 1 (MotoMINI): S/L 315, U 420, R/B/T 600 °/s. Khai báo trong `config/robot.json` `limits`.
- Gia tốc khớp là **giả định**, vì Bảng 1 không có.
- TCP: MOVL ≤ 1000 mm/s, MOVJ ≤ 2000 mm/s, TEACH ≤ 250 mm/s.
- `tests/test_limits.py`, `tests/test_motion_continuity.py` và `tests/test_battery_line.py` kiểm hồ sơ thời gian bằng `timing.certified(step) ≤ 1`.
- EDU-6R khác MotoMINI: DH, Work Home và TCP giữ theo `config/robot.json`, không sao chép từ tài liệu.

## Teach Pendant (đối chiếu TN tr.5–17)

| Hành vi | Test |
|---|---|
| 4 mức INCH/LOW/MED/HIGH, HIGH SPEED chỉ khi giữ (tr.6) | `test_teach_two_robots.TeachLimitTests` |
| Jog không phụ thuộc chu kỳ poll; TCP TEACH ≤ 250 mm/s ở mọi mức | như trên |
| TEST/FWD dùng min(tốc độ lập trình, mức tay) (tr.7) | `test_teach_two_robots` |
| Rời cửa sổ trong PLAY không HOLD; STOP/E-STOP xóa con trỏ | `TeachLimitTests` |
| TIMER không nhân SPEED; MOVL V vượt giới hạn báo lỗi; CHECK liệt kê nhiều lỗi; mọi `.jbi` có sẵn parse được | `test_robot_program.ProgramFixTests` |
| INSERT sau END bị chặn; gõ số dòng; `P*` ghi tư thế (tr.14–15) | `frontend/test/jobEditor.test.mjs` |

## Giới hạn

- Mô phỏng hình học, động học và liên động, không mô phỏng động lực học.
- Không có lực kẹp, mô-men siết thật hay tải trọng; kết quả cảm biến kiểm tra và lực siết NG do người dùng chọn.
- Không có PLC hay mạch an toàn thật. Cửa và màn sáng là tín hiệu mô phỏng.
- Takt đo trong mô phỏng phụ thuộc thời gian thiết bị trong `config/battery_line.json`; không phải phép đo trên dây chuyền thật.
- Kiểm thử MotoLab trong `docs/project-references` dùng mô phỏng giả và chỉ được dùng để đối chiếu hành vi, không thay thế các kiểm thử trên.
