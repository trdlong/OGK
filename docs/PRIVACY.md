# Chính sách quyền riêng tư của OGK — bản dành cho phụ huynh

> *"Công cụ đồng hành, không phải phần mềm theo dõi lén."*
> Tài liệu này đáp ứng F3.5: mỗi trường dữ liệu OGK lưu đều có **mục đích**, **thời hạn lưu** và **ai xem được**. Bảng ở mục 4 được lập từ lược đồ thật trong `server/app/models/core.py` (15 bảng, 124 cột — đếm bằng `Base.metadata` của SQLAlchemy). Nếu lược đồ thay đổi mà tài liệu này chưa được cập nhật thì tài liệu này **sai** và phải sửa trước khi nộp.
> Phiên bản bản đồng ý đang dùng trong mã: `consent_version = "2026.1"` (`server/app/config.py`).

## 1. Tóm tắt trong một phút

| Câu hỏi | Trả lời ngắn |
|---|---|
| OGK ghi gì về con? | Tên ứng dụng (ví dụ `scratch.exe`), tên miền cấp hai (ví dụ `olm.vn`), thời lượng, thời điểm. Ngoài ra là các yêu cầu con chủ động gửi (xin thêm giờ, báo chặn nhầm) và nhiệm vụ bố mẹ giao. |
| OGK **không** ghi gì? | Tin nhắn, email, tài liệu, địa chỉ trang đầy đủ (URL), tiêu đề cửa sổ, phím gõ, ảnh màn hình, nội dung clipboard. Xem mục 3. |
| Lưu bao lâu? | Dữ liệu sử dụng: **90 ngày**, sau đó tác vụ nền tự xóa (chạy khi máy chủ khởi động và mỗi 6 giờ). |
| Ai xem được? | Phụ huynh sở hữu tài khoản **và chính con** (con xem cùng bộ báo cáo — NT5). Không ai khác qua giao diện. |
| Có gửi cho bên thứ ba không? | **Không.** Không analytics, không CDN, không phông chữ tải từ mạng, không báo lỗi từ xa (C3). |
| Xóa được không? | Có. Nút "Xóa toàn bộ dữ liệu của con tôi" xóa **đồng thời** trên máy chủ và trong bộ nhớ đệm của máy con (mục 8). Có thể xóa **hẳn hồ sơ của con** cùng mọi dữ liệu liên quan (mục 8.2). |
| Con có biết không? | Có. Biểu tượng OGK **luôn** hiện ở khay hệ thống; nếu biểu tượng không hiện được, OGK **ngừng thu thập và tự dừng** (F5.9). |

## 2. Phạm vi sử dụng hợp pháp (chống lạm dụng — F5.9)

OGK **chỉ** được dùng bởi **cha mẹ hoặc người giám hộ hợp pháp** để hỗ trợ **con chưa thành niên của chính mình** dùng máy tính hợp lý, trên máy tính mà gia đình có quyền quản lý.

**Cấm** dùng OGK để theo dõi người trưởng thành (vợ/chồng, người yêu, nhân viên, người thân đã trưởng thành…) hoặc cài lên máy của người khác khi chưa có sự đồng ý. Hành vi đó có thể vi phạm pháp luật về bảo vệ dữ liệu cá nhân và bí mật đời sống riêng tư.

OGK được thiết kế để **khó dùng sai mục đích** (chi tiết và rủi ro còn lại ở `docs/THREATMODEL.md`, mối đe dọa T13):

- Không có "chế độ ẩn": biểu tượng khay luôn hiện, thông báo "OGK đang chạy để giúp em dùng máy tính hợp lý" mỗi lần khởi động (`agent/ogk_agent/runtime.py::AgentRuntime.run`).
- Không hiện được biểu tượng → mở lại Tray sau 15 giây, sau 60 giây **ngừng thu thập, ghi sự cố, tự dừng** (`runtime.py::_watch_tray`, `collecting`).
- Dịch vụ Windows hiện tên và mô tả rõ, không ẩn tiến trình, không chặn Task Manager (`apps/app_controller.py::PROTECTED` chứa `taskmgr.exe`).
- Dữ liệu thu thập tối thiểu (mục 4) — không có gì đáng giá để "theo dõi lén" một người lớn: không tin nhắn, không URL, không ảnh màn hình.
- Có đường gỡ cài đặt hợp pháp bằng mật khẩu phụ huynh (`uninstall_agent.bat`, F4.5).

## 3. Những gì OGK KHÔNG BAO GIỜ thu thập

| Không thu | Bảo đảm trong mã |
|---|---|
| Nội dung tin nhắn, email, tài liệu (C1) | Agent chỉ đọc: tên tiến trình + SHA-256 tệp thực thi (`apps/app_controller.py`), tên miền trong truy vấn DNS (`dns/proxy.py`), thời điểm thao tác cuối qua `GetLastInputInfo` (`tray/tray_app.py::idle_seconds` — không đọc nội dung phím). |
| Địa chỉ trang đầy đủ (URL) | Không có cột URL nào. Agent chỉ thấy tên miền (DNS), không giải mã HTTPS. `EventRecorder.record` (agent) và `event_service.subject_is_safe` (server) từ chối `subject` chứa `/`, `\`, `?`, `://`, `#`, `@`. |
| Tiêu đề cửa sổ | Không gọi `GetWindowText`/`GetForegroundWindow` — kiểm tự động bởi `tests/unit/test_forbidden.py::test_agent_and_server_have_no_surveillance_apis`. |
| Phím gõ (keylogger) | Không có `SetWindowsHookEx`, `WH_KEYBOARD`, `pynput` — cùng test trên. |
| Ảnh chụp màn hình | Không có `ImageGrab`, `BitBlt`, `PrintWindow` trong `agent/` và `server/` — cùng test trên. |
| Nội dung clipboard | Không có `OpenClipboard`, `GetClipboardData`, `pyperclip` — cùng test trên. |
| Đường dẫn tệp, tham số dòng lệnh của ứng dụng | Sự kiện chỉ ghi **tên** ứng dụng (`AppController.scan_once`). Đường dẫn tệp thực thi chỉ dùng **trong RAM** để tính SHA-256 (`apps/hashing.py::HashCache`, không ghi đĩa). |
| Vị trí, camera, micro | Không có mã; header `Permissions-Policy: camera=(), microphone=(), geolocation=()` (`server/app/main.py`). |

## 4. Bảng dữ liệu trên máy chủ (khớp 100% `server/app/models/core.py`)

**Ký hiệu cột "Lưu dạng":**
- **AES-GCM** — cột kiểu `EncryptedText`: mã hóa AES-256-GCM, nonce 12 byte ngẫu nhiên mỗi lần ghi, khóa từ biến môi trường `OGK_DATA_KEY` (`server/app/security/crypto.py`). Lộ tệp CSDL mà không có khóa thì không đọc được; sửa bản mã thì giải mã báo lỗi.
- **SHA-256** — chỉ lưu bản băm của token/mã ngẫu nhiên entropy cao (`crypto.sha256_hex`); máy chủ không giữ bản rõ.
- **Argon2id** — bản băm mật khẩu (passlib, 64 MiB, 3 vòng, 4 luồng — `server/app/security/passwords.py`).
- **Rõ** — lưu bản rõ (kèm lý do vì sao không cần mã hóa).

**Ký hiệu cột "Ai xem được":** **PH** = phụ huynh sở hữu tài khoản (dashboard) · **Trẻ** = chính trẻ qua trang của em (vai trò `child-view`) hoặc Tray · **Agent** = máy tính của trẻ đã ghép đôi (API thiết bị, Bearer token) · **Nội bộ** = chỉ mã máy chủ dùng, không hiện trên giao diện nào.
Lưu ý trung thực: **người vận hành máy chủ** (người có quyền đọc tệp `server/instance/ogk.db` và tệp `.env` chứa `OGK_DATA_KEY`) về kỹ thuật đọc được mọi bảng. Với cài đặt gia đình/phòng lab, người vận hành thường chính là phụ huynh hoặc nhóm phát triển. Vai trò `admin` (`parents.role`) chỉ có một API riêng: `GET /api/v1/admin/overview` (`routers/parent.py::admin_overview`, bảo vệ bởi `security/deps.py::require_admin`) trả về **số đếm** phụ huynh, hồ sơ trẻ, thiết bị đang hoạt động — **không** trả dữ liệu cá nhân hay sự kiện sử dụng của bất kỳ gia đình nào (`tests/integration/test_p5_and_hardening.py::test_admin_role_overview_without_personal_data`).

**Thời hạn "90 ngày"** = xóa bởi `server/app/jobs/retention.py::purge_expired` (tham số `retention_days`, mặc định 90, đổi được qua `OGK_RETENTION_DAYS`). **"Xóa toàn bộ"** = xóa bởi `server/app/services/wipe_service.py::wipe_child_data` (mục 8).

### 4.1. Bảng `parents` — tài khoản phụ huynh

| Trường | Lưu dạng | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| `id` | Rõ | Khóa chính, liên kết trẻ/thiết bị với đúng phụ huynh (chống IDOR — F5.6) | Đến khi tài khoản bị xóa (chưa có chức năng xóa tài khoản — xem ghi chú cuối mục 4) | Nội bộ |
| `email` | Rõ | Tên đăng nhập; duy nhất. Không dùng gửi thư (OGK không gửi email) | Như trên | PH |
| `display_name` | Rõ | Tên hiển thị ("Mẹ", "Bố") để trẻ biết **ai đặt luật** (NT4); được chép vào chính sách đã ký (`rule_owner`) | Như trên | PH, Trẻ, Agent |
| `password_hash` | **Argon2id** | Xác thực đăng nhập; xác thực lại trước thao tác nhạy cảm (ghép đôi, xóa dữ liệu, tạm nghỉ, tắt TOTP, gỡ cài đặt) | Như trên | Nội bộ |
| `role` | Rõ | Phân quyền `parent` / `admin` (F5.6) | Như trên | Nội bộ |
| `totp_secret` | **AES-GCM** | Bí mật xác thực hai yếu tố (F5.1). Chỉ hiện **một lần** cho phụ huynh lúc bật | Đến khi tắt TOTP (đặt về rỗng) | PH (một lần khi thiết lập) |
| `totp_enabled` | Rõ | Biết có cần hỏi mã 6 số khi đăng nhập | Như tài khoản | PH |
| `failed_logins` | Rõ | Đếm lần sai liên tiếp để khóa tạm sau 5 lần (F5.1) | Về 0 khi đăng nhập đúng hoặc khi bị khóa | Nội bộ |
| `locked_until` | Rõ | Thời điểm hết khóa tạm 15 phút | Xóa khi đăng nhập đúng | Nội bộ (thông báo giờ mở khóa) |
| `pause_until` | Rõ | "Tạm nghỉ của phụ huynh" tối đa 2 giờ (F4.6); hiện cho trẻ "Bố/mẹ đang tạm tắt kiểm soát đến HH:MM" | Ghi đè mỗi lần bật/tắt | PH, Trẻ, Agent |
| `created_at` | Rõ | Ngày tạo tài khoản (hỗ trợ, kiểm toán) | Như tài khoản | Nội bộ |

### 4.2. Bảng `sessions` — phiên đăng nhập phía máy chủ (F5.2)

| Trường | Lưu dạng | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| `id` | Rõ | Khóa chính | Đến khi phiên hết hạn rồi bị dọn | Nội bộ |
| `token_hash` | **SHA-256** | Tra phiên theo cookie `ogk_session`; cookie chỉ mang mã ngẫu nhiên, máy chủ chỉ giữ băm | Phiên phụ huynh 12 giờ, phiên của trẻ 2 giờ; `purge_expired` xóa dòng có `expires_at` đã qua | Nội bộ |
| `role` | Rõ | `parent` / `admin` / `child-view` | Như trên | Nội bộ |
| `parent_id` | Rõ | Phiên thuộc phụ huynh nào (lọc quyền sở hữu) | Như trên | Nội bộ |
| `child_id` | Rõ | Phiên `child-view` thuộc trẻ nào — trẻ chỉ đọc được dữ liệu của chính mình | Như trên | Nội bộ |
| `csrf_token` | Rõ | Mã CSRF đồng bộ, so khớp với header `X-CSRF-Token` cho mọi POST/PUT/PATCH/DELETE (`main.py::security_middleware`). Lưu rõ vì phải so sánh; vô dụng nếu không có cookie phiên | Như trên | Trình duyệt của chính người dùng |
| `created_at` | Rõ | Thời điểm tạo phiên | Như trên | Nội bộ |
| `expires_at` | Rõ | Hạn phiên | Như trên | Nội bộ |
| `revoked` | Rõ | Đăng xuất hủy phiên **phía máy chủ** (cookie bị lấy cắp cũng vô dụng) | Như trên | Nội bộ |

(Cột `reauth_at` trước đây không có mục đích đã bị **loại khỏi lược đồ** bằng migration `server/alembic/versions/0003_bo_cot_reauth_at.py`, đúng nguyên tắc F3.5.)

### 4.3. Bảng `children` — hồ sơ trẻ

| Trường | Lưu dạng | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| `id` | Rõ | Khóa chính, nối mọi dữ liệu của trẻ | Đến khi phụ huynh xóa hồ sơ (mục 8.2) | Nội bộ |
| `parent_id` | Rõ | Trẻ thuộc phụ huynh nào — mọi truy vấn lọc theo cột này (`deps.py::owned_child`) | Như trên | Nội bộ |
| `display_name` | **AES-GCM** | Tên gọi ở nhà để phụ huynh phân biệt các con; hiện trên trang của em. Khuyến nghị dùng biệt danh, không cần họ tên đầy đủ | Như trên. "Xóa toàn bộ dữ liệu" **giữ** hồ sơ để máy vẫn được bảo vệ | PH, Trẻ |
| `birth_year` | Rõ (không bắt buộc) | Gợi ý mức lọc theo độ tuổi; hiện "Sinh năm …" trên dashboard. Không lưu ngày/tháng sinh | Như trên | PH |
| `avatar` | Rõ | Hình đại diện chọn từ bộ có sẵn (không phải ảnh thật của trẻ) | Như trên | PH, Trẻ |
| `created_at` | Rõ | Ngày tạo hồ sơ | Như trên | Nội bộ |

### 4.4. Bảng `devices` — máy tính của trẻ đã ghép đôi

| Trường | Lưu dạng | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| `id` | Rõ (UUID ngẫu nhiên) | Định danh thiết bị; gắn token với đúng máy (F5.4) | Đến khi hồ sơ trẻ bị xóa (mục 8.2); thiết bị đã gỡ/bị thay thế vẫn giữ dòng (đánh dấu `revoked`) | Nội bộ, Agent |
| `child_id` | Rõ | Máy thuộc trẻ nào (mô hình 1 phụ huynh : n trẻ : m thiết bị — F4.1) | Như trên | Nội bộ |
| `parent_id` | Rõ | Lọc quyền sở hữu (`deps.py::owned_device`) | Như trên | Nội bộ |
| `name` | Rõ | Tên máy do agent gửi lúc ghép đôi (mặc định "Máy tính của con") để phụ huynh phân biệt nhiều máy | Như trên | PH |
| `fingerprint` | **AES-GCM** | Định danh phần cứng ở dạng **đã băm sẵn trên agent**: SHA-256 của `"ogk:" + MachineGuid` (`agent/ogk_agent/platform/base.py::machine_fingerprint`) — máy chủ không bao giờ nhận MachineGuid gốc. Mục đích: khi **cùng một máy** được ghép lại cho cùng trẻ (ví dụ cài lại agent), `device_service.enroll` so khớp fingerprint, **thu hồi** bản ghi thiết bị cũ (token cũ hết hiệu lực, dashboard không hiện thiết bị "ma") và ghi kiểm toán `device.replaced` (`tests/integration/test_privacy_hardening.py::test_repair_same_machine_revokes_old_device`) | Như trên | Nội bộ (không trả về qua API nào) |
| `refresh_token_hash` | **SHA-256** | Xác thực khi làm mới access token; xoay vòng mỗi lần làm mới | Đặt về rỗng khi thu hồi thiết bị | Nội bộ |
| `refresh_expires_at` | Rõ | Hạn của refresh token: **90 ngày** kể từ lần cấp gần nhất (`device_service.issue_tokens`); quá hạn thì `device_service.refresh` từ chối và phải ghép đôi lại (F5.4; migration `0002_han_refresh_token.py`; `tests/integration/test_p5_and_hardening.py::test_refresh_token_expires_after_90_days`) | Ghi đè mỗi lần làm mới; đặt về rỗng khi thu hồi | Nội bộ |
| `revoked` | Rõ | Danh sách thu hồi (gỡ thiết bị, gỡ cài đặt hợp pháp, máy được ghép lại, xóa hồ sơ trẻ) — F5.4 | Như dòng thiết bị | Nội bộ |
| `last_seen` | Rõ | Hiện "trực tuyến/ngoại tuyến" cho phụ huynh | Ghi đè mỗi heartbeat (60 giây) | PH |
| `policy_version_ack` | Rõ | Phiên bản chính sách máy đang áp → dashboard báo "đã áp dụng trên máy của con" (F4.2) | Ghi đè mỗi heartbeat | PH |
| `state` | Rõ | Trạng thái hiện tại: `active` / `grace` / `locked` / `paused` | Ghi đè mỗi heartbeat | PH |
| `used_today_sec` | Rõ | Số giây đã dùng **hôm nay** (hiển thị nhanh trên tổng quan) | Ghi đè mỗi heartbeat; về 0 khi "xóa toàn bộ" | PH |
| `remaining_sec` | Rõ | Số giây còn lại hôm nay | Ghi đè mỗi heartbeat | PH |
| `agent_version` | Rõ | Phiên bản agent (hỗ trợ kỹ thuật, tương thích giao thức). Hiện chỉ lưu, chưa hiển thị | Ghi đè mỗi heartbeat | Nội bộ |
| `pending_wipe` | Rõ | Cờ "đang chờ thiết bị xác nhận đã xóa cache" (F3.4) | Về `False` khi agent xác nhận lệnh `wipe` | PH |
| `created_at` | Rõ | Ngày ghép đôi | Như dòng thiết bị | PH |

### 4.5. Bảng `access_tokens` — token ngắn hạn của thiết bị (F5.4)

| Trường | Lưu dạng | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| `token_hash` | **SHA-256** (khóa chính) | Xác thực mọi request của agent (`Authorization: Bearer`) | 15 phút; xóa khi hết hạn (`purge_expired`, `issue_tokens`) hoặc khi thu hồi thiết bị | Nội bộ |
| `device_id` | Rõ | Token thuộc thiết bị nào | Như trên | Nội bộ |
| `expires_at` | Rõ | Hạn 15 phút | Như trên | Nội bộ |

### 4.6. Bảng `consents` — bản ghi sự đồng ý của cha mẹ (P1, Luật `91/2025/QH15` Điều 24; trước đây là NĐ `13/2023/NĐ-CP`)

| Trường | Lưu dạng | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| `id` | Rõ | Khóa chính; mã ghép đôi trỏ tới bản ghi này (không có đồng ý thì không có mã) | Giữ làm **bằng chứng đồng ý** cho đến khi phụ huynh **xóa hồ sơ trẻ** (mục 8.2) (không thuộc tác vụ 90 ngày, không bị "xóa toàn bộ dữ liệu" xóa) | Nội bộ |
| `parent_id` | Rõ | **Ai** đồng ý | Như trên | Nội bộ |
| `child_id` | Rõ | Đồng ý cho **trẻ nào** | Như trên | Nội bộ |
| `consent_version` | Rõ | **Phiên bản văn bản** đồng ý (hiện `2026.1`); văn bản đổi thì phải đồng ý lại | Như trên | Nội bộ |
| `text_sha256` | **SHA-256** của văn bản | Chứng minh **đúng nội dung** đã hiện cho phụ huynh (`device_service.CONSENT_TEXT`) | Như trên | Nội bộ |
| `ip` | Rõ | Đồng ý **từ IP nào** (yêu cầu P1) | Như trên | Nội bộ |
| `created_at` | Rõ | Đồng ý **lúc nào** | Như trên | Nội bộ |

Phụ huynh thấy việc đồng ý của mình qua dòng `consent.given` trong Nhật ký kiểm toán (bảng `audit_log`, lưu 90 ngày).

### 4.7. Bảng `pairing_codes` — mã ghép đôi (P1)

| Trường | Lưu dạng | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| `id` | Rõ | Khóa chính | Mã hết hạn sau 10 phút; dòng bị xóa 1 ngày sau khi hết hạn (`purge_expired`) | Nội bộ |
| `code_hash` | **SHA-256** | Đổi mã 8 ký tự lấy thiết bị; mã rõ chỉ hiện **một lần** cho phụ huynh | Như trên | PH (mã rõ, một lần) |
| `parent_id` | Rõ | Thiết bị mới thuộc phụ huynh nào | Như trên | Nội bộ |
| `child_id` | Rõ | Thiết bị mới thuộc trẻ nào | Như trên | Nội bộ |
| `consent_id` | Rõ | Liên kết bắt buộc với bản ghi đồng ý | Như trên | Nội bộ |
| `uninstall_verifier` | **Argon2id** của mật khẩu phụ huynh | Gửi xuống agent để xác minh mật khẩu gỡ cài đặt **khi ngoại tuyến** (F4.5) | Như trên (bản sao trên agent: xem mục 6) | Nội bộ, Agent |
| `expires_at` | Rõ | Hạn 10 phút | Như trên | Nội bộ |
| `used_at` | Rõ | Dùng một lần: đã dùng thì từ chối | Như trên | Nội bộ |

### 4.8. Bảng `policies` — các phiên bản chính sách đã ký (F4.3)

| Trường | Lưu dạng | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| `id` | Rõ | Khóa chính; cũng là `policy_id` trong sự kiện (giải thích "luật nào đã chặn") | Mọi phiên bản được giữ đến khi phụ huynh xóa hồ sơ trẻ (mục 8.2) (không thuộc tác vụ 90 ngày; "xóa toàn bộ" **giữ** chính sách để máy vẫn được bảo vệ) | Nội bộ |
| `child_id` | Rõ | Chính sách của trẻ nào | Như trên | Nội bộ |
| `version` | Rõ | Số phiên bản tăng dần; agent từ chối phiên bản cũ hơn (chống phát lại) | Như trên | PH, Agent |
| `body_json` | Rõ | Nội dung luật: quota, lịch, nhóm ứng dụng, danh sách cho phép/chặn, luật chặn theo đường dẫn do phụ huynh đặt (`web.path_block`, F2.8 — không phải lịch sử truy cập), `rule_owner` (tên hiển thị phụ huynh), danh sách NT6, bảng phân loại. Là **luật**, không phải dữ liệu sử dụng của trẻ; phải rõ để agent kiểm chữ ký | Như trên | PH, Trẻ (bản tóm tắt "Luật của em"), Agent |
| `signature` | Rõ (chữ ký Ed25519) | Agent kiểm toàn vẹn; sai chữ ký thì từ chối | Như trên | Agent |
| `created_at` | Rõ | Thời điểm phát hành | Như trên | Nội bộ |
| `created_by` | Rõ | Phụ huynh đã phát hành phiên bản này. Hiện chỉ lưu; người thay đổi được hiển thị qua `audit_log` | Như trên | Nội bộ |

### 4.9. Bảng `events` — sự kiện sử dụng (F3.1, NT2) — **đúng 7 cột dữ liệu + 2 cột kỹ thuật**

| Trường | Lưu dạng | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| `id` | Rõ | **Cột kỹ thuật** — khóa chính (xem 5.1) | 90 ngày; "xóa toàn bộ" | Nội bộ |
| `idem_key` | Rõ (UUID ngẫu nhiên do agent sinh) | **Cột kỹ thuật** — khóa chống trùng khi gửi lại (xem 5.1) | 90 ngày; "xóa toàn bộ" | Nội bộ |
| `ts` | Rõ | Dấu thời gian (giờ tin cậy của agent, chống chỉnh đồng hồ) — vẽ biểu đồ theo ngày/tuần | 90 ngày; "xóa toàn bộ" | PH, Trẻ (dạng tổng hợp) |
| `device_id` | Rõ | Sự kiện từ máy nào (khi trẻ có nhiều máy). Máy chủ lấy từ token, agent không tự khai | 90 ngày; "xóa toàn bộ" | Nội bộ |
| `child_id` | Rõ | Sự kiện của trẻ nào. Máy chủ lấy từ thiết bị, không tin agent | 90 ngày; "xóa toàn bộ" | Nội bộ |
| `type` | Rõ | Một trong 9 loại: `app_start`, `app_stop`, `domain_query`, `blocked_app`, `blocked_domain`, `quota_warning`, `locked`, `unlock_request`, `override_granted`. Loại khác bị từ chối | 90 ngày; "xóa toàn bộ" | PH, Trẻ (dạng tổng hợp) |
| `subject` | Rõ | **Tên ứng dụng** hoặc **tên miền cấp hai** — không bao giờ là URL (từ chối `/ \ ? :// # @`). `domain_query` gộp tối đa 1 sự kiện / miền / 5 phút | 90 ngày; "xóa toàn bộ" | PH, Trẻ (top 10, số lần bị chặn) |
| `duration_sec` | Rõ | Thời lượng (giây): thời gian chạy ứng dụng (`app_stop`), 300 giây cho mỗi khoảng `domain_query` | 90 ngày; "xóa toàn bộ" | PH, Trẻ (dạng tổng hợp) |
| `policy_id` | Rõ | Phiên bản luật đang áp lúc xảy ra sự kiện — giải thích được vì sao bị chặn (NT4) | 90 ngày; "xóa toàn bộ" | Nội bộ |

Dashboard và trang của em chỉ hiện **số liệu tổng hợp** từ bảng này (top 10 ứng dụng, top 10 tên miền, số lần bị chặn — `report_service.py::build_report`), không hiện danh sách từng sự kiện.

### 4.10. Bảng `daily_usage` — tổng thời gian dùng máy theo ngày (F3.2)

| Trường | Lưu dạng | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| `id` | Rõ | Khóa chính | 90 ngày (theo `day`); "xóa toàn bộ" | Nội bộ |
| `child_id` | Rõ | Của trẻ nào | Như trên | Nội bộ |
| `device_id` | Rõ | Từ máy nào (mỗi máy một dòng/ngày) | Như trên | Nội bộ |
| `day` | Rõ (`YYYY-MM-DD`) | Ngày theo giờ tin cậy của agent | Như trên | PH, Trẻ |
| `used_sec` | Rõ | Tổng số giây dùng máy trong ngày (lấy giá trị lớn nhất từ heartbeat) | Như trên | PH, Trẻ (biểu đồ ngày/tuần) |
| `updated_at` | Rõ | Lần cập nhật cuối | Như trên | Nội bộ |

### 4.11. Bảng `commands` — lệnh gửi xuống thiết bị (P3)

| Trường | Lưu dạng | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| `id` | Rõ | Khóa chính; agent bỏ qua lệnh trùng `id` (đến qua cả WebSocket và heartbeat) | 90 ngày; "xóa toàn bộ" xóa lệnh cũ của các máy của trẻ | Nội bộ, Agent |
| `device_id` | Rõ | Gửi cho máy nào | Như trên | Nội bộ |
| `type` | Rõ | `lock`, `unlock`, `add_time`, `wipe`, `request_update`, `policy_update` | Như trên | Agent |
| `payload_json` | Rõ | Tham số: số phút, tên người ra lệnh (`by`), phản hồi yêu cầu (có lời nhắn của phụ huynh) | Như trên | Agent → Trẻ (thông báo trên Tray) |
| `status` | Rõ | `pending` / `acked` — biết lệnh đã tới máy chưa | Như trên | PH |
| `created_at` | Rõ | Thời điểm ra lệnh | Như trên | Nội bộ |
| `acked_at` | Rõ | Thời điểm máy xác nhận | Như trên | PH |

### 4.12. Bảng `child_requests` — tiếng nói của trẻ (NT3)

| Trường | Lưu dạng | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| `id` | Rõ | Khóa chính | 90 ngày; "xóa toàn bộ" | Nội bộ |
| `child_id` | Rõ | Yêu cầu của trẻ nào | Như trên | Nội bộ |
| `device_id` | Rõ | Gửi từ máy nào (để cộng giờ đúng máy) | Như trên; về rỗng nếu thiết bị bị xóa | Nội bộ |
| `kind` | Rõ | `more_time` (xin thêm giờ) / `wrong_block` (báo chặn nhầm) | Như trên | PH, Trẻ |
| `minutes` | Rõ | Số phút xin (15 hoặc 30) | Như trên | PH, Trẻ |
| `subject` | Rõ | Tên miền cấp hai / tên ứng dụng bị báo chặn nhầm (từ chối URL) | Như trên | PH, Trẻ |
| `reason` | Rõ | Lý do trẻ chọn hoặc tự viết (≤ 200 ký tự). **Trẻ chủ động gửi** cho bố mẹ | Như trên | PH, Trẻ |
| `status` | Rõ | `pending` / `approved` / `rejected` | Như trên | PH, Trẻ |
| `response_message` | Rõ | Lời nhắn **bắt buộc** của phụ huynh khi trả lời (NT3 — không im lặng) | Như trên | PH, Trẻ |
| `created_at` | Rõ | Lúc gửi | Như trên | PH, Trẻ |
| `responded_at` | Rõ | Lúc được trả lời | Như trên | PH, Trẻ |

### 4.13. Bảng `tasks` — nhiệm vụ thưởng giờ (F1.7)

| Trường | Lưu dạng | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| `id` | Rõ | Khóa chính | 90 ngày (theo `created_at`); "xóa toàn bộ" | Nội bộ |
| `child_id` | Rõ | Nhiệm vụ của trẻ nào | Như trên | Nội bộ |
| `title` | Rõ | Tên nhiệm vụ do phụ huynh đặt ("Đọc sách 20 phút") | Như trên | PH, Trẻ |
| `reward_minutes` | Rõ | Số phút thưởng | Như trên | PH, Trẻ |
| `status` | Rõ | `assigned` / `reported` / `approved` / `rejected` | Như trên | PH, Trẻ |
| `created_at` | Rõ | Lúc giao | Như trên | PH |
| `reported_at` | Rõ | Lúc trẻ báo đã làm xong | Như trên | PH |
| `decided_at` | Rõ | Lúc phụ huynh duyệt | Như trên | PH |

### 4.14. Bảng `child_login_codes` — mã mở trang của em không cần mật khẩu (mục 8.3)

| Trường | Lưu dạng | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| `id` | Rõ | Khóa chính | Mã hạn 2 phút; dòng bị xóa khi hết hạn (`purge_expired`) | Nội bộ |
| `code_hash` | **SHA-256** | Đổi mã lấy phiên `child-view` 2 giờ. Mã rõ đặt sau dấu `#` trong URL nên không vào log máy chủ | Như trên | Agent (mã rõ, một lần) |
| `child_id` | Rõ | Phiên mở ra thuộc trẻ nào | Như trên | Nội bộ |
| `expires_at` | Rõ | Hạn 2 phút | Như trên | Nội bộ |
| `used` | Rõ | Dùng một lần | Như trên | Nội bộ |

### 4.15. Bảng `audit_log` — nhật ký kiểm toán chỉ-thêm (F4.4, NT5)

| Trường | Lưu dạng | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| `id` | Rõ | Khóa chính, thứ tự ghi | 90 ngày (tác vụ lưu trữ). "Xóa toàn bộ dữ liệu" **không** xóa nhật ký; "xóa hồ sơ trẻ" xóa các dòng gắn với trẻ đó (khóa ngoại `CASCADE`) | Nội bộ |
| `ts` | Rõ | **Lúc nào** | Như trên | PH, Trẻ |
| `parent_id` | Rõ | Thuộc tài khoản phụ huynh nào (lọc quyền xem) | Như trên | Nội bộ |
| `child_id` | Rõ | Liên quan tới trẻ nào (để trẻ xem nhật ký thay đổi luật của mình) | Như trên | Nội bộ |
| `actor_type` | Rõ | **Ai** làm: `parent` / `device` / `system` / `child` | Như trên | PH, Trẻ (diễn đạt lại: "Mẹ", "Máy tính của em", "OGK") |
| `actor_id` | Rõ | Mã tác nhân (id phụ huynh / id thiết bị / `auth`) | Như trên | PH |
| `ip` | Rõ | **Từ IP nào** (F4.4) | Như trên | PH (trẻ **không** thấy IP) |
| `action` | Rõ | Làm gì: `policy.quota`, `command.lock`, `consent.given`, `login.failed`, `incident.clock_tamper`, `incident.agent_self_stop`, `incident.policy_expired`, `device.replaced`, `data.wipe`, `child.deleted`… | Như trên | PH, Trẻ (trừ `login.*`) |
| `target` | Rõ | Đối tượng (`child:3`, `device:…`, `policy:quota`) | Như trên | PH |
| `old_value` | Rõ | Giá trị **cũ** (ví dụ quota cũ) | Như trên | PH, Trẻ (diễn đạt lại) |
| `new_value` | Rõ | Giá trị **mới**; với sự cố của agent là chi tiết ngắn (≤ 500 ký tự, chỉ kiểu số/chuỗi) | Như trên | PH, Trẻ (diễn đạt lại) |

Nhật ký không có API sửa/xóa (`tests/unit/test_retention_audit.py::test_audit_has_no_update_or_delete_api`). Nút "Xóa toàn bộ dữ liệu của con tôi" **giữ nguyên** nhật ký (F4.4 chỉ-thêm; nhật ký ghi hành động của phụ huynh, không chứa dữ liệu sử dụng của trẻ) và thêm dòng `data.wipe` gắn với trẻ để trẻ cũng thấy (`tests/integration/test_privacy_hardening.py::test_wipe_keeps_audit_and_clears_unsent_child_text`). Chỉ hai đường làm mất dòng nhật ký: tác vụ lưu trữ 90 ngày, và **xóa hẳn hồ sơ trẻ** (cascade theo `child_id`; còn lại một dòng `child.deleted` ở mức phụ huynh, không có tên trẻ).

**Ghi chú về thời hạn "đến khi hồ sơ/tài khoản bị xóa":** phụ huynh **xóa được hồ sơ trẻ** (mục 8.2): `children`, `devices`, `consents`, `policies` và mọi dữ liệu gắn với trẻ bị xóa theo khóa ngoại `ondelete="CASCADE"` (SQLite bật `PRAGMA foreign_keys=ON` trong `server/app/db.py`). **Chưa có** chức năng xóa tài khoản phụ huynh: bảng `parents` (và các dòng nhật ký ở mức phụ huynh như `login.*`, `child.deleted` trong 90 ngày) được giữ cho đến khi người vận hành xóa thủ công — khoảng trống ghi ở mục 13.

## 5. Giải trình các cột kỹ thuật và bảng bổ sung

### 5.1. `events.id` và `events.idem_key`

F3.1 quy định sự kiện **chỉ gồm 7 trường dữ liệu**: `ts, device_id, child_id, type, subject, duration_sec, policy_id`. Bảng `events` có thêm đúng hai cột, **không mang thông tin nào về trẻ**:

| Cột | Vì sao cần | Vì sao không làm lộ thêm gì |
|---|---|---|
| `id` | Khóa chính số nguyên tự tăng — SQLAlchemy/SQLite cần khóa chính để quản lý dòng và để xóa theo lô (tác vụ 90 ngày, "xóa toàn bộ") hiệu quả | Chỉ là số thứ tự trong CSDL |
| `idem_key` | **Idempotency key** (P4): agent sinh UUID ngẫu nhiên cho mỗi sự kiện **trước khi** lưu vào hàng đợi ngoại tuyến. Khi mạng chập chờn, agent có thể gửi lại cùng một lô; máy chủ thấy `idem_key` đã có thì bỏ qua (`event_service.ingest_events`) → **không đếm trùng** thời gian của trẻ. Cột có ràng buộc `unique` | UUID ngẫu nhiên (`uuid.uuid4()` trong `agent/ogk_agent/core/events.py`), không suy ra được thời điểm, máy hay nội dung |

Kiểm chứng: `tests/unit/test_server_security.py::test_event_schema_has_exactly_seven_data_columns` khẳng định `{các cột} − {"id", "idem_key"}` **đúng bằng** 7 trường của F3.1 và tập `type` đúng 9 loại; `test_event_ingest_idempotent_and_rejects_urls` khẳng định gửi lại không tạo bản ghi trùng và `subject` dạng URL bị từ chối.

### 5.2. Bảng bổ sung `daily_usage`

**Vì sao cần:** biểu đồ "thời lượng dùng máy theo ngày và theo tuần" (F3.2) cần **tổng thời gian dùng máy thật** — thời gian trẻ có thao tác, không tính lúc máy khóa phiên hoặc nhàn rỗi quá 5 phút (F1.3). Con số này **không suy ra đúng** từ bảng `events`: nhiều ứng dụng chạy chồng lên nhau (`app_stop` cộng lại sẽ vượt thời gian thật), ứng dụng chạy nền vẫn tính giờ, còn thời gian nhàn rỗi thì không có sự kiện nào. Agent vốn đã đếm con số chính xác này để áp quota, nên gửi kèm heartbeat là đúng nhất.

**Vì sao không vi phạm tối thiểu dữ liệu:** mỗi dòng chỉ gồm *trẻ nào – máy nào – ngày nào – bao nhiêu giây*. **Không** có tên ứng dụng, tên miền hay giờ cụ thể trong ngày — tức là **ít** thông tin hơn bảng `events`. Cùng thời hạn 90 ngày và cùng bị "xóa toàn bộ" xóa. Quyết định được ghi ở `docs/QUYET_DINH_THIET_KE.md` QĐ9.

## 6. Dữ liệu lưu trên máy tính của trẻ (OGK-Agent)

Thư mục dữ liệu: chế độ service `C:\ProgramData\OGK` — ACL chỉ SYSTEM và Administrators đọc/ghi, tài khoản Users (kể cả tài khoản của trẻ) **không có quyền gì**; riêng thư mục con `C:\ProgramData\OGK\ipc` (chỉ chứa `tray_token`) cho Users **chỉ đọc** để Tray gọi được API cục bộ (`install_agent_service.bat` bước 2 — thực tế trên máy ảo: **Cần kiểm chứng (Admin)**, `docs/CHUA_KIEM_CHUNG.md` 1.6–1.8). Chế độ dev `.\.devdata` (không có ACL). Toàn bộ thư mục bị xóa khi gỡ cài đặt hợp pháp (`uninstall_agent.bat` bước 6).

### 6.1. CSDL cục bộ `agent.db` (SQLite — `agent/ogk_agent/storage/local_db.py`)

| Bảng / khóa | Nội dung | Mục đích | Thời hạn lưu |
|---|---|---|---|
| Bảng `event_queue` (`idem_key`, `payload`, `created`) | Sự kiện theo đúng lược đồ 7 trường (+ `idem_key`) chờ gửi; `payload` **không** chứa `device_id`/`child_id` (máy chủ lấy từ token) | Hàng đợi ngoại tuyến (P4): ghi đĩa trước để không mất khi mất mạng/tắt máy | Xóa ngay khi máy chủ xác nhận (`accepted`/`duplicate`/`rejected`); xóa khi "xóa toàn bộ" |
| Bảng `usage` (`day`, `used_sec`, `groups`, `bonus_sec`) | Số giây đã dùng mỗi ngày, số giây theo nhóm ứng dụng (ví dụ trò chơi), số phút thưởng | Đếm quota và ngân sách nhóm cả khi ngoại tuyến (F1.1, F1.6); không mất khi khởi động lại | Tối đa **14 ngày** (`save_usage` tự xóa cũ hơn); xóa khi "xóa toàn bộ" |
| Bảng `kv`, khóa `device_id`, `child_id` | Định danh thiết bị và trẻ | Gắn sự kiện/chính sách với đúng trẻ; từ chối chính sách của trẻ khác | Đến khi gỡ cài đặt |
| `kv.policy_envelope` | Chính sách đã ký gần nhất (body + chữ ký) | Áp luật khi ngoại tuyến (P4, P5); kiểm lại chữ ký mỗi lần khởi động. Sai chữ ký (tệp bị sửa/hỏng) → dùng chính sách dự phòng thận trọng `core/policy.py::fallback_paired_policy()` (90/150 phút, chặn mạng xã hội và nhóm không phù hợp, NT6 luôn mở), ghi sự cố `policy_rejected`, tải lại chính sách thật ở lần đồng bộ kế tiếp | Ghi đè mỗi phiên bản mới; đến khi gỡ cài đặt |
| `kv.policy_pubkey` | Khóa **công khai** Ed25519 của máy chủ | Kiểm chữ ký chính sách (F4.3). Không phải bí mật | Đến khi gỡ cài đặt |
| `kv.uninstall_verifier` | Bản băm **Argon2id** của mật khẩu phụ huynh lúc ghép đôi | Xác minh gỡ cài đặt khi ngoại tuyến (F4.5) | Đến khi gỡ cài đặt |
| `kv.last_sync_ts` | Thời điểm đồng bộ thành công gần nhất | Tính số ngày ngoại tuyến cho "chính sách hết hạn" (P5, mặc định 7 ngày); hết hạn thì ghi sự cố `policy_expired` một lần và báo cho trẻ (`runtime.py::_check_expiry`) | Ghi đè |
| `kv.last_trusted_ts` | Mốc giờ tin cậy gần nhất | Chống chỉnh lùi đồng hồ qua lần khởi động lại (F1.5, `core/clock_guard.py`) | Ghi đè mỗi 10 giây |
| `kv.pending_incidents` | Sự cố chờ báo (tối đa 50): `clock_tamper`, `policy_rejected`, `policy_expired`, `tray_missing`, `agent_self_stop`, `admin_user_warning`, `uninstall` | Báo phụ huynh qua nhật ký kiểm toán | Xóa khi đã gửi kèm heartbeat |
| `kv.pending_requests` | Yêu cầu của trẻ chưa gửi được (tối đa 20; loại, số phút, tên miền, lý do) | Không mất yêu cầu khi ngoại tuyến (NT3) | Xóa khi gửi thành công; xóa khi "xóa toàn bộ" |
| `kv.requests_cache` | 20 yêu cầu gần nhất và phản hồi của bố mẹ | Tray hiện trạng thái/phản hồi khi ngoại tuyến | Ghi đè; xóa khi "xóa toàn bộ" |
| `kv.processed_cmds` | 300 mã lệnh gần nhất đã thực hiện | Không thực hiện một lệnh hai lần | Ghi đè (giữ 300 mục) |
| `kv.enforcer` | `manual_lock`, `override_until` | Giữ trạng thái "phụ huynh khóa ngay"/"mở đến hết hôm nay" qua khởi động lại | Ghi đè |
| `kv.uninstalled` | Cờ đã gỡ | Đánh dấu trong lúc chạy script gỡ | Thư mục bị xóa ngay sau đó |

### 6.2. Các tệp khác trong thư mục dữ liệu

| Tệp | Nội dung | Bảo vệ | Thời hạn |
|---|---|---|---|
| `token.bin` | `device_id`, `child_id`, access token, refresh token, hạn access token | Mã hóa **DPAPI** (`agent/ogk_agent/storage/secrets.py`; chế độ service dùng phạm vi máy `CRYPTPROTECT_LOCAL_MACHINE`). Không có pywin32 thì từ chối lưu chứ không lưu bản rõ | Đến khi gỡ cài đặt (`ApiClient.forget_tokens`) |
| `ipc/tray_token` | Cổng + token ngẫu nhiên của API cục bộ agent ↔ Tray | Nằm riêng trong thư mục con `ipc` (Users chỉ đọc); sinh mới **mỗi lần agent khởi động** (`ipc/local_api.py::LocalApiServer`); API chỉ nghe `127.0.0.1` và chỉ có thao tác ở mức quyền của trẻ (`tests/integration/test_privacy_hardening.py::test_tray_token_in_separate_ipc_folder`) | Ghi đè mỗi lần khởi động |
| `agent_config.json` | Địa chỉ máy chủ, pin SHA-256 chứng chỉ máy chủ, cổng DNS, DNS thượng nguồn, ngưỡng thời gian (`agent/ogk_agent/config.py`) | Không chứa bí mật, không chứa dữ liệu của trẻ | Đến khi gỡ cài đặt |
| `agent.log` (+ `agent.log.1`…`.3`) | Nhật ký vận hành (khởi động, lỗi mạng, áp chính sách, cảnh báo). Có thể chứa **tên ứng dụng** khi không kết thúc được tiến trình; không chứa URL, nội dung hay phím gõ | ACL thư mục | Xoay vòng `RotatingFileHandler` 1 MB × 3 bản (`agent/ogk_agent/__main__.py`, `service.py`) — tối đa khoảng 4 MB; **không** theo hạn 90 ngày và không bị "xóa toàn bộ" xóa; xóa khi gỡ cài đặt (mục 13) |
| `agent.pid`, `tray.pid` | Số tiến trình (chỉ chế độ dev, cho `stop_demo.bat`) | — | Ghi đè |

**Chỉ trong RAM (không ghi đĩa):** bộ đệm DNS (`dns/proxy.py::DnsCache`), bộ đệm SHA-256 theo đường dẫn tệp (`apps/hashing.py`), danh sách 50 thông báo gần nhất cho Tray (bị xóa khi "xóa toàn bộ"), bộ gộp `domain_query` theo khoảng 5 phút.

## 7. Thời hạn lưu và tác vụ tự xóa

- **90 ngày** cho mọi dữ liệu sử dụng: `events` (theo `ts`), `daily_usage` (theo `day`), `child_requests`, `tasks` (theo `created_at`), `commands` (theo `created_at`), `audit_log` (theo `ts`).
- Dọn bí mật hết hạn trong cùng lượt: `sessions`, `access_tokens`, `child_login_codes` (khi hết hạn), `pairing_codes` (1 ngày sau khi hết hạn).
- Tác vụ: `server/app/jobs/retention.py::purge_expired` — chạy **một lần khi máy chủ khởi động** và **mỗi 6 giờ** (`retention_loop`, đăng ký trong `server/app/main.py::lifespan`). Lỗi trong tác vụ được ghi log, không làm sập máy chủ.
- Trên máy của trẻ: `usage` tối đa 14 ngày; `event_queue` chỉ giữ đến khi gửi được.
- Kiểm chứng: `tests/unit/test_retention_audit.py::test_retention_purges_older_than_90_days`.

## 8. Xóa dữ liệu (F3.4)

### 8.1. Luồng "Xóa toàn bộ dữ liệu của con tôi"

1. Dashboard → Cài đặt → thẻ xóa dữ liệu (`dashboard/src/pages/Settings.tsx::WipeCard`): phụ huynh gõ cụm xác nhận `XOA DU LIEU` **và nhập lại mật khẩu** (`POST /api/v1/children/{id}/wipe`, `routers/parent.py::wipe`). Sai cụm → 400, sai mật khẩu → 403. Chỉ phụ huynh sở hữu trẻ mới gọi được (người khác nhận 404).
2. Máy chủ xóa: `events`, `daily_usage`, `child_requests`, `tasks`, các `commands` cũ của mọi máy của trẻ; đặt `devices.used_today_sec = 0` (`services/wipe_service.py::wipe_child_data`). **Nhật ký kiểm toán được giữ nguyên** (F4.4 chỉ-thêm; nhật ký ghi hành động của phụ huynh, không chứa dữ liệu sử dụng, tự hết hạn sau 90 ngày).
3. Ghi một dòng kiểm toán `data.wipe` **gắn với trẻ** (để trẻ thấy "… xóa toàn bộ dữ liệu của em" trong trang "Luật của em" — NT5), chỉ chứa **số dòng đã xóa** theo bảng.
4. Đặt cờ `pending_wipe` và gửi lệnh `wipe` tới mọi máy của trẻ (WebSocket; dự phòng qua heartbeat).
5. Agent xóa `event_queue`, `usage`, `kv.requests_cache`, `kv.pending_requests` (lý do trẻ viết nhưng chưa gửi được) (`storage/local_db.py::wipe_child_data`) và danh sách thông báo trong RAM (`runtime.py::handle_command`), báo cho trẻ "Bố mẹ đã xóa toàn bộ dữ liệu sử dụng của em", rồi xác nhận → cờ `pending_wipe` về `False`.
6. Nếu máy của trẻ đang tắt, dashboard hiện **"đang chờ thiết bị xác nhận"** (`GET /children/{id}/wipe-status`) cho đến khi máy bật lại.
7. **Được giữ lại có chủ đích:** hồ sơ trẻ, thiết bị, chính sách và bản ghi đồng ý — để máy vẫn được bảo vệ sau khi xóa lịch sử (QĐ9).

Kiểm chứng: `tests/integration/test_06_wipe_reports.py::test_6_wipe_server_and_agent` (máy tắt → chờ xác nhận → bật lại → cache bị xóa → xác nhận; thiết bị vẫn còn); `tests/integration/test_privacy_hardening.py::test_wipe_keeps_audit_and_clears_unsent_child_text` (nhật ký giữ nguyên, yêu cầu chưa gửi bị xóa).

### 8.2. Xóa hẳn hồ sơ trẻ

1. `POST /api/v1/children/{id}/delete` (`routers/parent.py::delete_child`): phụ huynh phải **gõ đúng tên hồ sơ** và **nhập lại mật khẩu** (sai tên → 400, sai mật khẩu → 403; người không sở hữu → 404).
2. Với mỗi máy của trẻ: gửi lệnh xóa cache qua WebSocket (nếu máy đang kết nối) rồi **thu hồi** thiết bị (token hết hiệu lực).
3. Xóa hồ sơ trẻ; khóa ngoại `ON DELETE CASCADE` xóa theo mọi dữ liệu gắn với trẻ: `devices`, `events`, `daily_usage`, `commands`, `child_requests`, `tasks`, `policies`, `consents`, `pairing_codes`, `child_login_codes`, phiên `child-view`, các dòng `audit_log` của trẻ.
4. Chỉ còn một dòng kiểm toán `child.deleted` ở mức phụ huynh (`target = child:<id>`, **không có tên trẻ**), tự hết hạn sau 90 ngày.

Kiểm chứng: `tests/integration/test_privacy_hardening.py::test_delete_child_profile_requires_name_and_password`. Giới hạn: lệnh xóa cache chỉ đến được máy **đang kết nối**; máy đang tắt sẽ bị thu hồi token nhưng cache cục bộ còn đến khi gỡ cài đặt (`uninstall_agent.bat` xóa toàn bộ thư mục dữ liệu).

## 9. Ghi nhận sự đồng ý khi ghép đôi (Pháp luật bảo vệ dữ liệu cá nhân)

Trẻ em là đối tượng được bảo vệ đặc biệt khi xử lý dữ liệu cá nhân. Hiện tại khung pháp lý Việt Nam đã chuyển tiếp như sau (đã kiểm chứng ngày 19/12/2026):

- **Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15** (thông qua ngày 26/06/2025, có hiệu lực từ **01/01/2026**) và **Nghị định số 356/2025/NĐ-CP** (ban hành ngày 31/12/2025) quy định chi tiết thi hành, **thay thế hoàn toàn Nghị định 13/2023/NĐ-CP** từ ngày 01/01/2026. Tại Luật 91/2025/QH15, **Điều 24** quy định về bảo vệ dữ liệu cá nhân của trẻ em (người đại diện theo pháp luật thay mặt thực hiện quyền; trường hợp công bố, tiết lộ thông tin đời sống riêng tư, bí mật cá nhân của trẻ từ đủ **07 tuổi trở lên** phải có sự đồng ý của **cả trẻ em và người đại diện theo pháp luật**; phải ngừng xử lý khi rút lại sự đồng ý hoặc theo yêu cầu cơ quan có thẩm quyền).
- **Nghị định 13/2023/NĐ-CP** (bối cảnh thiết kế ban đầu của đề tài, **đã hết hiệu lực từ 01/01/2026**): **Điều 11** (sự đồng ý tự nguyện, rõ ràng; biết rõ loại dữ liệu, mục đích, bên xử lý, quyền/nghĩa vụ; im lặng không là đồng ý) và **Điều 20** (xử lý dữ liệu cá nhân của trẻ em vì lợi ích tốt nhất của trẻ, xác minh tuổi, đồng ý kép với trẻ từ đủ 7 tuổi, ngừng xử lý/xóa khi rút lại đồng ý).

> **Lưu ý:** Một số tài liệu/chú thích thiết kế ban đầu còn nhắc bối cảnh "Nghị định 13/2023"; khi trình bày báo cáo/vấn đáp, nhóm nêu rõ khung pháp lý hiện hành là **Luật `91/2025/QH15` (Điều 24)** và **Nghị định `356/2025/NĐ-CP`** (có hiệu lực từ 01/01/2026).

Gắn với quyết định thiết kế trong mã:

| Yêu cầu pháp lý | Hiện thực trong OGK |
|---|---|
| Đồng ý phải rõ ràng, tự nguyện, có thể chứng minh | Dashboard hiện **toàn văn** nội dung đồng ý (`GET /api/v1/meta` → `consent_text`) **trước** khi tạo mã; phụ huynh phải tick đồng ý (`consent_accepted`) và nhập lại mật khẩu (`routers/parent.py::create_pairing`). Không tick → 400 (`test_pairing_requires_consent`) |
| Lưu bằng chứng: ai, lúc nào, từ đâu, nội dung nào | Bảng `consents`: `parent_id`, `created_at`, `ip`, `consent_version`, `text_sha256` (mục 4.6) + dòng kiểm toán `consent.given` |
| Đồng ý gắn với mục đích cụ thể | Văn bản nêu rõ mục đích (quản lý thời gian, lọc nội dung) và danh sách dữ liệu thu/không thu (`device_service.CONSENT_TEXT`) |
| Văn bản thay đổi thì phải đồng ý lại | Máy chủ từ chối nếu `consent_version` gửi lên khác phiên bản hiện hành ("Nội dung đồng ý đã thay đổi, vui lòng tải lại trang") |
| Không có đồng ý thì không xử lý | Không có bản ghi `consents` thì không có mã ghép đôi (`pairing_codes.consent_id` bắt buộc) → agent không ghép được → không thu gì |
| Quyền rút lại / xóa dữ liệu | Gỡ thiết bị (`DELETE /devices/{id}`), gỡ cài đặt hợp pháp, nút "Xóa toàn bộ dữ liệu" (mục 8.1), xóa hẳn hồ sơ trẻ kèm bản ghi đồng ý (mục 8.2) |
| Ý kiến của trẻ (với trẻ từ đủ 7 tuổi theo Điều 24 Luật `91/2025/QH15`) | Văn bản đồng ý có cam kết "Tôi sẽ giải thích cho con biết về OGK trước khi cài"; trẻ được thông báo khi agent khởi động (NT1) và có trang "Ứng dụng này ghi nhận gì về em". **Đã chốt phạm vi đồ án:** chưa bổ sung bước xác nhận điện tử riêng của trẻ trong mã; ghi rõ là hướng phát triển thực tế. |

## 10. Quyền của trẻ (NT5 — minh bạch hai chiều)

| Quyền | Hiện thực |
|---|---|
| Biết mình đang được hỗ trợ | Biểu tượng khay luôn hiện; thông báo mỗi lần khởi động; trang "Ứng dụng này ghi nhận gì về em" (`dashboard/src/child/ChildApp.tsx::Privacy`); bản dành cho trẻ `docs/PRIVACY_CHO_EM.md` |
| Xem **cùng bộ báo cáo** bố mẹ xem | `routers/child.py::report` gọi chung `report_service.build_report` với dashboard phụ huynh (`test_reports_shared_csv_pdf`) |
| Xem luật hiện tại và **ai đã đổi luật**, lúc nào | `routers/child.py::child_audit` + `services/audit.py::friendly_text` ("Thứ Ba 12/11, Mẹ đổi giờ chơi ngày thường từ 60 phút thành 90 phút."). Trẻ không thấy IP và các dòng đăng nhập của phụ huynh |
| Xin thêm giờ, báo chặn nhầm — **luôn có phản hồi** | Tray → `ipc/local_api.py` → `POST /device/requests`; phụ huynh trả lời bắt buộc kèm lời nhắn (`RequestDecisionIn.message` tối thiểu 1 ký tự); phản hồi về Tray qua lệnh `request_update` |
| Biết **vì sao** bị chặn và **ai đặt luật** | `dns/matcher.py::Decision.reason`, `apps/app_controller.py::AppVerdict.reason`, trang giải thích cục bộ, thông báo Tray (NT4) |
| Luôn liên hệ được trợ giúp | Danh sách miễn chặn NT6 (`services/safelist.py`) tra **trước** mọi luật chặn; màn hình khóa hiện 111, 112, 113, 114, 115 |
| Trang của trẻ chỉ đọc dữ liệu của chính mình | `child_id` lấy từ phiên, không lấy từ URL (`test_child_view_reads_only_own_data`) |

## 11. Không chia sẻ với bên thứ ba (C3)

- Dữ liệu chỉ đi giữa **máy của trẻ ↔ máy chủ OGK** do gia đình/nhóm tự vận hành, qua TLS 1.2+ có ghim chứng chỉ.
- Dashboard không tải gì từ bên ngoài: CSP `default-src 'self'` (`server/app/main.py`), phông chữ đóng gói qua `@fontsource` và `assets/fonts`, không analytics, không báo lỗi từ xa (`tests/unit/test_forbidden.py::test_dashboard_has_no_external_resources`, `test_server_security.py::test_security_headers`).
- Ngoại lệ kỹ thuật duy nhất ra Internet: agent chuyển tiếp **truy vấn DNS** (chỉ tên miền) tới DNS thượng nguồn cấu hình trong `agent_config.json` (mặc định `1.1.1.1`, `8.8.8.8`) — điều mà mọi máy tính vốn làm khi vào mạng. OGK không gửi kèm định danh của trẻ. Phụ huynh có thể đổi sang DNS của nhà mạng/router.
- Bảng phân loại tên miền và thư viện `tldextract` chạy **ngoại tuyến** (không tải danh sách từ mạng).

## 12. Biện pháp bảo vệ kỹ thuật (tóm tắt — chi tiết ở `docs/THREATMODEL.md`)

Argon2id cho mật khẩu · khóa tạm 15 phút sau 5 lần sai · TOTP · cookie `HttpOnly; Secure; SameSite=Lax` · phiên lưu phía máy chủ · CSRF cho mọi thao tác ghi · AES-256-GCM cho trường nhạy cảm · SHA-256 cho token/mã · chính sách ký Ed25519 · ghim chứng chỉ trên agent · lọc quyền sở hữu ở tầng truy vấn (chống IDOR) · DPAPI cho token trên máy trẻ · nhật ký kiểm toán chỉ-thêm.

## 13. Giới hạn đã biết và điểm nhóm cần xác nhận

| # | Nội dung | Ảnh hưởng | Đề xuất |
|---|---|---|---|
| 1 | `devices.agent_version` và `policies.created_by` chỉ được ghi, chưa được hiển thị/đọc ở đâu | Mục đích nêu trên (hỗ trợ kỹ thuật; ai phát hành phiên bản) chưa được dùng trên giao diện | **Đã chốt:** giữ nguyên trong lược đồ phục vụ audit/hỗ trợ kỹ thuật; có thể hiển thị trên UI ở bản nâng cấp |
| 2 | Chưa có chức năng xóa **tài khoản phụ huynh** (xóa hồ sơ trẻ đã có — mục 8.2) | Bảng `parents` và nhật ký mức phụ huynh giữ đến khi người vận hành xóa thủ công | Thêm API xóa tài khoản (cascade đã sẵn trong lược đồ) |
| 3 | `agent.log` đã xoay vòng (1 MB × 3) nhưng không theo hạn 90 ngày và không bị "xóa toàn bộ" xóa | Có thể còn tên ứng dụng trong log cũ | Xóa log khi nhận lệnh `wipe`, hoặc lọc tên ứng dụng khỏi log |
| 4 | Xóa hồ sơ trẻ khi máy của trẻ đang tắt: máy bị thu hồi token nhưng không nhận được lệnh xóa cache | Cache cục bộ (hàng đợi sự kiện, bộ đếm) còn trên máy đến khi gỡ cài đặt | Agent tự xóa cache khi nhận 401 "thiết bị đã bị thu hồi" |
| 5 | `uninstall_verifier` trên agent là băm mật khẩu **tại thời điểm ghép đôi**; đổi mật khẩu sau đó không cập nhật | Gỡ ngoại tuyến vẫn dùng mật khẩu cũ | Gửi bản băm mới qua lệnh khi đổi mật khẩu |
| 6 | Mọi tiến trình chạy dưới tài khoản của trẻ đọc được `ipc/tray_token` (cần để Tray hoạt động) | Có thể gửi nhịp "biểu tượng đang hiện" giả và gửi yêu cầu hàng loạt (API cục bộ chưa giới hạn tần suất) | Xem THREATMODEL T09, T13 |
| 7 | ACL mới của `C:\ProgramData\OGK` (Users không đọc được `agent.db`, `token.bin`) chưa chạy thật trên máy ảo | Nếu ACL không áp đúng, rủi ro T07/T08 quay lại | **Cần kiểm chứng (Admin)** — `docs/CHUA_KIEM_CHUNG.md` 1.6–1.8 |
| 8 | Chưa ghi nhận ý kiến của chính trẻ khi ghép đôi | Xem mục 9 | **Đã chốt:** giữ phạm vi hiện tại (NT1 + cam kết phụ huynh), ghi là hướng phát triển |

## 14. Đối chiếu với mã

- Lược đồ sự kiện đúng 7 cột dữ liệu + 2 cột kỹ thuật, `type` đúng 9 loại: `tests/unit/test_server_security.py::test_event_schema_has_exactly_seven_data_columns`
- Agent ghi sự kiện tối thiểu, từ chối URL: `tests/unit/test_filtering.py::test_event_recorder_minimal_schema_and_no_urls`
- Máy chủ chống trùng bằng `idem_key`, từ chối `subject` dạng URL: `tests/unit/test_server_security.py::test_event_ingest_idempotent_and_rejects_urls`
- Đồng bộ ngoại tuyến không trùng: `tests/integration/test_04_07_offline_pin.py::test_4_offline_buffer_then_sync_without_duplicates`
- Cột mã hóa không lưu bản rõ: `tests/unit/test_server_security.py::test_encrypted_columns_not_plaintext_in_db`, `test_aes_gcm_roundtrip_and_tamper`
- Argon2id: `tests/unit/test_server_security.py::test_argon2id_hash_and_verify`
- Đồng ý bắt buộc trước khi tạo mã ghép đôi: `tests/unit/test_server_security.py::test_pairing_requires_consent`; mã hết hạn và dùng một lần: `test_pairing_code_expiry_and_single_use`
- Lưu trữ 90 ngày: `tests/unit/test_retention_audit.py::test_retention_purges_older_than_90_days`
- Xóa toàn bộ trên máy chủ và agent: `tests/integration/test_06_wipe_reports.py::test_6_wipe_server_and_agent`
- Trẻ xem cùng báo cáo: `tests/integration/test_06_wipe_reports.py::test_reports_shared_csv_pdf`
- Trẻ chỉ đọc dữ liệu của mình; phụ huynh B không đọc được dữ liệu của A: `tests/integration/test_05_idor.py::test_child_view_reads_only_own_data`, `test_parent_b_cannot_access_parent_a`
- Nhật ký chỉ-thêm, có giá trị cũ/mới và câu dễ hiểu cho trẻ: `tests/unit/test_retention_audit.py::test_audit_has_no_update_or_delete_api`, `test_policy_change_audited_with_old_new_and_friendly_text`
- Không biểu tượng khay → không thu, tự dừng: `tests/unit/test_filtering.py::test_no_collection_without_tray_icon`, `tests/unit/test_agent_policy_tokens.py::test_tray_watchdog_relaunch_then_self_stop`
- Không có API giám sát (tiêu đề cửa sổ, phím, màn hình, clipboard), không tài nguyên ngoài, không commit bí mật: `tests/unit/test_forbidden.py::test_agent_and_server_have_no_surveillance_apis`, `test_dashboard_has_no_external_resources`, `test_no_secrets_committed`
- Header bảo mật (CSP chỉ `self`): `tests/unit/test_server_security.py::test_security_headers`
- Cache chính sách bị sửa → chính sách dự phòng thận trọng, không "thoát" kiểm soát: `tests/integration/test_privacy_hardening.py::test_tampered_cache_falls_back_to_conservative_policy`
- Xóa toàn bộ giữ nhật ký, xóa yêu cầu chưa gửi của trẻ: `tests/integration/test_privacy_hardening.py::test_wipe_keeps_audit_and_clears_unsent_child_text`
- Ghép lại cùng máy thu hồi thiết bị cũ (mục đích của `devices.fingerprint`): `tests/integration/test_privacy_hardening.py::test_repair_same_machine_revokes_old_device`
- `tray_token` nằm riêng trong thư mục `ipc`: `tests/integration/test_privacy_hardening.py::test_tray_token_in_separate_ipc_folder`
- Xóa hồ sơ trẻ cần gõ đúng tên + mật khẩu: `tests/integration/test_privacy_hardening.py::test_delete_child_profile_requires_name_and_password`
- Refresh token hết hạn sau 90 ngày (`devices.refresh_expires_at`): `tests/integration/test_p5_and_hardening.py::test_refresh_token_expires_after_90_days`
- Vai trò admin chỉ thấy số đếm, không dữ liệu cá nhân: `tests/integration/test_p5_and_hardening.py::test_admin_role_overview_without_personal_data`
- Chính sách hết hạn (P5): `tests/integration/test_p5_and_hardening.py::test_p5_fail_closed_limited_keeps_rules_but_opens_education`, `test_p5_fail_open_disables_all_enforcement`
