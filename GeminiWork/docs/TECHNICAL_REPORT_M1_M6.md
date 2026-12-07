# Báo cáo Kỹ thuật Tổng hợp (M1–M6, F1–F5 & NT1–NT6) — OpenGuard Kids Studio v3

## 1. Tổng quan Kiến trúc Hệ thống

OpenGuard Kids Studio v3 được chia thành 3 khối độc lập giao tiếp qua hợp đồng API `/api/v2` rõ ràng:

```
┌───────────────────────────┐      HTTPS (TLS 1.2+ / Cookie + CSRF)      ┌──────────────────────────────┐
│  Web Dashboard (React 19) │ ◄────────────────────────────────────────► │  GuardCore Server (FastAPI)  │
│  Warm Ivory & Indigo UI   │      SSE (/api/v2/family/stream)           │  8 Domain Routers + SQLite   │
│  + Kid Storybook Portal   │                                            │  Ed25519 + AES-GCM + Ledger  │
└───────────────────────────┘                                            └──────────────▲───────────────┘
                                                                                        │ HTTPS + WSS
                                                                                        │ (SPKI Pinning)
                                                                         ┌──────────────▼───────────────┐
┌───────────────────────────┐      Loopback IPC (127.0.0.1:47931)        │  GuardAgent (Windows Daemon) │
│  Companion Tray (NT1)     │ ◄────────────────────────────────────────► │  ScreenMeter + MonotonicClk  │
│  pystray + tkinter Queue  │                                            │  ProcessGuard + DnsShield    │
└───────────────────────────┘                                            └──────────────────────────────┘
```

---

## 2. Ánh xạ chi tiết Mô-đun M1–M6 và Chức năng F1–F5

### M1 — Quản lý Thời gian, Lịch học & Hạn mức (F1.1–F1.7)
- **Đo thời gian chính xác (`agent/guardagent/screen_meter.py`)**: Dùng Win32 `GetTickCount64()` (không bị tràn sau 24,85 ngày uptime) và kiểm tra phiên desktop hoạt động (`WTSGetActiveConsoleSessionId`) để tránh vòng lặp tại màn hình khóa. Khi người dùng nhàn rỗi đủ 5 phút (`idle_limit_sec = 300`), hệ thống **trừ hồi tố toàn bộ 5 phút đuôi nhàn rỗi** để không tính oan thời gian của trẻ.
- **Chống chỉnh đồng hồ (`agent/guardagent/monotonic_clock.py`)**: Kết hợp `time.monotonic()` với điểm neo thời gian từ máy chủ, phát hiện và khóa gian lận tua ngược đồng hồ Windows cũng như nhảy vọt thời gian khi ngắt mạng.
- **Lộ trình nhắc dịu nhẹ (`agent/guardagent/policy_engine.py`)**: Nhắc mốc **10 phút → 5 phút → 1 phút** trước khi hết giờ, chuyển sang **60 giây ân hạn lưu bài** (`grace`) rồi mới khóa nhẹ (`locked`).
- **Lịch học 7×24 (`dashboard/src/components/HeatmapBrush.tsx`)**: Hỗ trợ vẽ kéo thả trực quan kèm mẫu cài sẵn cho học sinh Tiểu học / THCS.
- **Nhiệm vụ thưởng phút (`domains/dialogue.py` & `kid_portal.py`)**: Phụ huynh giao nhiệm vụ → Trẻ bấm nhận hoàn thành trên Góc của con → Phụ huynh duyệt và tự động gửi lệnh `add_bonus` xuống thiết bị.

### M2 — Lọc Web DNS Shield, SafeSearch & Chống vượt lọc (F2.1–F2.5)
- **Danh mục phân loại 100% an toàn (`guardcore/data/domain_catalog.csv`)**: Hơn 220 tên miền hợp pháp (Giáo dục, Giải trí trẻ em, Mạng xã hội, Trò chơi, DoH, Quảng cáo/Theo dõi) và 10 miền mô phỏng RFC 2606 `.example` — **tuyệt đối không chứa bất kỳ tên miền người lớn nào**.
- **DNS Proxy cục bộ UDP + TCP (`agent/guardagent/dns_shield.py`)**:
  - Luôn cho phép ngoại lệ khẩn cấp **NT6** (`tongdai111.vn`, `moet.gov.vn`, `chinhphu.vn`).
  - Ép **SafeSearch** (Google, Bing, YouTube Restricted, DuckDuckGo) qua bản ghi `A` và trả `NOERROR` rỗng cho truy vấn `AAAA` / `SVCB (64)` / `HTTPS (65)` để ngăn trình duyệt đi vòng IPv6/QUIC.
  - Chặn các điểm cuối DNS-over-HTTPS (DoH) phổ biến + cung cấp `tools/doh_policy_on.bat` (chính sách Edge/Chrome) và `tools/configure_dns.ps1` (chặn DoT cổng 853 TCP+UDP nhưng **bảo toàn DHCP IP/Gateway**).
  - Phục vụ **Trang chặn thân thiện NT4** trên cả `127.0.0.1` và `::1`, giải thích lý do rõ ràng kèm nút "Báo chặn nhầm" gửi về Agent.
- **Bộ mô phỏng kiểm tra tên miền trực tiếp (`/api/v2/policies/{kid_id}/simulate-domain`)**: Cho phép phụ huynh và hội đồng chấm thi kiểm tra ngay kết quả quyết định của bất kỳ tên miền nào (NT6 / Allow / Block / Category / SafeSearch) ngay trong giao diện `Quy tắc`.

### M3 — Quản lý Ứng dụng & Bảo vệ tiến trình (F2.6–F2.8)
- `agent/guardagent/process_guard.py` kiểm soát theo **Danh sách chặn (Denylist)** hoặc **Chỉ cho phép học tập (Allowlist)**, hỗ trợ hạn mức riêng theo nhóm danh mục (`games`, `social`).
- Phát hiện đổi tên tệp thực thi thông qua **băm SHA-256** nội dung tệp `.exe`, khử trùng lặp đa tiến trình trình duyệt (multi-process Chrome/Edge) bằng cooldown 5 giây và **luôn bảo vệ các tiến trình hệ thống bao gồm `taskmgr.exe`** (không bao giờ chặn Task Manager theo Danh mục Cấm).

### M4 — Minh bạch NT1, Đối thoại NT3 & Góc của con NT5 (F3.1–F3.4)
- Khay hệ thống `pystray` + hộp thoại `tkinter` an toàn đa luồng (`agent/guardagent/tray_ui/companion.py`) cập nhật menu động qua `update_menu()`.
- **Góc của con (`dashboard/src/views/KidStoryPortal.tsx`)** có 5 thẻ rõ ràng: *Hôm nay*, *Luật & giờ*, *Nhiệm vụ sao*, *Minh bạch NT1*, *Trợ giúp 111* — chia sẻ đồng nhất dữ liệu với phụ huynh.
- Phụ huynh có quyền **Xóa lịch sử (Wipe)** hoặc **Xóa hồ sơ trẻ (Delete)** (F3.4) kèm đồng bộ xóa bộ đệm trên máy trạm.

### M5 — Phân tích, Báo cáo & Chuỗi kiểm toán SHA-256 (F4.1–F4.4)
- Biểu đồ SVG 2 lớp (cột thời lượng hằng ngày + đường xu hướng trung bình + thanh phân bổ ứng dụng/tên miền/lượt chặn) xây dựng thuần không phụ thuộc thư viện nặng hay CDN.
- Xuất báo cáo **CSV** (chống Formula Injection) và **PDF tiếng Việt có dấu** (dùng phông hệ thống Windows Segoe UI / Arial, XML-escape chống lỗi phân tích ReportLab).
- Nhật ký kiểm toán `ledger_entries` nối chuỗi băm SHA-256 có API kiểm chứng toàn vẹn `/api/v2/analytics/ledger/verify`.

### M6 — Bảo mật Hệ thống, Mật mã & Phân quyền (F5.1–F5.6)
- Xác thực **Argon2id**, khóa đăng nhập 15 phút sau 5 lần sai, **TOTP 2FA** (sinh mã **QR ISO-18004 SVG hoàn toàn offline** ngay trên trình duyệt bằng thư viện nội bộ `qrcode-generator`) chống replay mã cũ.
- Pure-ASGI `GuardAsgiMiddleware` kiểm soát kích thước thân gói tin cả dạng chunked (`512 KiB`), giới hạn tần suất (rate limit), đồng bộ CSRF và CSP `default-src 'self'`.
- Phân quyền RBAC chặt chẽ tách biệt 3 vai trò: `parent` (cô lập từng gia đình chống IDOR), `child-view` (chỉ đọc hồ sơ chính mình + nhận nhiệm vụ), `admin` (chỉ xem chỉ số hệ thống không PII).

---

## 3. Hạn chế trung thực & Hướng phát triển

1. **Phạm vi mạng**: DNS Shield bảo vệ tốt trong môi trường gia đình/Windows chuẩn; nếu người dùng sử dụng VPN mã hóa riêng từ ngoài hệ thống thì cần kết hợp chính sách tường lửa mức router hoặc quản trị Windows Standard User (không cấp quyền Local Admin cho tài khoản của trẻ).
2. **Triển khai dịch vụ hệ thống**: Chế độ `--dev` chạy không cần quyền Administrator để thuận tiện thuyết trình/demo; chế độ `service` (`install_service.bat` + `configure_dns.ps1`) yêu cầu chạy quyền Administrator và chỉ áp dụng cho máy tính Windows thực.
3. **Hướng mở rộng**: Hỗ trợ đồng bộ đa thiết bị (laptop + máy tính bảng) qua máy chủ LAN, nhận diện ứng dụng cài đặt mới để gợi ý phân loại thông minh cục bộ (không gửi dữ liệu ra đám mây).
