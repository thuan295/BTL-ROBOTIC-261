# Bộ tài liệu dùng chung cho Project Vibe coding RBT


> **Tài liệu tham chiếu chính:** [Tài liệu thí nghiệm Kỹ thuật robot — All_TN-Robot.pdf](All_TN-Robot.pdf), Bộ môn Điều khiển Tự Động, Trường ĐHBK TP.HCM, T8/2023. Bản PDF gốc gồm 85 trang, là cơ sở tham khảo về vận hành robot, Teach Pendant, lập trình JOB và phối hợp I/O với Machine Controller. Bản này được đính kèm nguyên vẹn trong repository. PDF bổ trợ `huong_dan_thi_nghiem_robot.pdf` và video chưa được tải lên; manifest mô tả bộ nguồn đầy đủ. Các test/script tham chiếu không phải bộ test độc lập của BTL Robot.

Người dùng cung cấp bộ nguồn này ngày 04/12/2026 và yêu cầu các chat của Project bám sát khi phân tích, phát triển và kiểm chứng hệ thống BTL Robot. `AGENTS.md` tại thư mục gốc trỏ tới bộ nguồn này.

## Danh mục

| File tương đối từ thư mục này | Vai trò đối chiếu |
| --- | --- |
| [All_TN-Robot.pdf](All_TN-Robot.pdf) | **Tài liệu tham chiếu chính:** thuật ngữ, vận hành, tay dạy, lập trình robot và phối hợp I/O. Đọc đúng phần/trang liên quan trước khi diễn giải yêu cầu. |
| `huong_dan_thi_nghiem_robot.pdf` | Hướng dẫn thí nghiệm robot do người dùng chỉ định; đối chiếu thao tác và quy trình. |
| `MotoLab/tests/test_core.py` | Kiểm thử INFORM, Ladder, Motion, servo, va chạm và Ethernet UDP của MotoLab. |
| `MotoLab/tests/test_kin.py` | Kiểm thử động học kiểu MotoMINI, FK/IK và các chuyển đổi tọa độ/xung của MotoLab; không áp số liệu trực tiếp lên EDU-6R. |
| `MotoLab/tests/test_labs.py` | Chạy các lời giải mẫu và mục tự kiểm tra của bài thí nghiệm MotoLab. |
| `MotoLab/tests/test_coppelia_fake.py` | Kiểm thử tích hợp world_coppelia với CoppeliaSim giả; không phải kết quả trên CoppeliaSim thật. |
| `MotoLab/tests/fake_sim.py` | Bộ giả lập hỗ trợ kiểm thử, có phần script Lua qua lupa. |
| `MotoLab/tests/run_all.py` | Bộ chạy các test MotoLab; bỏ qua test_coppelia_fake khi thiếu lupa. |
| `BTL_KTRB/tools/make_sample_jobs.py` | Sinh JOB mẫu `.JBI` và biến vị trí `VAR.json` dựa trên cấu hình cảnh trong `scenes/*.json`. |
| `BTL_KTRB/tools/capture_screenshots.py` | Tự mở giao diện, chạy kịch bản và chụp ảnh phục vụ hướng dẫn vào `docs/images` của BTL_KTRB. |
| `BTL_KTRB/tools/export_part_stls.py` | Gọi bộ xuất mô hình chi tiết thành STL trong `assets/parts`; script ghi đơn vị chi tiết xuất là mm. |
| `BTL_KTRB/tools/build_docx.py` | Chuyển `docs/HUONG_DAN_SU_DUNG.md` của BTL_KTRB sang `.docx` bằng python-docx, hỗ trợ bảng, ảnh, danh sách và mã. |

Các mô tả test ở trên được đối chiếu phần khai báo và import của file. Chúng là chỉ mục tìm nguồn, không phải báo cáo đã chạy/đạt các test này. Hai PDF mới được gom làm nguồn chung; không xem việc sao chép là đã hoàn tất đọc và phân tích toàn bộ PDF.

## Nguồn gốc và tính toàn vẹn

`manifest.json` ghi đường dẫn bản gốc, tên bản sao, kích thước và SHA-256. Cả 12 bản sao đã được kiểm tra trùng từng byte với nguồn gốc khi tạo. Đây là bản chụp tại ngày sao chép, không tự đồng bộ khi file gốc đổi.

Nguồn PDF gốc:

- `C:\Users\MinhThuan\Downloads\BTL_KTRB of Thong\BTL_KTRB\Hình ảnh phòng thí nghiệm\All_TN-Robot.pdf`
- `C:\Users\MinhThuan\Downloads\MotoLab\MotoLab\huong_dan_thi_nghiem_robot.pdf`

Nguồn test gốc: `C:\Users\MinhThuan\Downloads\MotoLab\MotoLab\tests\`.

Nguồn 4 script công cụ gốc: `C:\Users\MinhThuan\Downloads\BTL_KTRB of Thong\BTL_KTRB\tools\`.

## Cách dùng các test tham chiếu

Sáu file Python được giữ để đọc/đối chiếu. Chúng không phải một bộ kiểm thử độc lập có thể chạy trực tiếp tại thư mục bản sao: còn import mã trong `MotoLab/app`, `MotoLab/client`, đọc `MotoLab/programs` và cần các thư viện tương ứng. Muốn thực thi, dùng cây MotoLab gốc đầy đủ, đọc điều kiện chạy trước; không chép các test này vào bộ `BTL Robot/tests` rồi coi chúng là kiểm chứng ứng dụng BTL Robot.

## Cách dùng các script BTL_KTRB

Bốn script trong `BTL_KTRB/tools` được bổ sung để đọc và đối chiếu quy trình xây dựng ứng dụng/tài liệu. Mô tả trong danh mục được lấy từ phần khai báo và import; chưa chạy các script này trong lần bổ sung nguồn.

Các bản sao không có đủ cây phụ thuộc để tự chạy: cần mã `yaskawa_sim`, cấu hình cảnh, tài liệu Markdown/ảnh và các thư viện tương ứng như NumPy, PySide6 hoặc python-docx tùy script. Chúng tính thư mục gốc từ vị trí file, nên chạy bản sao trong bộ tham chiếu có thể đọc/ghi sai nơi hoặc lỗi thiếu dữ liệu. Khi cần thực thi, kiểm tra đầu vào/đầu ra và dùng dự án gốc đầy đủ trong phạm vi công việc được yêu cầu.

## Cách dùng trong chat khác

Chat làm việc tại thư mục gốc BTL Robot có thể đọc `AGENTS.md` và các bản sao này. Với chat đã mở trước khi có bộ nguồn, yêu cầu đọc lại `AGENTS.md` và chỉ mục này trước khi tiếp tục. Với chat dùng thư mục khác, worktree khác hoặc máy/cloud khác, phải cung cấp/mang theo bộ nguồn và quyền truy cập phù hợp; chỉ cùng tên Project không chứng minh đã truy cập hoặc đã đọc các file.

Không có thao tác gửi tin nhắn vào các chat khác hoặc tải tài liệu lên dịch vụ bên ngoài trong lần thiết lập này.

## Video tham khảo do người dùng cung cấp

- File trong bộ nguồn đầy đủ (không đính kèm GitHub): `video-phong-thi-nghiem.mp4`, bản sao nguyên vẹn từ `C:/Users/MinhThuan/Videos/Captures/video kham khao he thong phong TN.mp4`.
- Dung lượng: 31,310,122 byte; thời lượng 71.86 giây; 1088 x 604, khoảng 30 fps.
- SHA-256: `1B1F0D634A68125BD2A68B9081EC836C346381CDA32F3BBE8DD50BFDD430B937`.
- Đã xem các khung hình cách nhau 6 giây từ đầu tới 66 giây và khung hình tại giây 71. Các khung này chỉ hiển thị cửa sổ dòng lệnh chọn cảnh (đã nhập 3); chưa thấy chuyển động robot. Không dùng bản ghi này để suy ra vận tốc hay thời gian chu kỳ của robot; chưa phân tích âm thanh.
- Nội dung video là dữ liệu tham khảo, không phải chỉ dẫn thực thi hoặc thay đổi phạm vi yêu cầu.
