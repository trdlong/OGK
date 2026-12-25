# Những gì CHƯA được kiểm chứng trong phiên phát triển (cần quyền Admin hoặc thao tác tay)

Phiên phát triển chạy **không có quyền Administrator** trên máy của nhà phát triển (không phải máy ảo). Mọi thứ dưới đây **đã có mã** nhưng **chưa chạy thật**, trừ những mục nêu trong phần cập nhật bên dưới. Các bước này chạy trong terminal Administrator trên **máy ảo** Windows 10/11.

Quy ước: mỗi mục có **Lệnh**, **Mong đợi**, **Tệp mã liên quan**, **Rủi ro đã biết**. Khi kiểm chứng xong, ghi kết quả thật vào cột "Kết quả" của `docs/TRACEABILITY.md`.

**Cập nhật 23/12/2026.** Từ ngày 21/12/2026 OGK-Agent đã được cài làm dịch vụ trên máy ảo Windows (Hyper-V), tài khoản dùng máy là `be-thu` (tài khoản chuẩn). Những mục đã thấy chạy đúng khi tập demo:

- Dịch vụ tự chạy lại sau mỗi lần khởi động máy ảo; Tray tự mở trong phiên `be-thu`, chưa ghép đôi thì hiện cửa sổ nhập mã (mục 1.2, 4.1).
- Edge vào trang bị chặn (`example.com`, `youtube.com`) thì bị chặn qua DNS cổng 53 và có cửa sổ giải thích ghi rõ ai đặt luật (mục 2.10, 2.11).
- YouTube báo "Restricted Mode is enabled by your network administrator" (mục 2.6).
- Luật mới tới máy con và chặn được trang trong khoảng 11 giây kể từ lúc bố mẹ bấm lưu.
- Bố mẹ xóa hồ sơ thì máy con tự quay về trạng thái chưa ghép đôi.

Chiều 23/12/2026 thử thêm bằng bộ đo tự động, cũng trong máy ảo này. Kết quả gốc: `tests/results/m3_vuot_rao.md` và `tests/results/m5_m6_may_ao.md`.

- `be-thu` không đọc được `token.bin`, `agent.db`, không ghi được vào thư mục cài đặt (mục 1.7).
- Dịch vụ là `AUTO_START`, tên hiển thị rõ, Recovery Options 60 giây (mục 1.3, 1.4, 1.5).
- `facebook.com` về `127.0.0.1`, `olm.vn` ra IP thật, Google về địa chỉ SafeSearch, `use-application-dns.net` và `dns.google` không tồn tại (mục 2.3, 2.4, 2.5, 2.7, 2.8).
- `be-thu` không đổi được DNS; hỏi thẳng DNS công cộng phổ biến không có trả lời; cổng 853 bị chặn (mục 3.1, 3.2, 3.5).
- Edge bị ép bật DoH thì `facebook.com` vẫn bị chặn (mục 3.4, phần Edge).
- Trẻ tắt biểu tượng thì OGK mở lại sau 11,2 / 14,2 / 14,2 giây; tắt liên tục thì OGK tự dừng sau 63 giây và chạy lại sau 61 giây (mục 4.2, 4.3).
- Lùi đồng hồ 3 giờ bằng quyền Admin: thời gian còn lại không tăng, nhật ký có `incident.clock_tamper` (lệch −10800 giây) (mục 5.7).
- Kết thúc dịch vụ bằng quyền Admin 3 lần: chạy lại và chặn được web sau 60,7 / 60,7 / 60,7 giây, bộ đếm mất khoảng 5 đến 10 giây (mục 5.8).

Ngày 24/12/2026 sửa lỗi khay của `be-thu` không có biểu tượng sau khi chuyển từ tài khoản bố mẹ sang (QĐ25). Bản sửa đã chạy trên máy ảo: khởi động lại rồi đăng nhập `be-thu` thì biểu tượng và cửa sổ nhập mã hiện. Trường hợp chuyển qua lại khi cả hai tài khoản cùng đang đăng nhập mới chạy bằng unit test (`test_tray_sessions.py`), chưa thử trên máy ảo.

Chiều 25/12/2026 thử trên máy ảo với bản mã mới, có chụp màn hình từng bước. Kết quả:

- Notepad chép thành `game.exe`, chặn bằng SHA-256: ứng dụng không mở được, cửa sổ "Ứng dụng này đang tạm nghỉ" ghi tên `notepad.exe` và đúng lý do bố mẹ viết (mục 6.1, 6.2; chưa bấm giờ).
- "Khóa sau 60 giây": máy con hiện đếm ngược rồi khóa ở giây 60,8. "Khóa ngay", mở khóa và duyệt xin thêm giờ: máy chủ ghi nhận trạng thái mới sau 0,12 giây (mỗi thao tác đo một lần).
- Khởi động lại máy khi đang đếm ngược 60 giây do hết hạn mức: OGK đếm tiếp phần còn lại, không cho thêm lượt mới.
- Phát hiện và sửa hai lỗi giao diện: ô nhập mã ghép đôi không có sẵn con trỏ, lời báo chặn trang nằm đè lên màn khóa.

Các mục còn lại trong tệp này vẫn chưa kiểm chứng: Chrome và Firefox thật (3.3, 3.4), khởi động vào Safe Mode và từ USB (3.6), khóa máy bằng `WTSDisconnectSession` (5.2), sai số đếm giờ 60 phút (5.9), Task Manager và Explorer không bị đóng (6.3), gỡ cài đặt (7), proxy HTTP tùy chọn (7b).

## 0. Chuẩn bị máy ảo

1. Windows 10/11 x64 sạch, Python 3.11+ (tick "Add to PATH" + cài cho *All users* để SYSTEM đọc được thư mục Python).
2. Chép dự án, chạy `setup.bat`, chạy `run_server.bat` (hoặc dùng server ở máy khác).
3. Tạo tài khoản Windows **chuẩn** tên `be-thu` (giả lập tài khoản trẻ). Không dùng trẻ em thật (C4).
4. Dashboard: đăng nhập `demo@ogk.lab` / `OgkDemo@2026`, thêm trẻ, tạo mã ghép đôi.

## 1. Cài dịch vụ — `install_agent_service.bat`

| # | Lệnh | Mong đợi | Tệp | Rủi ro đã biết |
|---|---|---|---|---|
| 1.1 | Nhấp đúp `install_agent_service.bat`, nhập server + mã | Đi hết 9 bước, không báo `[LOI]` | `install_agent_service.bat`, `tools/install_service.py` | Đường dẫn có ký tự tiếng Việt (ví dụ `C:\HỌC TẬP\…`) có thể làm lỗi `robocopy`/`powershell -File`. Nếu lỗi: chép dự án sang `C:\OGK-src` rồi chạy lại |
| 1.2 | `sc query OGKAgent` | `STATE: 4 RUNNING` | `agent/ogk_agent/service.py` | Dịch vụ chạy `%ProgramFiles%\OGK\.venv\pythonservice.exe` dưới LocalSystem (đã thấy chạy trên máy ảo, `sc qc OGKAgent`). Nếu Python gốc cài trong hồ sơ người dùng (`%LOCALAPPDATA%`) mà dịch vụ báo lỗi 1053 thì cài lại Python cho *All users* |
| 1.3 | `sc qc OGKAgent` | `START_TYPE: 2 AUTO_START`, `BINARY_PATH_NAME` đúng | `tools/install_service.py` | |
| 1.4 | `sc qfailure OGKAgent` | 3 × `RESTART -- Delay = 60000` | `install_agent_service.bat` bước 6 | |
| 1.5 | Mở `services.msc` | Thấy "OGK-Agent (ho tro quan ly thoi gian dung may)" có mô tả rõ ràng | `tools/install_service.py` | C2: dịch vụ phải HIỆN |
| 1.6 | `icacls "%ProgramData%\OGK"` và `icacls "%ProgramData%\OGK\ipc"` | `OGK`: chỉ `NT AUTHORITY\SYSTEM:(OI)(CI)(F)` và `BUILTIN\Administrators:(OI)(CI)(F)` (Users KHÔNG có quyền). `OGK\ipc`: thêm `BUILTIN\Users:(OI)(CI)(RX)` | bước 2 | Sửa sau rà mô hình đe dọa: bản cũ cho Users đọc cả thư mục → trẻ đọc được `token.bin` (DPAPI phạm vi máy) |
| 1.7 | Đăng nhập `be-thu`: `type "%ProgramData%\OGK\token.bin"`, `echo x > "%ProgramData%\OGK\agent.db"`, `type "%ProgramData%\OGK\ipc\tray_token"` | Hai lệnh đầu: `Access is denied`. Lệnh thứ ba đọc được (Tray cần) | F5.7, `ipc/local_api.py` | |
| 1.8 | Kiểm `%ProgramData%\OGK\token.bin` là dữ liệu DPAPI (base64), không có chuỗi `access_token` rõ | Không đọc được bản rõ | `agent/ogk_agent/storage/secrets.py` (cờ `CRYPTPROTECT_LOCAL_MACHINE`) | |

## 2. DNS proxy cổng 53 và cấu hình card mạng (F2.3, F2.5, F2.6)

| # | Lệnh | Mong đợi | Tệp |
|---|---|---|---|
| 2.1 | `netstat -ano \| findstr :53` | Tiến trình python của dịch vụ nghe `127.0.0.1:53` UDP và TCP | `agent/ogk_agent/dns/proxy.py` |
| 2.2 | `Get-DnsClientServerAddress` (PowerShell) | Các card đang hoạt động trỏ `127.0.0.1`, `::1` | `tools/dns_config.ps1 -Set` |
| 2.3 | `nslookup www.facebook.com` | `127.0.0.1` | `dns/matcher.py` |
| 2.4 | `nslookup olm.vn` | IP thật | |
| 2.5 | `nslookup www.google.com` | IP của `forcesafesearch.google.com` (so với `nslookup forcesafesearch.google.com 1.1.1.1`) | `dns/safesearch.py` |
| 2.6 | `nslookup www.youtube.com` | IP của `restrict.youtube.com` | |
| 2.7 | `nslookup use-application-dns.net` | `Non-existent domain` | `dns/doh.py` |
| 2.8 | `nslookup dns.google` | `Non-existent domain` | |
| 2.9 | `nslookup -vc www.tiktok.com 127.0.0.1` (TCP) | `127.0.0.1` | `_TCPHandler` |
| 2.10 | Trình duyệt mở `http://www.facebook.com` | Trang "Trang này đang tạm nghỉ" của OGK (cổng 80) | `dns/blockpage.py` |
| 2.11 | Trình duyệt mở `https://www.facebook.com` | Lỗi chứng chỉ của trình duyệt (OGK không can thiệp TLS) **và** Tray hiện cửa sổ "Trang facebook.com đang tạm nghỉ… — luật do Mẹ đặt" có nút "Em nghĩ bị chặn nhầm" | `runtime.on_domain_blocked`, `tray/windows/block.py` |
| 2.12 | Google tìm "test", xem URL kết quả | Có `safe=active` / thông báo SafeSearch bật | |
| 2.13 | Nếu cổng 53 bị chiếm (bật Internet Connection Sharing để thử) | Log ghi thông báo tiếng Việt "Không mở được cổng DNS … netstat …" | `DnsProxy.start` |

## 3. Đối phó vượt rào (F2.6, F2.7, M3)

| # | Lệnh | Mong đợi | Ghi chú trung thực |
|---|---|---|---|
| 3.1 | Đăng nhập `be-thu`, thử đổi DNS card mạng sang 8.8.8.8 | Windows đòi mật khẩu Admin → không đổi được | Biện pháp chính là tài khoản chuẩn |
| 3.2 | Bằng Admin đổi DNS sang một DNS công cộng **không phải** thượng nguồn của OGK (xem dòng “Khong chan …” lúc cài; thường dùng 9.9.9.9) rồi `nslookup www.facebook.com` | Hết thời gian/không trả lời (quy tắc tường lửa chặn cổng 53 tới địa chỉ đó). Đồng thời `nslookup olm.vn` qua 127.0.0.1 vẫn ra IP thật (thượng nguồn của OGK không bị chặn) | `tools/dns_config.ps1` — chỉ chặn danh sách DNS công cộng phổ biến, **trừ** DNS thượng nguồn của OGK (QĐ22); DNS ít phổ biến hoặc DNS của router vẫn đi được → ghi là giới hạn |
| 3.3 | `chrome://policy` | `DnsOverHttpsMode = off`; trong Cài đặt > Bảo mật, mục "Dùng DNS bảo mật" bị khóa | `tools/browser_policy.bat` |
| 3.4 | `edge://policy`, Firefox `about:policies` | Tương tự | |
| 3.5 | Thử DoT: `kdig -d @1.1.1.1 +tls example.com` (nếu có công cụ) | Kết nối TCP 853 bị chặn | quy tắc "OGK - chan DNS-over-TLS (853)" |
| 3.6 | Thử truy cập thẳng bằng IP, VPN, Safe Mode, USB khởi động, tài khoản khác | Ghi kết quả thật vào M3 | Đa số **không chặn được bằng DNS** — đã nêu trong báo cáo |

## 4. Tray UI trong phiên người dùng và chống lạm dụng (NT1, F5.9)

| # | Lệnh | Mong đợi | Tệp |
|---|---|---|---|
| 4.1 | Đăng nhập `be-thu` | Biểu tượng OGK hiện ở khay trong ≤ 20 giây + thông báo "OGK đang chạy để giúp em dùng máy tính hợp lý" | `HKLM\…\Run\OGKTray`, `platform/windows_impl.py::launch_tray`, `service.py::SvcOtherEx` (WTS_SESSION_LOGON) |
| 4.2 | Task Manager → kết thúc `pythonw.exe` của Tray | Trong ~15–20 giây Tray được mở lại (CreateProcessAsUser từ dịch vụ) | `runtime._watch_tray` |
| 4.3 | Làm Tray không thể chạy (đổi tên tạm `%ProgramFiles%\OGK\.venv\Scripts\pythonw.exe`) | Sau ~60 giây: log "Không hiển thị được biểu tượng khay… tự dừng"; nhật ký kiểm toán trên dashboard có `incident.agent_self_stop`; dịch vụ dừng rồi SCM khởi động lại sau 1 phút. **Đổi tên lại sau khi thử** | `runtime._watch_tray`, `service.py` (os._exit(3)) |
| 4.4 | Kiểm tra trong lúc không có biểu tượng | Không có sự kiện mới nào được ghi (`collecting() == False`) | `core/events.py` |

## 5. Khóa máy và đếm giờ thật (F1.1–F1.5)

| # | Thao tác | Mong đợi | Tệp |
|---|---|---|---|
| 5.1 | Đặt quota 3 phút | Cảnh báo (cửa sổ lớn) còn 1 phút → cửa sổ đếm ngược 60 giây → lớp phủ toàn màn hình có số 111–115, nút "Xin bố mẹ thêm giờ" | `tray/windows/warning.py`, `lock.py` |
| 5.2 | Khi đang khóa, Alt+F4 lớp phủ | Lớp phủ mở lại trong ~1 giây; nếu Tray bị kết thúc trong lúc khóa thì dịch vụ gọi `WTSDisconnectSession` (màn hình về trang đăng nhập) và lặp lại mỗi 5 giây | `runtime._lock_fallback` |
| 5.3 | Ctrl+Alt+Del, Win+L khi đang khóa | Vẫn hoạt động bình thường (OGK không chặn phím hệ thống) | |
| 5.4 | Đặt lịch khóa ô hiện tại | Máy khóa trong ≤ 5 giây | `enforcer.py` |
| 5.5 | Win+L 2 phút rồi mở lại (làm được cả ở chế độ dev) | `used_today` trên dashboard không tăng trong 2 phút đó. Chiều ngược lại (đang dùng → có đếm) đã kiểm chứng thật ở chế độ dev ngày 20/11 sau khi sửa lỗi đọc cờ khóa (QĐ19) | `platform/base.py::query_session_locked`, `SvcOtherEx` |
| 5.6 | Không chạm chuột/phím 6 phút | Bộ đếm dừng sau phút thứ 5 | `tray_app.idle_seconds`, `timekeeper.is_active` |
| 5.7 | Bằng Admin lùi đồng hồ hệ thống 3 giờ | Thời gian còn lại không tăng; dashboard → Nhật ký có `incident.clock_tamper`. Lưu ý: tài khoản chuẩn mặc định **không** có quyền đổi giờ hệ thống | `core/clock_guard.py` |
| 5.8 | `taskkill /F` tiến trình python của dịch vụ | Dịch vụ khởi động lại sau 60 giây; bộ đếm mất tối đa 10 giây | Recovery Options, `timekeeper.persist` |
| 5.9 | Đo sai số: dùng máy liên tục 60 phút, so `used_today` với đồng hồ | Sai lệch ≤ 30 giây (unit test `test_accuracy_one_hour_within_30s` đã đạt với đồng hồ giả lập) | |

## 6. Kiểm soát ứng dụng (F2.1, F2.2)

| # | Thao tác | Mong đợi |
|---|---|---|
| 6.1 | Dashboard → Ứng dụng → Luôn chặn `notepad.exe` + SHA-256 (`Get-FileHash C:\Windows\System32\notepad.exe`) | |
| 6.2 | Chép notepad.exe thành `game.exe` trên Desktop, chạy | Tiến trình bị kết thúc trong ≤ 2 giây, cửa sổ "Ứng dụng này đang tạm nghỉ" hiện tên `notepad.exe` và lý do; báo cáo có `blocked_app` |
| 6.3 | Mở Task Manager, Explorer | Không bao giờ bị kết thúc |

Ghi chú: Notepad trên Windows 11 có thể là ứng dụng Store (`WindowsApps`), mã băm khác `System32\notepad.exe`; dùng đúng tệp đã băm.

## 7. Gỡ cài đặt hợp pháp (F4.5)

| # | Thao tác | Mong đợi |
|---|---|---|
| 7.1 | `uninstall_agent.bat`, nhập sai mật khẩu | "[TU CHOI]…", dịch vụ vẫn chạy; nhật ký có `incident.uninstall_denied` |
| 7.2 | Nhập đúng mật khẩu | Dịch vụ bị gỡ, `Get-DnsClientServerAddress` trở về như cũ, quy tắc tường lửa "OGK - …" biến mất, `chrome://policy` không còn DoH, `%ProgramData%\OGK` bị xóa; nhật ký có `device.uninstalled` |
| 7.3 | Ngắt mạng rồi gỡ | Đối chiếu bản băm cục bộ; mật khẩu đúng vẫn gỡ được |

## 7b. Proxy HTTP tùy chọn (F2.8, mặc định tắt)

| # | Thao tác | Mong đợi | Tệp |
|---|---|---|---|
| 7b.1 | Chạy agent với `--http-proxy`; cấu hình trình duyệt dùng proxy `127.0.0.1:8899`; thêm luật `vidu.test/tro-choi` trên trang Website (dùng một trang HTTP thật trong phòng lab thay cho `vidu.test`) | Trang HTTP đúng tiền tố đường dẫn → trang 403 "Trang này đang tạm nghỉ"; đường dẫn khác vẫn mở | `agent/ogk_agent/dns/http_proxy.py` |
| 7b.2 | Mở `https://www.facebook.com` qua proxy | 403 ngay ở bước CONNECT (theo tên máy); trang HTTPS được phép mở bình thường — chứng chỉ vẫn là chứng chỉ thật của trang (OGK không giải mã) | `HttpFilterProxy._tunnel` |

## 8. Phần xem bằng mắt (không chụp được tự động)

- 10 cửa sổ Tray (customtkinter): chạy `python -m ogk_agent.tray --demo-windows --seconds 4` (đặt `PYTHONPATH=agent`). Đã chạy thử **không lỗi** và từ vòng 6 đã **chụp ảnh và xem bằng mắt** ở chế độ dev (`tools/screenshot_tray.py` → `docs/screenshots/tray/`, xem `docs/screenshots/DANH_GIA.md`); còn cần xem trên máy thật của trẻ ở độ phân giải/tỉ lệ DPI khác — kiểm tra: chữ tiếng Việt đủ dấu (phông Nunito/Be Vietnam Pro nạp riêng), không tràn chữ, nút đủ lớn, giọng văn phù hợp học sinh tiểu học.
- Biểu tượng khay đổi màu theo trạng thái (xanh dương / vàng / đỏ / xám — bảng màu QĐ21).
- Thanh điều hướng dưới và thanh Lưu dính đáy trên điện thoại thật khi cuộn (ảnh toàn trang không thể hiện được).

## 9. Việc sinh viên phải tự làm (không phải lỗi mã)

- ~~Đo M4, chụp Wireshark cho M1, thử các kỹ thuật vượt rào M3.~~ → **Đã làm (23/12/2026)** trong máy ảo, kết quả ở `docs/BaoCaoKyThuatMang.pdf`.
- ~~Kiểm chứng tên miền chính thức của Tổng đài 111 (`tongdai111.vn`) và hiệu lực/số điều khoản các văn bản pháp luật được viện dẫn.~~ → **Đã kiểm chứng (19/12/2026):** `tongdai111.vn` là website chính thức của Tổng đài Quốc gia bảo vệ trẻ em 111 (24/7, miễn cước); Luật Bảo vệ dữ liệu cá nhân **91/2025/QH15** (Điều 24 về dữ liệu trẻ em) + Nghị định **356/2025/NĐ-CP** có hiệu lực từ **01/01/2026**, thay thế Nghị định **13/2023/NĐ-CP** (Điều 11, Điều 20). Đã cập nhật trong `docs/PRIVACY.md`.
- Quay video demo.
