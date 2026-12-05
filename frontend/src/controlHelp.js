// Shared, context-sensitive help for every control, including disabled buttons.
const plain = value => String(value || '').normalize('NFD').replace(/\p{Diacritic}/gu, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase().replace(/\s+/g, ' ').trim();

export function describeControl(info, state) {
  const label = (info.label || info.ariaLabel || 'Điều khiển').replace(/\s+/g, ' ').trim();
  const key = plain(label), p = state?.pendant || {}, f = state?.station || {};
  const teach = p.mode === 'teach', code = f.program_mode === 'code', remote = p.mode === 'remote';
  const bench=f.enabled===false;
  const running = teach ? p.jogging || p.manual || p.test || p.seeking : f.status === 'running';
  const held = (code ? state?.code?.status : f.status) === 'held';
  const robot = code ? state?.code?.robot : p.robot || 'R1';
  let description = '';
  if (info.help) description = info.help;
  else if (info.codeLine) description = 'Chọn dòng này làm con trỏ soạn JOB và mốc tìm điểm FWD/BWD. Chọn dòng không tự thực thi lệnh hoặc di chuyển robot.';
  else if (bench && /tang j|giam j|jog .*(am|duong)/.test(plain(info.ariaLabel))) description = 'Jog R1 một bước theo trục và hệ đang chọn; lấy mức bước từ danh sách Jog. Cần TEACH/Servo ON và đường đi hợp lệ; đây không phải phím jog giữ liên tục của toàn trạm.';
  else if (bench && /^fwd/.test(key)) description = /toi diem/.test(key) ? 'Di chuyển R1 tới điểm dạy được chọn trong thí nghiệm, khi TEACH và Servo ON; đường đi vẫn được kiểm tra.' : 'Chạy hết một bước JOB thí nghiệm R1 rồi HOLD; START chạy liên tục. Không đồng nghĩa một công đoạn toàn trạm.';
  else if (bench && /^start$/.test(key)) description = 'Bắt đầu/tiếp tục JOB tháo hoặc lắp bu lông của thí nghiệm R1, khi PLAY và Servo ON; theo JOB đã chọn.';
  else if (/e-stop|dung khan/.test(key)) description = 'Dừng khẩn toàn trạm và tắt Servo toàn bộ robot. Giữ tư thế và trạng thái pin; RESET chỉ nhả chốt, không tự chạy lại.';
  else if (/test start/.test(key)) description = 'Chạy thử JOB đã CHECK trong TEACH: bật SERVO READY, giữ ENABLE (Space) + INTER LOCK (Ctrl), rồi giữ TEST START. Nhả một điều kiện để HOLD.';
  else if (/servo|ready/.test(key) && !/start/.test(key)) description = teach ? 'Bật/tắt SERVO READY. Trong TEACH, phải giữ thêm ENABLE (Space) mới có Servo để di chuyển; nhả ENABLE sẽ dừng và tắt Servo.' : 'Bật/tắt Servo để chuẩn bị chạy PLAY. CHECK và RESET tắt Servo; cần bật READY lại trước START.';
  else if (/enable/.test(key)) description = 'Giữ ENABLE hoặc Space để cho phép chuyển động TEACH sau SERVO READY. Nhả để dừng và tắt Servo. Đưa focus ra khỏi ô soạn văn bản khi dùng Space.';
  else if (/inter lock/.test(key)) description = 'Giữ INTER LOCK hoặc Ctrl làm phím kết hợp. Cùng ENABLE + TEST START để chạy thử; INTER LOCK + FWD cho phép thực thi dữ liệu trước điểm MOV. Đây không phải khóa cấm mọi chuyển động.';
  else if (/high speed/.test(key)) description = 'Giữ nút hoặc Shift để yêu cầu cấp tốc độ TEACH cao hơn; nhả để về cấp FAST/SLOW đã chọn. Chạy thử JOB có chuyển tiếp tốc độ êm; vẫn phải giữ ENABLE.';
  else if (/^start$/.test(key)) description = code ? 'Bắt đầu hoặc tiếp tục JOB CODE của robot đích đã CHECK, khi PLAY và Servo ON. HOLD giữ tiến độ; STOP hủy phần chuyển động còn lại.' : 'Bắt đầu hoặc tiếp tục chu kỳ dây chuyền pin từ trạng thái hiện tại. Cần PLAY, đường đã CHECK và Servo ON. Không nhảy tới công đoạn chỉ đang chọn để xem.';
  else if (/^hold$/.test(key)) description = 'Tạm dừng và giữ tiến độ, tư thế, bu lông và chủ sở hữu pin. Nhấn START để tiếp tục đúng phần còn lại.';
  else if (/^stop(?: |$)/.test(key)) description = 'Hủy chuyển động/chương trình đang xếp, giữ hiện trạng pin và tư thế. Không tự khôi phục cảnh; CHECK/chuẩn bị lại trước khi chạy từ đầu.';
  else if (/^reset/.test(key)) description = 'Nhả chốt lỗi/dừng khẩn theo điều kiện. Không tự bật Servo, không về HOME và không đưa pin về đầu kịch bản. Xử lý lỗi rồi READY/CHECK lại khi cần.';
  else if (/^fwd(?: |$)/.test(key)) description = teach && code ? 'READY + giữ ENABLE và giữ FWD để tới MOV kế tiếp theo con trỏ JOB. Nhả FWD/ENABLE để HOLD; giữ lại để tiếp tục. INTER LOCK + FWD cho thực thi dữ liệu trước MOV.' : code ? 'Chạy một bước JOB CODE đã CHECK rồi HOLD, theo chương trình thực thi.' : 'AUTO: thực hiện trọn một công đoạn rồi HOLD. Một công đoạn R1 có thể gồm nhiều chuyển động và nhiều bu lông.';
  else if (/^bwd(?: |$)/.test(key)) description = info.inRegisters ? 'Chọn biến trước trong bảng VARIABLE; không di chuyển robot.' : teach && code ? 'READY + giữ ENABLE và giữ BWD để tới MOV trước con trỏ. Nhả để HOLD. Không hoàn tác I/O, phép toán hoặc bàn giao pin.' : code ? 'Chọn dòng trước để xem/chỉnh JOB; không chạy ngược robot trong PLAY.' : 'Chọn công đoạn trước để xem. Không chạy lùi chu kỳ hoặc hoàn tác bàn giao pin.';
  else if (/^teach$/.test(key)) description = 'Chuyển sang dạy thủ công R1/R2/R3; dừng JOB và tắt Servo. Chọn đúng robot, bật READY rồi giữ ENABLE để jog, nhập tọa độ hoặc gọi điểm.';
  else if (/^play$/.test(key)) description = 'Chọn vận hành tự động. Chuyển chế độ dừng JOB và tắt Servo; kiểm tra CHECK, bật READY và START khi sẵn sàng.';
  else if (/^remote$/.test(key)) description = 'Chuyển điều khiển ngoài qua API phiên localhost. Tay dạy chỉ quan sát và bị khóa lệnh chuyển động; chọn PLAY để trở lại điều khiển tại đây.';
  else if (/check/.test(key)) description = info.inCode ? 'Kiểm tra cú pháp, JOB con, điểm và đường chuyển động của robot đích từ tư thế hiện tại. CHECK không thực thi I/O hoặc phép toán. Sửa/jog/đổi điểm phải CHECK lại.' : 'Kiểm tra IK và va chạm của chu kỳ chuẩn, giữ nguyên tư thế/phôi và tắt Servo. Sau khi đạt: SERVO READY → START. Muốn về đầu kịch bản phải dùng Khôi phục cảnh.';
  else if (/khoi phuc canh/.test(key)) description = 'Tái tạo đầu kịch bản: robot về tư thế đỗ, pin về đầu băng tải và Servo OFF. Giữ điểm dạy. Sau đó CHECK → READY → START.';
  else if (/^home(?: |$)/.test(key)) description = 'Đưa robot về Work Home q=0 sau kiểm tra đường đi. Cần TEACH + READY + giữ ENABLE. Home khác tư thế đỗ AUTO; có thể bị chặn nếu đường chạm vật.';
  else if (/^(s|l|u|r|b|t|x|y|z|rx|ry|rz)[+−-]$/i.test(label)) description = `Giữ để jog ${label} của robot ${p.robot || 'R1'} trong hệ ${p.frame || 'JOINT'}. Cần TEACH + READY + giữ ENABLE. INCH ON: mỗi lần nhấn nhích một bước; nhả trục để dừng.`;
  else if (/^fast$|^slow$/.test(key)) description = 'Tăng/giảm cấp tốc độ thủ công LOW/MED/HIGH của TEACH. Thanh SPEED của PLAY là thiết lập riêng; HIGH SPEED chỉ có tác dụng trong lúc giữ.';
  else if (/^coord/.test(key)) description = 'Luân chuyển hệ jog JOINT → BASE → TOOL → USER. Hệ jog quyết định hướng các phím trục; không phải bộ chọn hệ hiển thị WORLD/BASE.';
  else if (/^inch/.test(key)) description = 'Bật/tắt nhích từng bước: JOINT 0.1°; Cartesian tịnh tiến 0.2 mm hoặc quay 0.2°. Cần READY + ENABLE; mỗi lần nhấn thực hiện một bước.';
  else if (/^joint$|^base$|^tool$|^user$/.test(key)) description = {joint:'Jog theo từng góc khớp S/L/U/R/B/T, đơn vị độ.',base:'Jog theo trục hệ đế robot. R1 gá ngược nên chiều BASE khác WORLD.',tool:'Jog theo hướng dụng cụ/TCP hiện tại; đổi hướng dụng cụ làm đổi hướng các trục TOOL.',user:'Jog theo hệ người dùng khai báo trong BASE. Nhập XYZ và Rx/Ry/Rz rồi Áp dụng USER trước khi dùng.'}[key];
  else if (/ap dung user/.test(key)) description = 'Ghi vị trí/hướng hệ USER trong BASE: XYZ bằng mm, Rx/Ry/Rz bằng độ. Thực hiện khi robot không chuyển động, rồi kiểm tra chiều bằng LOW/INCH.';
  else if (/lay vi tri/.test(key)) description = 'Chép góc khớp hoặc TCP hiện tại vào các ô nhập. Không di chuyển robot và chưa lưu thay đổi vào điểm Pxxx.';
  else if (/^joint.*fk|^cartesian.*ik/.test(key)) description = 'Chọn cách nhập đích cho thí nghiệm R1: Joint dùng góc khớp/độ, Cartesian dùng TCP BASE bằng mm/độ. Chọn kiểu nhập chưa di chuyển robot.';
  else if (/^set position$/.test(key)) description = 'Kiểm tra và di chuyển R1 tới các tọa độ đang nhập trong thí nghiệm, theo Joint hoặc Cartesian và kiểu MOVJ/MOVL đang chọn. Cần Servo ON và không có chương trình đang chạy/HOLD.';
  else if (/chuan bi lai bo pin/.test(key)) description = 'Tạo lại kịch bản bu lông cho thí nghiệm R1, đặt trạng thái pin/bu lông theo JOB hiện tại. Dừng chương trình trước khi chuẩn bị lại.';
  else if (/ap dung.*thong so|luu.*thiet lap/.test(key)) description = 'Ghi số lượng/vị trí/yaw bộ pin từ bảng cấu hình thí nghiệm khi chương trình đã dừng. SPEED là mức đặt riêng, không bị lấy lại từ bản nháp cấu hình.';
  else if (/^[＋+] teach$/.test(key)) description = 'Lưu TCP và góc khớp R1 hiện tại thành điểm dạy của thí nghiệm. Không di chuyển robot; điểm được lưu trong trình duyệt theo DH.';
  else if (/di chuyen toi toa do/.test(key)) description = 'Kiểm tra và di chuyển robot đích tới các giá trị đang nhập, dùng MOVJ/MOVL đã chọn. Cần READY + giữ ENABLE; nhả ENABLE hủy phần thủ công còn lại.';
  else if (/teach vi tri|teach diem/.test(key)) description = 'Lưu tư thế hiện tại thành điểm P000–P019 riêng cho robot đang chọn, kèm TOOL/FORM/Joint/TCP. Không lấy tọa độ nháp thay cho tư thế thực.';
  else if (/luu toa do vao p/.test(key)) description = 'Ghi các giá trị nhập vào điểm Pxxx đang chọn. Không tự di chuyển robot. Đọc lại TOOL/FORM và CHECK lại JOB dùng điểm đã sửa.';
  else if (/^di toi$/.test(key)) description = 'Gọi điểm Pxxx của robot này bằng MOVJ/MOVL đang chọn, dùng TOOL đã lưu. Cần READY + giữ ENABLE; đường đi vẫn được kiểm tra va chạm.';
  else if (/doi ten/.test(key)) description = 'Đổi tên mô tả của điểm đang chọn bằng ô Tên điểm. Không đổi mã Pxxx và không di chuyển robot.';
  else if (/^xoa$/.test(key)) description = 'Xóa điểm dạy tương ứng khỏi robot đang chọn. JOB tham chiếu điểm đó cần được sửa/dạy lại và CHECK trước khi chạy.';
  else if (/^p\d{3}/.test(key)) description = 'Chọn điểm để xem/nạp tọa độ, TOOL, FORM và tên vào bảng sửa. Việc chọn điểm không tự di chuyển robot; dùng Đi tới khi đủ READY/ENABLE.';
  else if (/^r[12](?:\s|$)/.test(key)) description = `Chọn ${label.slice(0,2)} để xem/điều khiển đúng robot. Trong TEACH, điểm và jog thuộc robot được chọn; robot đích của CODE được chọn riêng trong editor.`;
  else if (/^insert$|^modify$|^delete$|^enter$|^cancel$/.test(key)) {
    if (info.inRegisters) description = ({delete:'Đặt bản nháp của biến về 0; cần ENTER để ghi.',modify:'Ghi giá trị nháp vào biến đang chọn.',enter:'Ghi giá trị nháp vào biến đang chọn.',cancel:'Bỏ bản nháp và nạp lại giá trị sống của biến.'})[key] || 'Chọn thao tác cho biến đang sửa; ghi dữ liệu bằng ENTER.';
    else description = ({insert:'Chọn chèn lệnh BUFFER sau dòng con trỏ; ENTER mới ghi vào JOB.',modify:'Chọn thay dòng con trỏ bằng lệnh BUFFER; ENTER mới xác nhận.',delete:'Chọn xóa dòng con trỏ; ENTER mới xác nhận.',enter:'Xác nhận INSERT/MODIFY/DELETE đang chờ trong BUFFER. Chưa chọn thao tác thì không tự sửa JOB.',cancel:'Bỏ thao tác BUFFER chưa xác nhận, nạp lại lệnh của dòng đang chọn; không hủy toàn bộ file JOB.'})[key];
  }
  else if (/direct open/.test(key)) description = 'Tại CALL/JUMP JOB: mở JOB được tham chiếu. Tại MOV Pxxx: xem điểm của robot đích. SHIFT + DIRECT OPEN quay lại JOB trước; không tự chạy lệnh.';
  else if (/inform list/.test(key)) description = 'Mở danh mục mẫu lệnh. Chọn mẫu để đưa vào BUFFER, sửa tham số, chọn INSERT/MODIFY rồi ENTER và CHECK lại.';
  else if (/^job moi/.test(key)) description = 'Tạo bản nháp JOB mới với NOP và END. Lưu bản nháp hiện tại trước nếu cần giữ; đặt tên .jbi riêng rồi CHECK.';
  else if (/luu .jbi/.test(key)) description = 'Lưu mã đang soạn vào robot_programs theo tên .jbi. Tên đã tồn tại có thể bị ghi đè; lưu không thay CHECK.';
  else if (/doc lai/.test(key)) description = 'Đọc lại danh sách JOB .jbi trong thư mục robot_programs.';
  else if (/job truoc/.test(key)) description = 'Quay lại JOB đã xem trước qua DIRECT OPEN; không đổi tiến trình đang thực thi.';
  else if (/^(movj|movl|nop|end|timer|dout|wait|set|add|sub|mul|div|inc|dec|clear|call|ret|jump|din|pulse|if |elseif|else|endif|pause|and|or)\b/.test(key)) description = `Đưa mẫu «${label}» vào BUFFER, chưa thực thi. Sửa điểm/tốc độ/biến cho bài của bạn rồi INSERT/MODIFY → ENTER → CHECK.`;
  else if (/^(in|ot)\s*#?\(?[1-8]\)?$/.test(key)) description = key.startsWith('in') ? 'Đổi input mô phỏng ON/OFF để thử WAIT, DIN hoặc điều kiện JOB; có thể đổi trong lúc chờ. Không phải cảm biến thật.' : 'Đổi output mô phỏng khi chương trình cho phép. Trong lúc chạy, output do DOUT/PULSE điều khiển và thao tác tay bị khóa. Không tự gắp/thả pin.';
  else if (/^[ib]\d{3}/.test(key)) description = 'Chọn thanh ghi để xem/sửa bản nháp. Integer ±999999999, Byte 0–255. Nhập giá trị rồi ENTER để ghi; dữ liệu thuộc phiên mô phỏng.';
  else if (/^[0-9.\-]$/.test(label)) description = `Nhập «${label}» vào ô đang chọn của BUFFER hoặc VARIABLE. Không tự ghi/chạy chương trình; dùng ENTER theo quy tắc màn hình.`;
  else if (/^\d+–\d+$/.test(label)) description = 'Chọn trang thanh ghi Byte tương ứng để xem và chỉnh giá trị.';
  else if (/^main menu/.test(key)) description = 'Về màn hình thao tác/chuẩn bị trạm; không tự dừng hay chạy robot.';
  else if (/^area$/.test(key)) description = info.inCode ? 'Chuyển focus giữa ô lệnh BUFFER, mã JOB và số dòng.' : 'Chuyển vùng/đưa focus theo màn hình hiện tại; không di chuyển robot.';
  else if (/^page/.test(key)) description = info.inCode ? 'Chuyển con trỏ khoảng 10 dòng; giữ SHIFT để đi ngược trang.' : 'Chuyển trang/nhóm dữ liệu theo màn hình đang mở; không di chuyển robot.';
  else if (/^select$/.test(key)) description = 'Chọn dòng/mục hiện tại và đưa focus vào ô chỉnh sửa. Không phát lệnh chuyển động.';
  else if (/^[←↑↓→]$/.test(label)) description = info.inCode ? 'Điều hướng dòng/con trỏ trong editor; trái/phải dịch vị trí ký tự ở ô đang chọn.' : 'Điều hướng menu, dòng hoặc biến của màn hình hiện tại; không jog robot.';
  else if (/^shift$/.test(key)) description = 'Bật/tắt phím bổ trợ cho PAGE và DIRECT OPEN trên bàn phím tay dạy. Phím Shift vật lý còn yêu cầu HIGH SPEED khi đang giữ ENABLE.';
  else if (/tha noi|^ghim$/.test(key)) description = 'Chuyển khung Teach Pendant giữa bố cục ghim và thả nổi. Khi thả nổi, kéo thanh tiêu đề để đổi vị trí; không ảnh hưởng robot.';
  else if (/phoi canh|mat truoc|tu tren|can robot/.test(key)) description = 'Đổi góc camera quan sát cảnh 3D; không thay tư thế hoặc chương trình robot.';
  else if (/robot \/ base|^world$/.test(key)) description = 'Đổi hệ tọa độ hiển thị số đọc. Không đổi hệ jog hoặc hệ nhập TCP thủ công và không di chuyển robot.';
  else if (/giao dien sang|giao dien toi/.test(key)) description = 'Chuyển giao diện sáng/tối; giữ trạng thái mô phỏng hiện tại.';
  else if (/ket noi lai|thu lai/.test(key)) description = 'Kết nối lại máy chủ Python. Mở CHAY_WEBSITE.cmd đúng thư mục; kết nối lại có thể tạo phiên mới, không tự tiếp tục JOB cũ.';
  else if (/tai lieu|tham khao/.test(key)) description = 'Mở tài liệu tham khảo và giới hạn mô hình EDU-6R; không thực thi lệnh robot.';
  else if (/dong|^×$|tro lai tram/.test(key)) description = 'Đóng thông báo/tài liệu đang hiển thị; không RESET lỗi backend hoặc thay đổi chuyển động robot.';
  else {
    const menu = {job:'Xem chương trình và công đoạn/dòng đang thực thi.',variable:'Xem/sửa biến Integer/Byte bằng ENTER.', 'in/out':'Xem và giả lập input/output của phiên.',robot:'Chọn robot, xem TCP/Joint/TOOL/FORM và vào TEACH.',position:'Mở số đọc/tọa độ và quản lý vị trí robot.',setup:'Cấu hình số bu lông khi trạm cho phép và xem DH.',display:'Chọn camera và các lớp quan sát 3D, không thay chuyển động.',utility:'Mở tiện ích tài liệu, kết nối và giao diện.',edit:'Mở editor JOB CODE; soạn, lưu và CHECK chương trình.',code:'Mở editor JOB CODE cho robot đích.',data:'Chuẩn bị, CHECK và khôi phục kịch bản trạm.',operation:'Mở màn hình chuẩn bị/vận hành trạm.'};
    description = menu[key] || (/huong dan bat dau/.test(key) ? 'Mở lại các bước bắt đầu nhanh trong tay dạy.' : /teach|dieu khien thu cong|set position|diem r1/.test(key) ? 'Mở TEACH cho robot được chọn để jog, nhập tọa độ và quản lý điểm; cần READY + ENABLE cho chuyển động.' : info.tag === 'select' ? 'Chọn giá trị trong danh sách; kiểm tra robot, hệ tọa độ hoặc mục cấu hình ghi bên cạnh trước khi áp dụng.' : info.tag === 'input' || info.tag === 'textarea' ? 'Nhập dữ liệu theo nhãn và đơn vị của ô. Việc sửa bản nháp không tự di chuyển robot; xác nhận bằng nút áp dụng/CHECK tương ứng.' : info.section ? `Thao tác «${label}» trong ${info.section}. Dữ liệu và điều kiện sử dụng theo màn hình này.` : `Thao tác «${label}» của giao diện hiện tại. Kiểm tra nhãn, trạng thái và thông báo kết quả sau khi dùng.`);
  }
  if (info.type === 'range') description = `Đặt SPEED PLAY 10–100%. Đổi khi đang chạy có chuyển tiếp êm khoảng 1–2 giây; 100% là hồ sơ đã giới hạn. TIMER/PULSE không bị rút ngắn. ${teach ? 'Trong TEACH dùng FAST/SLOW và HIGH SPEED, thanh này dành cho PLAY.' : ''}`;
  if (info.type === 'checkbox') description = `Bật/tắt lớp quan sát «${label}» trong cảnh 3D. Không thay đổi tư thế robot, đường đi hoặc kiểm tra va chạm ở backend.`;
  let disabledReason = '';
  if (info.disabled) {
    if (!state || info.offline) disabledReason = 'Chưa kết nối Python hoặc đang chờ phản hồi.';
    else if(info.busy) disabledReason = 'Đang xử lý lệnh, ví dụ CHECK. Chờ phản hồi hoàn tất trước khi gửi thao tác tiếp theo.';
    else if (state.estop) disabledReason = 'E-STOP đang chốt; RESET rồi kiểm tra điều kiện và bật READY lại.';
    else if (state.alarm_latched) disabledReason = 'ALARM va chạm đang chốt; đọc lỗi và RESET trước khi vận hành.';
    else if (remote) disabledReason = 'Đang REMOTE: lệnh tại tay dạy bị khóa; chọn PLAY/TEACH khi cần điều khiển tại đây.';
    else if (/test start/.test(key) && (!p.enable || !p.interlock)) disabledReason = 'Cần TEACH, READY, giữ ENABLE + INTER LOCK và JOB đã CHECK.';
    else if (teach && !p.enable && /[+−-]$|di toi|di chuyen|home/.test(key)) disabledReason = 'Bật READY và giữ ENABLE trước thao tác chuyển động TEACH.';
    else if (/^start|^fwd/.test(key) && !state.servo) disabledReason = 'Servo đang OFF; bật SERVO READY và giữ ENABLE nếu đang TEACH.';
    else if (code && !state.code?.checked && /^start|^fwd|^bwd|test start/.test(key)) disabledReason = 'JOB chưa CHECK hoặc CHECK đã hết hiệu lực sau chỉnh sửa/jog.';
    else if (running) disabledReason = 'Đang có chuyển động; thao tác này chỉ được dùng khi đủ điều kiện dừng/chỉnh sửa của màn hình.';
    else if (held) disabledReason = 'JOB đang HOLD. START để tiếp tục, hoặc STOP trước khi sửa dữ liệu/jog/đổi cấu hình.';
    else disabledReason = 'Chưa đủ điều kiện của thao tác. Kiểm tra chế độ, READY/ENABLE, CHECK, mục đang chọn và BUFFER.';
  }
  const stage = !teach && !code && f.stages?.[f.stage] ? `Công đoạn ${f.stage + 1}: ${f.stages[f.stage]}` : code ? `JOB ${state?.code?.job || state?.code?.filename || ''}${state?.code?.line ? `, dòng ${state.code.line}` : ''}` : state?.phase || '';
  return { title: label, description, disabledReason, context: `${bench?'THÍ NGHIỆM R1':remote ? 'REMOTE' : teach ? `TEACH ${robot}` : code ? `PLAY / CODE ${robot}` : 'PLAY / AUTO'}${stage ? ` — ${stage}` : ''}` };
}
