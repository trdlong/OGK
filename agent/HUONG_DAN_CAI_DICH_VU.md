# Hướng dẫn cài, kiểm tra và gỡ OGK-Agent (chế độ Windows Service)

Chế độ service dùng khi triển khai thật trên máy của trẻ. Demo trong lớp dùng `run_demo.bat` (chế độ dev, không cần Admin).

> ⚠️ Chỉ cài trên máy của **con bạn**, bằng tài khoản **phụ huynh (Administrator)**, sau khi đã giải thích cho con về OGK. Tài khoản của trẻ phải là **Standard User**.

## 1. Chuẩn bị

1. Trên **máy chủ** (máy của phụ huynh hoặc VPS lab): chạy `setup.bat` và `run_server.bat`. Nếu máy trẻ kết nối qua LAN, sinh lại chứng chỉ có IP LAN của máy chủ:
   ```bash
   .venv\Scripts\python tools\gen_certs.py --force --host 192.168.1.10
   ```
   (thay bằng IP thật; chạy lại server sau khi sinh).
2. Chép **cả thư mục dự án** sang máy của trẻ (hoặc clone), nên để ở đường dẫn **không dấu** như `C:\OGK-src`, rồi chạy `setup.bat` một lần (tạo `.venv`).
3. Chép đè `certs\server_pin.txt` và `certs\ca.crt` từ máy chủ sang máy của trẻ. Làm **sau** khi đã sinh chứng chỉ ở bước 1 và chạy `setup.bat` ở bước 2; **không** chép `*.key`.
4. Trên dashboard: tạo hồ sơ trẻ → **Tạo mã ghép đôi**.

## 2. Cài đặt

Nhấp đúp `install_agent_service.bat` → chấp nhận hộp thoại UAC. Script thực hiện:

| Bước | Việc làm | Vì sao |
|---|---|---|
| 1 | Chép `agent`, `assets`, `.venv` vào `%ProgramFiles%\OGK` | Tài khoản trẻ (không phải Admin) không sửa được mã |
| 2 | Tạo `%ProgramData%\OGK`, ACL: chỉ SYSTEM + Administrators; Users không có quyền, trừ thư mục con `ipc` được đọc | F5.7: trẻ không đọc được token, không sửa được chính sách và bộ đếm |
| 3 | Lưu DNS hiện tại của các card mạng vào `dns_backup.json` | Để khôi phục khi gỡ |
| 4 | Hỏi địa chỉ server và mã ghép đôi, chạy `python -m ogk_agent pair <MÃ> --service …` | P1: ghép đôi, nhận khóa công khai ký chính sách |
| 5 | Đăng ký dịch vụ **OGKAgent** (tự khởi động) chạy `python.exe -m ogk_agent.service` | Dịch vụ hiện bình thường trong `services.msc` (không ẩn — C2) |
| 6 | `sc failure … restart/60000` và `sc failureflag OGKAgent 1` | Tự khởi động lại bằng Recovery Options của SCM |
| 7 | Đặt DNS các card về `127.0.0.1`/`::1`; thêm quy tắc tường lửa chặn TCP 853, cổng 53 tới các DNS công cộng phổ biến và UDP 443 (QUIC, để ngắt được trang đang mở khi vừa bị chặn) | F2.3, F2.7 |
| 8 | `tools\browser_policy.bat`: tắt DoH trong Chrome/Edge/Firefox | F2.6 |
| 9 | Đăng ký Tray UI chạy khi đăng nhập (`HKLM\…\Run\OGKTray`) và mở Tray | NT1 |

## 3. Kiểm tra sau khi cài

```bash
sc query OGKAgent
```
Kết quả mong đợi: `STATE : 4 RUNNING`.

```bash
sc qfailure OGKAgent
```
Mong đợi: 3 hành động `RESTART -- Delay = 60000 milliseconds`.

```bash
nslookup www.facebook.com 127.0.0.1
```
Mong đợi: `Address: 127.0.0.1` (bị chặn theo nhóm mạng xã hội).

```bash
nslookup www.google.com 127.0.0.1
```
Mong đợi: địa chỉ của `forcesafesearch.google.com` (SafeSearch).

```bash
nslookup use-application-dns.net 127.0.0.1
```
Mong đợi: `Non-existent domain` (canary DoH).

- Biểu tượng OGK hiện ở khay hệ thống; menu hiện "Còn lại hôm nay: …".
- Nhật ký: `%ProgramData%\OGK\agent.log`.
- Dashboard → Tổng quan: thiết bị **Trực tuyến**.

## 4. Gỡ cài đặt hợp pháp (F4.5)

Chạy `%ProgramFiles%\OGK\uninstall_agent.bat` (hoặc bản trong thư mục dự án) → UAC → **nhập mật khẩu phụ huynh**.

- Có mạng: agent gửi mật khẩu tới server qua kênh TLS đã ghim chứng chỉ; server kiểm Argon2id, ghi `device.uninstalled` vào nhật ký kiểm toán và thu hồi token thiết bị.
- Ngoại tuyến: agent đối chiếu với **bản băm Argon2id** nhận lúc ghép đôi (không lưu mật khẩu), ghi sự cố `uninstall` để gửi khi có mạng.
- Mật khẩu sai → script dừng, OGK giữ nguyên. Server giới hạn 5 lần thử / 5 phút.
- Mật khẩu đúng → dừng và gỡ dịch vụ, khôi phục DNS từ bản lưu, xóa quy tắc tường lửa, gỡ chính sách trình duyệt, gỡ Tray khỏi khởi động, xóa `%ProgramData%\OGK` và `%ProgramFiles%\OGK`.

## 5. Sự cố thường gặp

| Hiện tượng | Xử lý |
|---|---|
| Dịch vụ không lên RUNNING | Xem `%ProgramData%\OGK\agent.log` và Event Viewer → Windows Logs → Application (nguồn `OGKAgent`) |
| "Không mở được cổng DNS 53" | Một dịch vụ khác giữ cổng 53 (ví dụ *Internet Connection Sharing*, Hyper-V *SharedAccess*). `netstat -ano | findstr :53` rồi tắt dịch vụ đó |
| Mất mạng hoàn toàn sau khi cài | DNS proxy không chạy. Tạm thời: `powershell -File "%ProgramFiles%\OGK\tools\dns_config.ps1" -Restore` (cần Admin) |
| Biểu tượng khay không hiện | Đăng xuất/đăng nhập lại; agent tự mở lại Tray trong phiên người dùng. Nếu 60 giây không có biểu tượng, agent tự dừng và SCM khởi động lại sau 1 phút (F5.9) |

Danh sách kiểm chứng chi tiết từng tiêu chí cho phiên có quyền Admin: [`docs/CHUA_KIEM_CHUNG.md`](../docs/CHUA_KIEM_CHUNG.md).
