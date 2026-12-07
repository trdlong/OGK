# Chính sách Quyền riêng tư & Kiểm kê Dữ liệu (OpenGuard Kids Studio v3)

> Phiên bản đồng thuận: **`2026-v3`** · Chu kỳ lưu giữ mặc định: **90 ngày** (`OGK_RETENTION_DAYS=90`).

## 1. Cam kết KHÔNG BAO GIỜ THU THẬP (Danh mục Cấm)

OpenGuard Kids Studio v3 là công cụ đồng hành minh bạch, **tuyệt đối không** triển khai bất kỳ tính năng gián điệp nào sau đây:

1. **Không** chụp màn hình (screenshot), quay phim màn hình, ghi âm micro hay truy cập webcam.
2. **Không** ghi thao tác bàn phím (keylogger), lịch sử clipboard hay mật khẩu của trẻ.
3. **Không** đọc nội dung tin nhắn, email, tập tin cá nhân, hay lịch sử trình duyệt chi tiết (URL đầy đủ, tham số truy vấn `?q=`).
4. **Không** đọc tiêu đề cửa sổ ứng dụng (`GetWindowText`), nội dung văn bản đang soạn thảo hay giải mã HTTPS (MITM TLS).
5. **Không** chạy chế độ ẩn, rootkit, chặn Task Manager (`taskmgr.exe`) hay gửi dữ liệu telemetry ra máy chủ bên thứ ba / CDN ngoài.

---

## 2. Kiểm kê 100% Bảng dữ liệu trong `server/guardcore/schema_models.py`

Mọi dữ liệu chỉ lưu cục bộ trong SQLite WAL (`server/storage/guardcore.db`) tại máy chủ gia đình / phòng Lab:

| Bảng ORM | Mục đích | Trường nhạy cảm & Biện pháp bảo vệ | Thời hạn lưu giữ |
|---|---|---|---|
| `accounts` | Tài khoản Phụ huynh & Quản trị Lab | `password_hash` (Argon2id), `totp_secret` (**AES-256-GCM** `SealedString`), `totp_last_step` chống replay | Đến khi xóa tài khoản |
| `kid_profiles` | Hồ sơ trẻ (`nickname`, `birth_year`, `badge`) | Không lưu họ tên thật/CCCD/ảnh chân dung | Xóa theo yêu cầu phụ huynh (F3.4) |
| `paired_devices` | Thiết bị đã ghép đôi (`label`, `hw_fingerprint`, trạng thái) | `refresh_digest` (SHA-256), `uninstall_verifier` (Argon2id) | Đến khi thu hồi / xóa hồ sơ |
| `device_access_tokens` | Phiên token ngắn hạn 15 phút của Agent | Chỉ lưu `token_digest` (SHA-256), không lưu token gốc | Tự động dọn khi hết hạn / xoay token |
| `pairing_tickets` | Mã ghép đôi dùng 1 lần hiệu lực 10 phút | Chỉ lưu `code_digest` (SHA-256) | Tự động dọn sau hết hạn |
| `parent_consents` | Ghi nhận đồng thuận phụ huynh (`version`, `ip`, `accepted_at`) | Bằng chứng minh bạch trước khi kích hoạt thiết bị | 90 ngày / theo hồ sơ |
| `signed_policies` | Phiên bản chính sách ký số **Ed25519** | `body_json` (JSON quy tắc), `signature_b64` | Phiên bản lịch sử phục vụ NT5 |
| **`activity_events`** | **Nhật ký hoạt động siêu dữ liệu NT2 (đúng 7 trường)** | **`ts`, `device_id`, `child_id`, `type`, `subject` (tên `.exe` hoặc tên miền eTLD+1), `duration_sec`, `policy_id`** (+ `idem_key` chống trùng). Không có trường URL, tiêu đề hay nội dung | **Tự động xóa sau 90 ngày** (`retention.py`) |
| `daily_summaries` | Tổng hợp thời lượng sử dụng theo ngày (`day`, `used_sec`) | Chỉ lưu tổng giây/ngày cho biểu đồ 14 ngày | Tự động xóa sau 90 ngày |
| `device_directives` | Lệnh tức thời từ phụ huynh (`lock_now`, `unlock_now`, `add_bonus`, `sync_policy`, `wipe_local`) | `payload_json` chỉ chứa tham số số phút / cờ trạng thái | Dọn sau 90 ngày |
| `kid_requests` | Đối thoại NT3 (`more_time`, `wrong_block`, lời nhắn) | Văn bản ngắn hai chiều giữa trẻ và phụ huynh | Xóa theo F3.4 hoặc sau 90 ngày |
| `reward_quests` | Nhiệm vụ sao thưởng phút học tập (F1.7) | Tiêu đề nhiệm vụ, số phút thưởng, trạng thái | Xóa theo F3.4 |
| `ledger_entries` | Nhật ký kiểm toán **chuỗi băm SHA-256** (F4.4 + NT5) | `prev_hash` → `entry_hash` chống sửa/xóa ngầm | Bảo toàn chuỗi kiểm toán |
| `web_tokens` | Phiên đăng nhập Web HttpOnly cookie (`ogk_v3_sid`) | `token_digest` (SHA-256), `csrf_secret`, tự hủy khi đổi mật khẩu | Tự dọn khi hết hạn |
| `kid_view_tickets` | Mã 6 số xem "Góc của con" dùng 1 lần | Chỉ lưu `code_digest` (SHA-256), hiệu lực 5 phút | Tự dọn khi hết hạn |

---

## 3. Phân tách Quyền truy cập & Quyền Xóa dữ liệu (F3.4 & F5.6)

- **Phụ huynh (`parent`)**: Chỉ truy cập hồ sơ trẻ do chính mình tạo (kiểm tra sở hữu chống IDOR trên mọi endpoint); được quyền **Xóa lịch sử hoạt động (Wipe)** hoặc **Xóa hoàn toàn hồ sơ trẻ (Delete)** ngay lập tức, đồng thời gửi lệnh `wipe_local` để thiết bị Windows xóa bộ đệm cục bộ.
- **Trẻ em (`child-view`)**: Được quyền xem chính số liệu và quy tắc áp dụng lên mình (NT5), không xem được hồ sơ trẻ khác và không thay đổi được chính sách.
- **Quản trị Lab (`admin`)**: Chỉ xem số liệu thống kê tổng hợp hệ thống (`/api/v2/ops/metrics`), **không bao giờ** truy cập được tên trẻ, danh sách tên miền hay nhật ký hoạt động của gia đình.
