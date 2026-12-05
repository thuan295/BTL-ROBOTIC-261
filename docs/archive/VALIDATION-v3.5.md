# Kiểm chứng v3.5.0, 04/12/2026

## Tốc độ và đường đi

Nguyên nhân chậm v3.4: quintic dừng tại hầu hết mẫu IK. V3.5 dùng spline khớp C2, tiếp tuyến chung và gia tốc liên tục; giới hạn khớp được giữ. Các đoạn thẳng cùng chiều dùng một hồ sơ quintic. Forward/backward path-speed caps phân bổ tăng/giảm tốc, sau đó kiểm tra chặn trên đạo hàm bằng bao Bezier.

Đường cong được preflight trực tiếp bằng chia nhỏ bao điều khiển; chặn dịch chuyển từng bộ phận <=1.25 mm tại mỗi lá, tương đối hai bộ phận <=2.5 mm, nhỏ hơn khoảng tránh 3 mm của mô hình. Runtime kiểm tra tư thế sống; khi đường/cảnh thay đổi, quét lại chính đoạn đường cong đã đi qua. Không dùng chứng nhận đường gấp khúc cũ cho spline.

Thời lượng danh định SPEED 100%: 4 bu lông khoảng 6 phút 01 giây; 6 bu lông khoảng 6 phút 52 giây; 8 bu lông khoảng 7 phút 54 giây. Cấu hình 6 bu lông trước 979.84 giây, sau 412.27 giây, giảm khoảng 58%. Chưa tính hết chi phí tick/browser.

## Kiểm thử

- Backend 97/97 đạt trong một lượt chạy tổng thể, gồm chu kỳ 4/6/8 với va chạm bật, HOLD/resume, JOB/TEACH/I/O, vận tốc/gia tốc và sweep đường cong.
- Frontend 15/15 đạt, gồm hướng dẫn theo AUTO/CODE/TEACH, nút khóa, ngữ cảnh công đoạn, BUFFER/VARIABLE và từ chối backend cũ.
- npm run build đạt; còn cảnh báo chunk Three.js >500 kB.
- HTTP thật trên máy chủ test v3.5: đổi SPEED 10→100 trong JOB R2 đang chạy, hệ số áp dụng 10→99.3%, góc khớp tiếp tục tăng, không va chạm. HTML phục vụ trùng dist mới. Phép thử dùng đồng hồ điều khiển trong harness, không phải phép đo thời lượng toàn chu kỳ bằng browser.
- Preflight dày cho 4/6/8 đã đạt và các chữ ký cache hiện hành được nhận hợp lệ.
- Khảo sát FK tại 3 điểm bên trong mỗi đoạn trên đường 6/8 bu lông: độ lệch TCP so với dây cung giữa hai mẫu tối đa khoảng 0.141 mm. Đây là khảo sát lấy mẫu, không phải chứng nhận sai số Cartesian liên tục.

## Hướng dẫn rê chuột

Phủ toàn bộ button/role=button, kèm input/select/textarea/summary dưới root; có bắt sự kiện capture cho nút disabled. Nội dung cập nhật theo chế độ/công đoạn và trạng thái; hỗ trợ focus bàn phím/Escape. Tooltip không nhận pointer nên không cản phím giữ. Có mô tả riêng cho các phím vận hành, jog, BUFFER, điểm, biến/I/O, camera và phần thí nghiệm R1.

Computer Use đã thử nhưng bị dừng do không xác định chắc chắn URL Edge trên Windows; chưa kiểm tra trực quan tooltip hoặc quan sát liên tục chu kỳ bản cuối. Kết quả kiểm thử/build/API không thay thế bằng chứng giao diện này.
