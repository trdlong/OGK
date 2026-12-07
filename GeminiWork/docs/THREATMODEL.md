# Mô hình Đe dọa (STRIDE) & Kiểm soát OWASP ASVS L2 — OpenGuard Kids Studio v3

## 1. Kiến trúc ranh giới tin cậy (Trust Boundaries)

1. **Ranh giới TB1 (Browser ↔ GuardCore HTTPS `/api/v2`)**: Kênh TLS 1.2+ cục bộ/LAN, cookie phiên `HttpOnly; Secure; SameSite=Strict` (`ogk_v3_sid`), bảo vệ CSRF bằng synchronizer header `X-CSRF-Token` và CSP nghiêm ngặt `default-src 'self'`.
2. **Ranh giới TB2 (GuardAgent ↔ GuardCore HTTPS/WSS)**: Kênh TLS 1.2+ kèm **ghim khóa công khai SPKI SHA-256** (`certs/spki_pin.txt`), xác thực Bearer token ngắn hạn 15 phút + xoay Refresh token có khóa đồng bộ (`threading.Lock`) và thu hồi token cũ ngay lập tức.
3. **Ranh giới TB3 (SignedPolicy ↔ Agent Local Vault)**: Chính sách ký số **Ed25519** (`policy_ed25519.pem`), kiểm tra chữ ký và số phiên bản đơn điệu tăng chống tấn công hạ cấp (rollback).
4. **Ranh giới TB4 (Tray UI ↔ GuardAgent Local IPC)**: Kênh loopback `127.0.0.1:47931` chỉ phục vụ đọc trạng thái minh bạch NT1 và chuyển tiếp yêu cầu NT3.

---

## 2. Phân tích STRIDE & Biện pháp giảm thiểu

| Nhóm STRIDE | Kịch bản đe dọa cụ thể | Biện pháp kỹ thuật đã triển khai trong mã nguồn |
|---|---|---|
| **Spoofing** (Giả mạo) | Tấn công vét cạn mật khẩu, phát lại mã OTP 2FA, giả mạo máy chủ LAN (MITM) | Mật khẩu mạnh (≥10 ký tự, hoa/thường/số/đặc biệt) băm **Argon2id**; khóa tài khoản 15 phút sau 5 lần sai (`accounts.py`); lưu `totp_last_step` chống dùng lại mã TOTP trong cùng bước 30 giây (`crypto_engine.py`); Agent kiểm tra chứng chỉ CA + **SPKI SHA-256 Pin** (`uplink.py`) |
| **Tampering** (Sửa đổi) | Chỉnh sửa chính sách cục bộ, hạ cấp phiên bản chính sách, chỉnh đồng hồ Windows để gian lận giờ, sửa nhật ký kiểm toán, chèn công thức CSV/XML PDF | Chính sách ký **Ed25519** kiểm tra `version >= last_verified_version` (`policy_engine.py`); `MonotonicClock` phát hiện tua ngược và nhảy vọt ngoại tuyến (`monotonic_clock.py`); chuỗi băm **SHA-256 Ledger** phát hiện mọi sửa đổi bản ghi (`ledger.py`); vô hiệu hóa CSV Formula Injection (`=,+,-,@`) và XML-escape ReportLab (`reporting.py`) |
| **Repudiation** (Chối bỏ) | Thay đổi quy tắc hoặc xóa dữ liệu không để lại dấu vết | Mọi hành động nhạy cảm (đăng nhập, bật/tắt 2FA, sửa quy tắc, khóa khẩn cấp, xóa dữ liệu F3.4, phê duyệt NT3) đều ghi vào `ledger_entries` gắn `actor_kind`, `ip`, `before_json`, `after_json`, `entry_hash` |
| **Information Disclosure** (Lộ thông tin) | IDOR xem dữ liệu gia đình khác, Admin xem dữ liệu trẻ em, lộ bí mật lưu trên đĩa, rò rỉ dữ liệu ra CDN ngoài | Kiểm tra sở hữu `account_id == user.id` trên mọi endpoint gia đình; RBAC chặt (`require_parent` chặn `admin`, `require_admin` chặn `parent`, `require_kid_portal` khóa theo `kid_id`); `totp_secret` mã hóa **AES-256-GCM**; Agent lưu bí mật bằng **Windows DPAPI** (`vault.py`); CSP chặn mọi kết nối ngoài, 0 font/script CDN |
| **Denial of Service** (Từ chối dịch vụ) | Bơm payload lớn (chunked transfer encoding), flood login/uninstall, làm treo vòng lặp sự kiện SSE | Pure-ASGI `GuardAsgiMiddleware` đếm byte từng chunk (HTTP `413` nếu vượt `512 KiB`), không dùng `BaseHTTPMiddleware` để không khóa SSE; `RateLimiter` có giới hạn bộ nhớ tối đa chống OOM (`auth_rpm=25`, `uninstall=5/5p`, `global=600/p`) |
| **Elevation of Privilege** (Leo thang đặc quyền) | Trẻ tự đổi tên file `.exe` để vượt chặn, dùng DoH/DoT/IPv6 để vượt lọc DNS, tự gỡ Agent | `ProcessGuard` nhận diện bằng cả tên tiến trình lẫn chữ ký **SHA-256** tập tin thực thi + cooldown 5 giây và bảo vệ `taskmgr.exe` (`process_guard.py`); `DnsShield` hỗ trợ UDP+TCP, chặn tên miền canary/DoH, trả NOERROR rỗng cho AAAA của miền bị chặn và QTYPE 64/65 của SafeSearch (`dns_shield.py`), kèm script chặn DoT 853 và chính sách DoH trình duyệt; gỡ dịch vụ yêu cầu xác thực Argon2id (`uninstall_verifier`) |

---

## 3. Đối chiếu OWASP ASVS (Các mục trọng tâm)

- **V2 (Authentication)**: Argon2id, độ phức tạp mật khẩu, khóa chống brute-force, TOTP 2FA chống replay, đổi mật khẩu tự động hủy toàn bộ phiên Web khác (`accounts.py`).
- **V3 (Session Management)**: Cookie `HttpOnly`, `Secure`, `SameSite=Strict`, CSRF token theo phiên, tách biệt phiên Web và Bearer token Agent.
- **V4 (Access Control)**: Kiểm tra quyền ở tầng phụ thuộc (`auth_guards.py`), tách vai trò `parent` / `admin` / `child-view`, kiểm thử IDOR tự động trong `tests/integration/test_full_system.py`.
- **V6 (Cryptography)**: AES-256-GCM (`OGK_MASTER_KEY` 256-bit bắt buộc từ môi trường), Ed25519 ký chính sách, SHA-256 cho digest token và chuỗi kiểm toán, Windows DPAPI cho kho khóa Agent.
- **V14 (Configuration)**: Không có secret hard-coded trong mã nguồn, cấu hình bảo mật qua `.env`, header chống clickjacking (`X-Frame-Options: DENY`), `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`.
