# BTL ROBOTIC 261 · Bản đồ tài liệu

[← Trang chủ](../README.md)

| Bạn muốn… | Đọc tài liệu |
|---|---|
| Đọc tài liệu tham chiếu chính của học phần | **[Tài liệu thí nghiệm Kỹ thuật robot](project-references/All_TN-Robot.pdf)** — cơ sở về vận hành robot, Teach Pendant, lập trình JOB và giao tiếp I/O |
| Mở chương trình và chạy AUTO | [Hướng dẫn hệ thống — phần 2–6](HUONG-DAN-HE-THONG.md) |
| Jog, dạy điểm, lưu điểm, chạy JOB | [Teach Pendant](TEACH-PENDANT.md), [hướng dẫn hệ thống — phần 8–13](HUONG-DAN-HE-THONG.md) |
| Nắm cấu trúc tổ chức phần mềm | [Cấu trúc repository](REPOSITORY-GUIDE.md) |
| Hiểu tọa độ, DH, FK/IK | [Hình học và tọa độ](GEOMETRY-AND-COORDINATES.md) |
| Đối chiếu tài liệu gốc | [Chỉ mục nguồn tham chiếu](project-references/README.md) |
| Xem giấy phép thư viện đóng gói | [Third-party notices](THIRD_PARTY_NOTICES.txt) |

## Đọc theo vai trò

**Người sử dụng:** Trang chủ → Hướng dẫn hệ thống → Teach Pendant.

**Người phát triển frontend:** Cấu trúc repository → `Factory.jsx` → `BatteryLineScene.jsx` / `ManualTeach.jsx` → CSS.

**Người phát triển điều khiển:** Cấu trúc repository → `app.py` → `robotics/cell/battery_line.py` → `core`, `pendant`, `inform` → test liên quan.

## Tài liệu hiện hành và lịch sử

Các tài liệu ở thư mục này mô tả bản 4.3.0. `archive/` giữ tài liệu phiên bản cũ để tra cứu; không dùng quy trình cũ thay cho hướng dẫn hiện hành. `project-references/` là nguồn đối chiếu, không phải bộ test BTL Robot có thể chạy độc lập. `All_TN-Robot.pdf` là tài liệu tham chiếu chính được đính kèm; các PDF bổ trợ và video khác được cung cấp riêng khi cần.
