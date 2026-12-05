# Teach Pendant EDU-6R v3.5.0

Cập nhật 04/12/2026. Dùng [hướng dẫn hệ thống đầy đủ](HUONG-DAN-HE-THONG.md), đặc biệt phần 5 và 8–18. Bản Word v3.4 là tài liệu phiên bản trước; quy tắc SPEED/hover mới dùng hướng dẫn hiện hành.

## Vận hành

- PLAY/AUTO: DATA → Khôi phục cảnh khi cần → CHECK → SERVO READY → START. FWD hoàn tất một công đoạn rồi HOLD; BWD chỉ xem công đoạn.
- TEACH: chọn R1/R2 → READY → giữ ENABLE/Space → jog trục. Nhả ENABLE dừng và tắt Servo. COORD: JOINT/BASE/TOOL/USER; INCH: 0.1° hoặc 0.2 mm/0.2°.
- CODE: chọn robot, soạn → CHECK. TEST: READY + ENABLE + INTER LOCK/Ctrl + giữ TEST START. FWD/BWD trong TEACH chạy tới MOV kế tiếp/trước con trỏ; nhả để HOLD. BWD không hoàn tác I/O hoặc đảo chu kỳ pin.
- Buffer: chọn INSERT/MODIFY/DELETE rồi ENTER; INSERT chèn sau dòng. CANCEL bỏ thao tác chưa xác nhận. DIRECT OPEN mở JOB/điểm tham chiếu; SHIFT + DIRECT OPEN quay lại.
- SPEED PLAY: 100% là hồ sơ danh định; đổi mức có chuyển tiếp êm. Thời gian TIMER/PULSE/WAIT và thao tác bu lông không nhân SPEED. FAST/SLOW và HIGH SPEED là tốc độ TEACH riêng.
- HOLD giữ tiến độ; STOP hủy chuyển động và giữ phôi; E-STOP chốt và Servo OFF; RESET không tự bật Servo/khôi phục cảnh. Các lệnh dừng ưu tiên dừng, không phải blending.

## JOB và dữ liệu

MOVJ/MOVL, CALL/RET, JUMP, IF/ELSEIF/ELSE/ENDIF, PAUSE, DIN/PULSE, DOUT/WAIT và các phép toán I/B được hỗ trợ trong phạm vi mô phỏng. I000–I007, B000–B031, IN/OT 1–8. Chưa hỗ trợ MOVC/MOVS, PL khác 0, UNTIL hoặc biến D/R/P. CODE không tự điều khiển bàn nâng/bàn giao pin.

P000–P019 riêng từng robot, lưu TOOL/FORM/Joint/TCP trong trình duyệt theo DH. JOB .jbi lưu ở robot_programs, không chứa toàn bộ điểm dạy. Xem phần 11 và 21 của hướng dẫn để sao lưu.

## Hướng dẫn tại nút

Rê chuột hoặc đưa focus bằng Tab lên nút để xem chức năng và cách dùng theo chế độ/công đoạn; nút khóa vẫn có giải thích điều kiện. Escape ẩn trợ giúp. SPEED có hiển thị hệ số đang áp dụng; đóng Python cũ rồi chạy lại CHAY_WEBSITE.cmd để tải backend v3.5.
