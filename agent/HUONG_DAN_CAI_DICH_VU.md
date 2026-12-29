# Hướng dẫn cài đặt, kiểm tra và gỡ OGK-Agent (chế độ Windows Service)

Chế độ Windows Service dùng khi triển khai trên máy của trẻ (hoặc máy ảo thử nghiệm). Để chạy demo nhanh trên một máy không cần quyền Administrator, sử dụng `run_demo.bat` theo hướng dẫn tại `README.md`.

Lưu ý: chỉ cài đặt OGK trên máy tính của con em trong gia đình bằng tài khoản phụ huynh có quyền Administrator, sau khi đã thông báo cho trẻ. Tài khoản dùng hằng ngày của trẻ phải là tài khoản chuẩn (Standard User).

## 1. Chuẩn bị

1. Trên máy chủ (máy của phụ huynh hoặc VPS phòng lab), chạy `setup.bat` rồi chạy `run_server.bat`. Nếu máy trẻ kết nối qua mạng nội bộ, sinh lại chứng chỉ kèm địa chỉ IP LAN của máy chủ rồi khởi động lại máy chủ:
   ```bash
   .venv\Scripts\python tools\gen_certs.py --force --host 192.168.1.10
   ```
2. Sao chép thư mục mã nguồn sang máy của trẻ tại một đường dẫn không chứa dấu tiếng Việt (ví dụ `C:\OGK-src`) và chạy `setup.bat` để tạo môi trường `.venv`.
3. Sao chép đè hai tệp `certs\server_pin.txt` và `certs\ca.crt` từ máy chủ sang thư mục `certs` trên máy của trẻ (thực hiện sau bước 1 và bước 2; không sao chép các tệp `*.key`).
4. Trên dashboard, vào mục "Trẻ và thiết bị", tạo hồ sơ trẻ rồi tạo mã ghép đôi.

## 2. Cài đặt dịch vụ

Chạy `install_agent_service.bat` và chấp nhận hộp thoại nâng quyền UAC. Script lần lượt thực hiện 9 bước sau:

| Bước | Thao tác | Mục đích |
| --- | --- | --- |
| 1 | Sao chép `agent`, `assets` và `.venv` vào `%ProgramFiles%\OGK` | Tài khoản chuẩn của trẻ không sửa được mã nguồn |
| 2 | Tạo `%ProgramData%\OGK`, đặt ACL chỉ cho SYSTEM và Administrators; riêng thư mục con `ipc` cấp quyền chỉ đọc cho Users | F5.7: ngăn tài khoản trẻ đọc token, sửa chính sách hoặc bộ đếm |
| 3 | Lưu cấu hình DNS hiện tại của các card mạng vào `dns_backup.json` | Khôi phục DNS khi gỡ cài đặt |
| 4 | Nhập địa chỉ máy chủ và mã ghép đôi, chạy `python -m ogk_agent pair <MÃ> --service` | P1: ghép đôi thiết bị và nhận khóa công khai Ed25519 |
| 5 | Đăng ký dịch vụ `OGKAgent` (tự khởi động) chạy `.venv\pythonservice.exe` | Dịch vụ hiển thị công khai trong `services.msc` (không ẩn, C2) |
| 6 | Cấu hình `sc failure` tự khởi động lại sau 60 giây và bật `sc failureflag OGKAgent 1` | Tự phục hồi qua Recovery Options của SCM |
| 7 | Chuyển DNS các card mạng về `127.0.0.1` và `::1`; thêm luật tường lửa chặn TCP 853, UDP 443 (QUIC) và cổng 53 tới DNS công cộng phổ biến | F2.3, F2.7 và hỗ trợ ngắt trang đang mở khi vừa bị chặn |
| 8 | Chạy `tools\browser_policy.bat` để đặt chính sách tắt DoH trên Chrome, Edge và Firefox | F2.6 |
| 9 | Đăng ký Tray UI tự chạy khi đăng nhập (`HKLM\...\Run\OGKTray`) và khởi chạy Tray | NT1 |

## 3. Kiểm tra sau khi cài đặt

Kiểm tra trạng thái dịch vụ và cấu hình phục hồi:

```bash
sc query OGKAgent
sc qfailure OGKAgent
```

Kết quả mong đợi lần lượt là `STATE : 4 RUNNING` và ba hành động `RESTART -- Delay = 60000 milliseconds`.

Kiểm tra lọc DNS, SafeSearch và canary DoH:

```bash
nslookup www.facebook.com 127.0.0.1
nslookup www.google.com 127.0.0.1
nslookup use-application-dns.net 127.0.0.1
```

Kết quả mong đợi: `www.facebook.com` trả về `127.0.0.1` (bị chặn theo nhóm mạng xã hội), `www.google.com` trả về IP của `forcesafesearch.google.com` và `use-application-dns.net` báo `Non-existent domain`.

Ngoài ra, kiểm tra biểu tượng OGK đã xuất hiện ở khay hệ thống (menu hiển thị thời gian còn lại hôm nay), tệp nhật ký `%ProgramData%\OGK\agent.log` có ghi nhận hoạt động và trang Tổng quan trên dashboard báo thiết bị trực tuyến.

## 4. Gỡ cài đặt hợp pháp (F4.5)

Đăng nhập tài khoản Administrator, chạy `%ProgramFiles%\OGK\uninstall_agent.bat` (hoặc tệp trong thư mục dự án), xác nhận UAC và nhập mật khẩu đăng nhập dashboard của phụ huynh:

- Khi có mạng: agent gửi mật khẩu tới máy chủ qua kênh TLS đã ghim chứng chỉ; máy chủ xác minh Argon2id, ghi `device.uninstalled` vào nhật ký kiểm toán và thu hồi token thiết bị.
- Khi ngoại tuyến: agent đối chiếu với bản băm Argon2id nhận lúc ghép đôi và ghi sự cố `uninstall` để đồng bộ khi có mạng.
- Nếu nhập sai mật khẩu, script dừng lại và giữ nguyên dịch vụ (máy chủ giới hạn 5 lần thử trong 5 phút).
- Khi xác minh thành công, script dừng và gỡ dịch vụ, khôi phục DNS từ bản sao lưu, xóa luật tường lửa, gỡ chính sách trình duyệt, xóa mục tự chạy của Tray và xóa sạch `%ProgramData%\OGK` cùng `%ProgramFiles%\OGK`.

## 5. Xử lý sự cố thường gặp

<<<<<<< Updated upstream
| Hiện tượng | Xử lý |
|---|---|
| Dịch vụ không lên RUNNING | Xem `%ProgramData%\OGK\agent.log` và Event Viewer → Windows Logs → Application (nguồn `OGKAgent`) |
| "Không mở được cổng DNS 53" | Một dịch vụ khác giữ cổng 53 (ví dụ *Internet Connection Sharing*, Hyper-V *SharedAccess*). `netstat -ano \| findstr :53` rồi tắt dịch vụ đó |
| Mất mạng hoàn toàn sau khi cài | DNS proxy không chạy. Tạm thời: `powershell -File "%ProgramFiles%\OGK\tools\dns_config.ps1" -Restore` (cần Admin) |
| Biểu tượng khay không hiện | Đăng xuất/đăng nhập lại; agent tự mở lại Tray trong phiên người dùng. Nếu 60 giây không có biểu tượng, agent tự dừng và SCM khởi động lại sau 1 phút (F5.9) |
=======
| Hiện tượng | Cách xử lý |
| --- | --- |
| Dịch vụ không đạt trạng thái `RUNNING` | Kiểm tra `%ProgramData%\OGK\agent.log` và Event Viewer (Windows Logs, Application, nguồn `OGKAgent`) |
| Báo lỗi không mở được cổng DNS 53 | Có dịch vụ khác chiếm cổng 53 (ví dụ Internet Connection Sharing hoặc Hyper-V SharedAccess); chạy `netstat -ano \| findstr :53` để xác định và dừng dịch vụ chiếm cổng |
| Mất truy cập mạng sau khi cài | DNS proxy chưa chạy; khôi phục tạm bằng lệnh Admin `powershell -File "%ProgramFiles%\OGK\tools\dns_config.ps1" -Restore` |
| Biểu tượng khay không hiện | Đăng xuất rồi đăng nhập lại để dịch vụ mở lại Tray trong phiên người dùng; nếu quá 60 giây không có biểu tượng, agent tự dừng và SCM khởi động lại sau 1 phút (F5.9) |
>>>>>>> Stashed changes
