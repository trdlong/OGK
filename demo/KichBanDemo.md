# Kịch bản quay video demo OGK (5–7 phút)

**Chuẩn bị:** máy ảo hoặc máy của nhóm (không dùng trẻ em thật — C4). Chạy `setup.bat` trước. Mở sẵn: trình duyệt (dashboard), điện thoại cùng mạng (tùy chọn), phần mềm quay màn hình. Tăng cỡ chữ trình duyệt 110–125% để video dễ đọc. Có thể giảm hạn mức xuống 3 phút để kịp thời lượng.

**Người dẫn:** 1 bạn thuyết minh, 1 bạn thao tác "phụ huynh", 1 bạn thao tác "máy của con".

| Cảnh | Thời lượng | Thao tác trên màn hình | Lời thuyết minh (gợi ý) | Tiêu chí nghiệm thu |
|---|---|---|---|---|
| 1. Mở đầu | 0:00–0:25 | Màn hình README / sơ đồ kiến trúc | "OGK là công cụ đồng hành, không phải phần mềm theo dõi lén. Hệ thống gồm OGK-Agent trên máy của con, OGK-Server và dashboard cho bố mẹ." | — |
| 2. Khởi động | 0:25–0:50 | Nhấp đúp `run_demo.bat`; 3 cửa sổ mở; trình duyệt vào `https://localhost:8443` | "Một cú nhấp đúp, không cần quyền Administrator. Kết nối luôn mã hóa TLS." | Mục 9 `run_demo.bat` |
| 3. Đăng nhập | 0:50–1:10 | Đăng nhập `demo@ogk.lab`; thu nhỏ trình duyệt về khổ điện thoại để thấy thanh điều hướng dưới | "Mật khẩu băm bằng Argon2id; sai 5 lần sẽ khóa 15 phút. Giao diện dùng tốt trên điện thoại." | F5.1, 8.1 |
| 4. Thêm trẻ và ghép đôi | 1:10–2:00 | Trẻ và thiết bị → Thêm trẻ "Na" → Tạo mã ghép đôi: cuộn nội dung đồng ý, tick, nhập lại mật khẩu → mã 8 ký tự + đếm ngược → nhập mã ở cửa sổ OGK của máy con | "Đây là điểm ghi nhận sự đồng ý của cha mẹ theo Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 (Điều 24): lưu ai, lúc nào, IP nào, phiên bản văn bản. Mã dùng một lần, hết hạn sau 10 phút." | P1 |
| 5. Minh bạch với trẻ | 2:00–2:30 | Biểu tượng OGK ở khay + thông báo "OGK đang chạy…"; mở menu → "Ứng dụng này ghi nhận gì về em" | "Con luôn thấy biểu tượng OGK. Trang này viết cho học sinh tiểu học: OGK có ghi gì, KHÔNG ghi gì." | NT1, NT2 |
| 6. Đặt hạn mức 3 phút | 2:30–2:55 | Thời gian → ngày thường 3 phút → Lưu → thông báo "Đã lưu — sẽ áp dụng trong vòng 1 phút" rồi "Máy của con đã nhận luật mới" | "Chính sách có số phiên bản và chữ ký Ed25519; máy con từ chối chính sách bị sửa. Thực tế áp dụng chỉ trong khoảng một phần mười giây." | F1.1, F4.2, F4.3 |
| 7. Cảnh báo, ân hạn, khóa | 2:55–4:00 | (Có thể tua nhanh) cửa sổ "Còn 1 phút nữa thôi. Em lưu bài lại nhé!" → đếm ngược 60 giây → màn hình khóa có số 111–115 | "Không khóa đột ngột: cảnh báo trước 10, 5, 1 phút và 60 giây để lưu bài. Màn hình khóa luôn hiện số khẩn cấp và không chặn Ctrl+Alt+Del." | F1.4, NT6 |
| 8. Trẻ có tiếng nói | 4:00–4:40 | Trên màn hình khóa: "Xin bố mẹ thêm giờ" → chọn 15 phút + lý do → Dashboard: Yêu cầu của con → Đồng ý + lời nhắn → máy con mở khóa trong vài giây, hiện lời nhắn | "Mọi yêu cầu đều phải có lời phản hồi. Lệnh đi qua WebSocket, dưới 5 giây." | NT3, P3 |
| 9. Chặn web có giải thích | 4:40–5:20 | Trên máy con mở `http://www.facebook.com` → trang "Trang này đang tạm nghỉ"; mở Google → SafeSearch bật | "Lọc bằng DNS proxy cục bộ, chặn cả tên miền con. Luôn nói rõ lý do và ai đặt luật, không giả lỗi mạng. Danh sách an toàn như Tổng đài 111 không bao giờ bị chặn." | F2.3, F2.5, NT4, NT6 |
| 10. Chặn ứng dụng đổi tên | 5:20–5:45 | Ứng dụng → chặn notepad.exe kèm SHA-256 → chạy bản sao đã đổi tên `game.exe` → bị đóng + cửa sổ giải thích | "Nhận diện bằng mã băm SHA-256 nên đổi tên tệp không qua mặt được." | F2.1, F2.2 |
| 11. Báo cáo & minh bạch hai chiều | 5:45–6:20 | Báo cáo (biểu đồ, top 10, xuất PDF) → trang "Hôm nay em đã dùng gì" và "Luật của em và ai đã đổi" | "Con xem cùng bộ số liệu với bố mẹ và xem được ai đổi luật, lúc nào." | F3.2, F3.3, NT5, F4.4 |
| 12. Quyền riêng tư | 6:20–6:45 | Cài đặt → Xóa toàn bộ dữ liệu của con tôi (2 bước) → trạng thái chờ thiết bị xác nhận | "Dữ liệu tự xóa sau 90 ngày; bố mẹ xóa được ngay, trên cả máy chủ lẫn máy của con." | F3.4 |
| 13. Kết | 6:45–7:00 | `run_tests.bat` xanh (103 test) | "Toàn bộ kiểm thử tự động chạy không cần Internet, không cần quyền Admin." | Mục 10 |

**Lưu ý khi quay:**
- Quay trên MỘT máy (chế độ dev): cửa sổ **"Màn hình của em" (giả lập máy của trẻ)** tự mở ở mép phải màn hình — đặt trình duyệt dashboard bên trái, cửa sổ này bên phải để người xem thấy cả hai phía (thời gian còn lại, khóa, yêu cầu và câu trả lời cập nhật mỗi giây). Màn hình khóa cũng là cửa sổ "giả lập máy của trẻ". Muốn cảnh 7 có màn hình khóa phủ toàn màn hình như máy thật, đặt `OGK_TRAY_FULLSCREEN=1` trước khi chạy Tray và dùng **điện thoại** mở dashboard để mở khóa (vì màn hình máy tính bị che).
- Không để lộ mật khẩu thật, email cá nhân; dùng tài khoản demo.
- Nếu trình duyệt cảnh báo chứng chỉ, tin cậy CA phòng lab trước (README mục 4) để video gọn.
- Chế độ dev dùng DNS cổng 5353/15353: để demo cảnh 9 trên trình duyệt thật cần chế độ service (DNS card mạng về 127.0.0.1). Nếu chỉ có chế độ dev, quay `tools\dns_dev_check.py` thay thế và nói rõ.
- Lưu video thành `demo/video.mp4` (không commit nếu quá lớn — nộp theo hướng dẫn của giảng viên).
