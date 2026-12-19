# VIỆC CẦN LÀM TRƯỚC KHI NỘP ĐỒ ÁN OGK

> Chỉ liệt kê các việc **chưa làm** (cần máy Windows thật / quyền Admin / đo thực nghiệm / quay video / thông tin cá nhân nhóm).

---

## 1. Chạy kiểm thử & Kiểm tra giao diện (Windows + điện thoại)
- [ ] Chạy `setup.bat` trên máy Windows sạch / máy demo (làm đúng theo `README.md` để đảm bảo cài xong trong ≤ 15 phút).
- [ ] Chạy `run_tests.bat` và chụp màn hình kết quả xanh (mong đợi 103/103 test pass).
- [ ] Xem bằng mắt 10 cửa sổ Tray ở DPI thật:
  ```bat
  set PYTHONPATH=agent
  .venv\Scripts\python -m ogk_agent.tray --demo-windows --seconds 4
  ```
- [ ] Mở Dashboard trên điện thoại thật cùng Wi-Fi, kiểm tra cuộn trang (thanh điều hướng dưới & thanh Lưu dính đáy).

---

## 2. Kiểm chứng Windows Service quyền Admin (máy ảo sạch)
Tạo tài khoản Windows chuẩn tên `be-thu` (không dùng trẻ em thật — C4). Chi tiết: `docs/CHUA_KIEM_CHUNG.md`.

### Cài dịch vụ & ACL
- [ ] Chạy `install_agent_service.bat`, đi hết 9 bước không báo `[LOI]`.
- [ ] Kiểm tra dịch vụ:
  ```bat
  sc query OGKAgent
  sc qc OGKAgent
  sc qfailure OGKAgent
  ```
  Mở `services.msc` xác nhận dịch vụ hiện rõ tên & mô tả (C2).
- [ ] Kiểm tra phân quyền `icacls` (F5.7):
  ```bat
  icacls "%ProgramData%\OGK"
  icacls "%ProgramData%\OGK\ipc"
  ```
  Đăng nhập `be-thu`: `token.bin` và `agent.db` bị `Access is denied`, còn `ipc\tray_token` đọc được.

### DNS Proxy cổng 53, DoH & SafeSearch
- [ ] Chạy lệnh kiểm tra:
  ```bat
  netstat -ano | findstr :53
  nslookup www.facebook.com
  nslookup olm.vn
  nslookup www.google.com
  nslookup www.youtube.com
  nslookup use-application-dns.net
  nslookup dns.google
  nslookup -vc www.tiktok.com 127.0.0.1
  ```
- [ ] Mở trình duyệt thật vào `http://www.facebook.com` (trang chặn cổng 80), `https://www.facebook.com` (lỗi cert + thông báo Tray), và tìm Google `"test"` xác nhận có `safe=active` / SafeSearch bật.
- [ ] Kiểm tra khóa DoH trên `chrome://policy`, `edge://policy`, Firefox `about:policies`, và thử DoT cổng `853` (`kdig -d @1.1.1.1 +tls example.com` nếu có công cụ).
- [ ] Dưới `be-thu`, thử đổi DNS card mạng sang `8.8.8.8` → Windows đòi mật khẩu Admin.

### Tray UI, F5.9, Khóa máy, Chặn app & Gỡ cài đặt
- [ ] Đăng nhập `be-thu` thấy biểu tượng khay OGK trong ≤ 20 giây.
- [ ] Tắt `pythonw.exe` trong Task Manager → tự mở lại sau ~15–20 giây.
- [ ] Thử F5.9: tạm đổi tên `%ProgramFiles%\OGK\.venv\Scripts\pythonw.exe` → sau ~60 giây tự dừng (`incident.agent_self_stop`), SCM restart sau 1 phút *(nhớ đổi tên lại)*.
- [ ] Đặt quota 3 phút → cảnh báo → 60s ân hạn → khóa (hiện 111–115); `Alt+F4` lớp phủ vẫn mở lại; `Ctrl+Alt+Del`, `Win+L` vẫn hoạt động.
- [ ] Thử `Win+L` 2 phút và idle 6 phút → `used_today` không tăng.
- [ ] Bằng Admin, lùi đồng hồ 3 tiếng → kiểm `incident.clock_tamper`; thử `taskkill /F` tiến trình python dịch vụ → SCM khởi động lại sau 60 giây.
- [ ] Chặn `notepad.exe` kèm SHA-256 → chép thành `game.exe` trên Desktop rồi chạy → bị tắt trong ≤ 2 giây.
- [ ] Test `uninstall_agent.bat`: sai mật khẩu bị từ chối; đúng mật khẩu gỡ sạch (service, DNS, firewall, DoH registry, `%ProgramData%\OGK`); thử thêm khi ngắt mạng.
- [ ] *(Tùy chọn)* Test Proxy HTTP `F2.8` (`--http-proxy` cổng `8899`).
- [ ] Cập nhật kết quả thật vào cột "Trạng thái" của `docs/TRACEABILITY.md`.

---

## 3. Đo đạc M1, M3, M4 & Xuất lại PDF/DOCX
- [ ] **M1 (Wireshark):** Chụp ảnh bắt gói thật (DNS bị chặn + HTTPS thường) chèn vào `docs/src/BaoCaoKyThuatMang.html`.
- [ ] **M3 (9 kỹ thuật vượt rào):** Thử và điền kết quả thật vào `docs/src/BaoCaoKyThuatMang.html` (IP trực tiếp, VPN, Safe Mode, USB boot, tài khoản khác, kill tiến trình).
- [ ] **M4 (chế độ Service & LAN thật):** Chạy trên máy ảo đã cài service (và server ở máy khác trong LAN):
  ```bat
  .venv\Scripts\python tools\measure_resources.py --pid <PID_dich_vu> --dns-port 53
  .venv\Scripts\python tools\measure_dns.py
  .venv\Scripts\python tools\measure_policy_latency.py
  ```
  Điền số liệu thật vào các ô `[SINH VIÊN ĐO VÀ ĐIỀN]` trong `docs/src/BaoCaoKyThuatMang.html` và `docs/GIAO_THUC.md`.
- [ ] Chạy `build_docs.bat` trên Windows (Edge/Word) để xuất lại `docs/BaoCaoKyThuatMang.pdf`, `docs/GiaiThichCode.pdf`, `docs/BaoCao.docx`.

---

## 4. Báo cáo chính & Video Demo
- [ ] Rà lại bảng phân loại tên miền `server/data/categories.csv`.
- [ ] Đọc qua `docs/BaoCao.docx` — **lưu ý:** chạy `build_docs.bat` sẽ **ghi đè** `BaoCao.docx`, nên chạy `build_docs.bat` **trước** rồi mới mở Word điền **họ tên, MSSV, bảng phân công & % đóng góp**, rà chính tả/mục lục/hình bảng (yêu cầu đề: 20–30 trang, hiện bản nháp ~32 trang tính cả bìa/mục lục/phụ lục).
- [ ] Quay `demo/video.mp4` (5–7 phút, **có phụ đề hoặc thuyết minh tiếng Việt**) theo 13 cảnh trong `demo/KichBanDemo.md` (dùng tài khoản `demo@ogk.lab` / `OgkDemo@2026`, chạy `tools\trust_lab_ca.bat` trước).
- [ ] Kiểm tra & điền cột *"Đã làm"* trong `docs/AI_USAGE.md`.

---

## 5. Commit & Đóng gói nộp Thầy/Cô
- [ ] Commit các thay đổi hiện tại (115 file `GeminiWork/` đã xóa + 16 file cập nhật + các kết quả đo M1/M3/M4 mới).
- [ ] Đảm bảo gói nộp **không** chứa `.env`, `certs/*.key`, `.venv/`, `node_modules/`, `.devdata/`, dữ liệu DB thật.
- [ ] Tập lại câu hỏi *"Phao cứu sinh"* trong `workload/` và luồng vấn đáp liên thông trước khi bảo vệ.
