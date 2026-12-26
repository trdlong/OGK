# Chính sách quyền riêng tư của OGK (bản dành cho phụ huynh)

Bản rút gọn viết cho trẻ em đọc nằm tại [Phụ lục cuối tài liệu này](#15-phụ-lục-phiên-bản-dành-cho-trẻ-đọc-ogk-ghi-nhận-gì-về-em), tệp riêng [`docs/PRIVACY_CHO_EM.md`](PRIVACY_CHO_EM.md) và trang "Ứng dụng này ghi nhận gì về em" trong giao diện của trẻ.

## 1. Tổng quan

Tài liệu này trình bày danh mục dữ liệu mà hệ thống OGK thu thập, mục đích sử dụng, thời hạn lưu trữ và đối tượng được xem, đáp ứng yêu cầu F3.5. Toàn bộ danh mục ở mục 4 khớp trực tiếp với lược đồ cơ sở dữ liệu trong `server/app/models/core.py` gồm 15 bảng và 125 cột. Phiên bản văn bản đồng ý hiện hành trong mã nguồn là `consent_version = "2026.1"` (`server/app/config.py`).

Các nguyên tắc xử lý dữ liệu chính của OGK:

- Dữ liệu ghi nhận ở mức tối thiểu: chỉ lưu tên ứng dụng (ví dụ `scratch.exe`), tên miền cấp hai (ví dụ `olm.vn`), thời lượng, thời điểm sử dụng, yêu cầu trẻ gửi (xin thêm giờ, báo chặn nhầm) và nhiệm vụ do phụ huynh giao.
- Không thu thập nội dung riêng tư: không ghi tin nhắn, email, tài liệu, URL đầy đủ, tiêu đề cửa sổ, phím gõ, ảnh màn hình hay nội dung clipboard (mục 3).
- Tự động xóa sau 90 ngày: dữ liệu sử dụng được dọn định kỳ mỗi 6 giờ và mỗi khi máy chủ khởi động (mục 7).
- Minh bạch hai chiều: chỉ phụ huynh sở hữu tài khoản và chính trẻ xem được báo cáo; trẻ xem cùng bộ báo cáo tổng hợp với phụ huynh (NT5).
- Không chia sẻ bên thứ ba: không dùng dịch vụ phân tích, CDN, phông tải từ mạng hay dịch vụ báo lỗi từ xa (C3).
- Quyền xóa dữ liệu: phụ huynh có thể xóa toàn bộ dữ liệu sử dụng trên cả máy chủ lẫn máy trẻ (mục 8.1), hoặc xóa hẳn hồ sơ trẻ cùng toàn bộ dữ liệu liên quan (mục 8.2).
- Công khai hoạt động trên máy trẻ: biểu tượng OGK luôn hiển thị ở khay hệ thống; nếu không hiển thị được, agent ngừng thu thập và tự dừng (F5.9).

### 1.1. Bảng tóm tắt dữ liệu, mục đích, thời hạn và người xem

Bảng sau tóm tắt toàn bộ 15 bảng (125 cột) trên máy chủ theo nhóm mục đích. Chi tiết từng cột và dạng lưu trữ nằm ở mục 4. Trong bảng, "Nội bộ" nghĩa là chỉ mã máy chủ sử dụng, không hiển thị trên giao diện; "Agent" là phần mềm OGK chạy trên máy của trẻ.

| Bảng | Trường dữ liệu | Mục đích | Thời hạn lưu | Ai xem được |
| --- | --- | --- | --- | --- |
| `parents` | `id`, `role`, `created_at` | Định danh phụ huynh, phân quyền, thời điểm tạo tài khoản | Đến khi xóa tài khoản | Nội bộ |
|  | `email`, `totp_enabled` | Đăng nhập và trạng thái xác thực hai yếu tố | Đến khi xóa tài khoản | Phụ huynh |
|  | `display_name` | Hiển thị tên người đặt luật cho trẻ | Đến khi xóa tài khoản | Phụ huynh, trẻ, agent |
|  | `password_hash` | Xác thực đăng nhập và thao tác nhạy cảm (Argon2id) | Đến khi xóa tài khoản | Nội bộ |
|  | `totp_secret` | Bí mật xác thực hai yếu tố (AES-GCM) | Đến khi tắt TOTP | Phụ huynh (một lần khi bật) |
|  | `failed_logins`, `locked_until` | Khóa tạm 15 phút sau 5 lần sai mật khẩu | Đến khi đăng nhập đúng | Nội bộ |
|  | `pause_until` | Thời điểm hết "Tạm nghỉ của phụ huynh" (tối đa 2 giờ) | Ghi đè mỗi lần bật hoặc tắt | Phụ huynh, trẻ, agent |
| `sessions` | `id`, `token_hash`, `role`, `parent_id`, `child_id`, `created_at`, `expires_at`, `revoked` | Quản lý và thu hồi phiên phía máy chủ (SHA-256) | 12 giờ (phụ huynh), 2 giờ (trẻ) | Nội bộ |
|  | `csrf_token` | Chống giả mạo yêu cầu liên trang (CSRF) | Theo phiên | Trình duyệt của người dùng |
| `children` | `id`, `parent_id`, `created_at` | Liên kết hồ sơ trẻ với đúng phụ huynh | Đến khi xóa hồ sơ trẻ | Nội bộ |
|  | `display_name`, `avatar` | Tên gọi ở nhà (AES-GCM) và hình đại diện | Đến khi xóa hồ sơ trẻ | Phụ huynh, trẻ |
|  | `birth_year` | Gợi ý mức lọc theo độ tuổi (không bắt buộc) | Đến khi xóa hồ sơ trẻ | Phụ huynh |
|  | `avatar_image` | Ảnh đại diện tự tải lên, đã bỏ EXIF (AES-GCM) | Đến khi đổi hình, xóa dữ liệu hoặc xóa hồ sơ | Phụ huynh, trẻ |
| `devices` | `id` | Định danh thiết bị, gắn token đúng máy | Đến khi xóa hồ sơ trẻ | Nội bộ, agent |
|  | `child_id`, `parent_id`, `revoked`, `fingerprint`, `agent_version` | Liên kết gia đình, trạng thái thu hồi, định danh phần cứng đã băm (AES-GCM), phiên bản agent | Đến khi xóa hồ sơ trẻ (`agent_version` ghi đè mỗi 60 giây) | Nội bộ |
|  | `refresh_token_hash`, `refresh_expires_at` | Làm mới access token của thiết bị (SHA-256) | 90 ngày hoặc đến khi thu hồi | Nội bộ |
|  | `name`, `created_at`, `last_seen`, `policy_version_ack`, `state`, `used_today_sec`, `remaining_sec`, `pending_wipe` | Theo dõi trạng thái kết nối, phiên bản luật, thời lượng hôm nay và trạng thái xóa bộ đệm | Các trường trạng thái ghi đè mỗi 60 giây; còn lại đến khi xóa hồ sơ | Phụ huynh |
| `access_tokens` | `token_hash`, `device_id`, `expires_at` | Xác thực yêu cầu của agent (SHA-256) | 15 phút | Nội bộ |
| `consents` | `id`, `parent_id`, `child_id`, `consent_version`, `text_sha256`, `ip`, `created_at` | Bằng chứng đồng ý của phụ huynh khi ghép đôi | Đến khi xóa hồ sơ trẻ | Nội bộ (phụ huynh thấy qua nhật ký) |
| `pairing_codes` | `code_hash` | Đổi mã 8 ký tự lấy thiết bị (SHA-256) | Mã 10 phút, xóa dòng sau 1 ngày | Phụ huynh (mã rõ, một lần) |
|  | `id`, `parent_id`, `child_id`, `consent_id`, `expires_at`, `used_at` | Ghép đúng gia đình, gắn với bản ghi đồng ý, dùng một lần | Như trên | Nội bộ |
|  | `uninstall_verifier` | Kiểm mật khẩu gỡ cài đặt khi ngoại tuyến (Argon2id) | Như trên | Nội bộ, agent |
| `policies` | `id`, `child_id`, `created_at`, `created_by` | Liên kết và thời điểm phát hành chính sách | Đến khi xóa hồ sơ trẻ | Nội bộ |
|  | `version`, `signature` | Số phiên bản và chữ ký số Ed25519 | Đến khi xóa hồ sơ trẻ | Phụ huynh (số phiên bản), agent |
|  | `body_json` | Nội dung luật lọc và giới hạn thời gian | Đến khi xóa hồ sơ trẻ | Phụ huynh, trẻ (tóm tắt), agent |
| `events` | `id`, `idem_key` | Cột kỹ thuật: khóa chính và khóa chống đếm trùng (mục 5.1) | 90 ngày | Nội bộ |
|  | `ts`, `type`, `subject`, `duration_sec` | Dữ liệu tổng hợp báo cáo: thời điểm, loại, tên ứng dụng hoặc miền cấp hai, thời lượng | 90 ngày | Phụ huynh, trẻ (dạng tổng hợp) |
|  | `device_id`, `child_id`, `policy_id` | Gắn với đúng thiết bị, trẻ và phiên bản luật | 90 ngày | Nội bộ |
| `daily_usage` | `day`, `used_sec` | Tổng số giây dùng máy mỗi ngày | 90 ngày | Phụ huynh, trẻ |
|  | `id`, `child_id`, `device_id`, `updated_at` | Liên kết và thời điểm cập nhật | 90 ngày | Nội bộ |
| `commands` | `id`, `type`, `payload_json` | Lệnh khóa, mở khóa, cộng giờ, xóa đệm và phản hồi yêu cầu | 90 ngày | Agent; trẻ thấy lời nhắn |
|  | `device_id`, `created_at` | Thiết bị đích và thời điểm tạo lệnh | 90 ngày | Nội bộ |
|  | `status`, `acked_at` | Trạng thái tiếp nhận lệnh của thiết bị | 90 ngày | Phụ huynh |
| `child_requests` | `id`, `child_id`, `device_id` | Liên kết yêu cầu với trẻ và thiết bị | 90 ngày | Nội bộ |
|  | `kind`, `minutes`, `subject`, `reason`, `status`, `created_at`, `response_message`, `responded_at` | Yêu cầu xin thêm giờ, báo chặn nhầm và phản hồi của phụ huynh | 90 ngày | Phụ huynh, trẻ |
| `tasks` | `id`, `child_id` | Liên kết nhiệm vụ với trẻ | 90 ngày | Nội bộ |
|  | `title`, `reward_minutes`, `status` | Nội dung nhiệm vụ, số phút thưởng và trạng thái | 90 ngày | Phụ huynh, trẻ |
|  | `created_at`, `reported_at`, `decided_at` | Thời điểm giao, báo hoàn thành và duyệt | 90 ngày | Phụ huynh |
| `child_login_codes` | `code_hash` | Mã mở trang của em không cần mật khẩu (SHA-256) | 2 phút | Agent (mã rõ, một lần) |
|  | `id`, `child_id`, `expires_at`, `used` | Gắn đúng trẻ và bảo đảm dùng một lần | 2 phút | Nội bộ |
| `audit_log` | `id`, `parent_id`, `child_id` | Thứ tự ghi và lọc quyền truy cập nhật ký | 90 ngày | Nội bộ |
|  | `ts`, `actor_type`, `action`, `old_value`, `new_value` | Lịch sử thay đổi luật và sự cố vận hành | 90 ngày | Phụ huynh, trẻ (diễn đạt lại) |
|  | `actor_id`, `ip`, `target` | Truy vết tài khoản, địa chỉ IP và đối tượng tác động | 90 ngày | Phụ huynh |

Dữ liệu lưu cục bộ trên máy tính của trẻ (chi tiết ở mục 6):

| Dữ liệu | Mục đích | Thời hạn lưu | Ai xem được |
| --- | --- | --- | --- |
| `event_queue` | Đệm sự kiện khi mất kết nối mạng | Đến khi máy chủ xác nhận | Agent |
| `usage` | Đếm thời lượng ngày và ngân sách nhóm khi ngoại tuyến | Tối đa 14 ngày | Agent; trẻ xem qua Tray |
| `kv.device_id`, `kv.child_id`, `kv.policy_envelope`, `kv.policy_pubkey`, `kv.uninstall_verifier` | Xác định thiết bị, áp chính sách có chữ ký, xác minh gỡ cài đặt ngoại tuyến | Đến khi gỡ cài đặt | Agent |
| `kv.pending_requests`, `kv.requests_cache` | Đệm yêu cầu của trẻ và lưu phản hồi gần nhất | Đến khi gửi xong hoặc ghi đè | Trẻ (qua Tray) |
| `kv.pending_incidents` | Đệm sự cố chờ báo lên nhật ký kiểm toán | Đến khi gửi xong | Agent; phụ huynh xem qua nhật ký |
| `kv.last_sync_ts`, `kv.last_trusted_ts`, `kv.processed_cmds`, `kv.enforcer`, `kv.uninstalled` | Duy trì giờ tin cậy, chống lặp lệnh và giữ trạng thái khóa qua khởi động lại | Ghi đè | Agent |
| `token.bin` | Lưu token thiết bị (mã hóa DPAPI) | Đến khi gỡ cài đặt | Agent |
| `ipc/tray_token`, `agent_config.json`, `agent.pid`, `tray.pid` | Cấu hình và xác thực giao tiếp cục bộ giữa agent với Tray | Ghi đè hoặc đến khi gỡ cài đặt | Agent, Tray |
| `agent.log` | Nhật ký vận hành (không chứa URL hay nội dung riêng tư) | Xoay vòng, tối đa khoảng 4 MB | Quản trị viên máy |

## 2. Phạm vi sử dụng hợp pháp (F5.9)

OGK chỉ dành cho cha mẹ hoặc người giám hộ hợp pháp hỗ trợ con chưa thành niên sử dụng máy tính trong gia đình. Nghiêm cấm cài đặt hoặc sử dụng OGK để theo dõi người trưởng thành (vợ hoặc chồng, người yêu, nhân viên, người thân đã trưởng thành) hay cài trên máy tính của người khác khi không có sự đồng ý, vì hành vi này có thể vi phạm pháp luật về bảo vệ dữ liệu cá nhân và bí mật đời sống riêng tư.

Các cơ chế kỹ thuật hạn chế việc lạm dụng làm phần mềm theo dõi kín (xem phân tích chi tiết và rủi ro còn lại ở `docs/THREATMODEL.md`, mục T13):

- Không có chế độ ẩn: biểu tượng khay luôn hiện và thông báo "OGK đang chạy để giúp em dùng máy tính hợp lý" hiển thị mỗi lần khởi động (`agent/ogk_agent/runtime.py::AgentRuntime.run`).
- Tự dừng khi mất biểu tượng: nếu không hiển thị được biểu tượng, agent mở lại Tray sau 15 giây; quá 60 giây agent ngừng thu thập, ghi sự cố và tự dừng (`runtime.py::_watch_tray`, `collecting`).
- Công khai tiến trình và dịch vụ: dịch vụ Windows có tên và mô tả rõ ràng, không ẩn tiến trình, không chặn Task Manager (`apps/app_controller.py::PROTECTED` chứa `taskmgr.exe`).
- Dữ liệu tối thiểu: không thu tin nhắn, URL, phím gõ hay ảnh màn hình nên không phục vụ mục đích do thám.
- Đường gỡ hợp pháp rõ ràng: gỡ cài đặt bằng mật khẩu phụ huynh thông qua `uninstall_agent.bat` (F4.5).

## 3. Dữ liệu OGK không bao giờ thu thập

- Nội dung tin nhắn, email và tài liệu (C1): agent chỉ đọc tên tiến trình, mã SHA-256 của tệp thực thi (`apps/app_controller.py`), tên miền trong truy vấn DNS (`dns/proxy.py`) và thời điểm thao tác cuối qua `GetLastInputInfo` (`tray/tray_app.py::idle_seconds`, không đọc nội dung phím).
- Địa chỉ URL đầy đủ: cơ sở dữ liệu không có cột URL. Agent chỉ thấy tên miền ở tầng DNS; với trang đã bị chặn qua HTTPS, `dns/tls_notice.py` đọc tên máy chủ trong lời chào TLS (SNI) để thông báo lý do cho trẻ và không giải mã kết nối. Cả `EventRecorder.record` (agent) và `event_service.subject_is_safe` (máy chủ) đều từ chối chuỗi `subject` chứa `/`, `\`, `?`, `://`, `#`, `@`.
- Tiêu đề cửa sổ: mã nguồn không gọi `GetWindowText` hoặc `GetForegroundWindow` (kiểm tra tự động bởi `tests/unit/test_forbidden.py::test_agent_and_server_have_no_surveillance_apis`).
- Thao tác bàn phím: không sử dụng `SetWindowsHookEx`, `WH_KEYBOARD` hay `pynput`.
- Ảnh chụp màn hình: thư mục `agent/` và `server/` không sử dụng `ImageGrab`, `BitBlt` hay `PrintWindow`.
- Nội dung clipboard: không gọi `OpenClipboard`, `GetClipboardData` hay `pyperclip`.
- Đường dẫn tệp và tham số dòng lệnh của ứng dụng: sự kiện chỉ ghi tên tiến trình (`AppController.scan_once`); đường dẫn tệp thực thi chỉ dùng tạm trong RAM để tính SHA-256 (`apps/hashing.py::HashCache`), không ghi xuống đĩa.
- Vị trí, camera và micro: không có mã truy cập các thiết bị này; máy chủ gửi header `Permissions-Policy: camera=(), microphone=(), geolocation=()` (`server/app/main.py`).

## 4. Chi tiết dữ liệu lưu trên máy chủ (`server/app/models/core.py`)

### 4.0. Quy ước trình bày

Các dạng lưu trữ dùng trong các bảng bên dưới:

- `AES-GCM`: cột kiểu `EncryptedText`, mã hóa AES-256-GCM với nonce 12 byte ngẫu nhiên mỗi lần ghi, khóa đọc từ biến môi trường `OGK_DATA_KEY` (`server/app/security/crypto.py`). Bản mã bị sửa sẽ gây lỗi giải mã.
- `SHA-256`: chỉ lưu bản băm của token hoặc mã ngẫu nhiên có entropy cao (`crypto.sha256_hex`), máy chủ không giữ bản rõ.
- `Argon2id`: bản băm mật khẩu dùng passlib với tham số 64 MiB, 3 vòng, 4 luồng (`server/app/security/passwords.py`).
- `Bản rõ`: lưu nguyên giá trị.

Các đối tượng được xem gồm Phụ huynh (chủ tài khoản, qua dashboard), Trẻ (qua trang `child-view` hoặc Tray), Agent (thiết bị đã ghép đôi, qua Bearer token) và Nội bộ (chỉ mã máy chủ đọc, không hiển thị lên giao diện).

Về quyền của người vận hành máy chủ: người nắm cả tệp `server/instance/ogk.db` và tệp `.env` chứa `OGK_DATA_KEY` về kỹ thuật có thể giải mã các cột mã hóa; trong mô hình tự vận hành tại gia đình hoặc phòng lab, vai trò này thuộc về phụ huynh hoặc người triển khai. Vai trò `admin` (`parents.role`) chỉ có duy nhất API `GET /api/v1/admin/overview` (`routers/parent.py::admin_overview`, bảo vệ bởi `security/deps.py::require_admin`) trả về tổng số phụ huynh, hồ sơ trẻ và thiết bị đang hoạt động, không trả dữ liệu cá nhân hay sự kiện sử dụng.

Thời hạn "90 ngày" do tác vụ `server/app/jobs/retention.py::purge_expired` thực thi (mặc định 90 ngày, cấu hình qua `OGK_RETENTION_DAYS`). Thao tác "Xóa toàn bộ" tương ứng hàm `server/app/services/wipe_service.py::wipe_child_data` (mục 8.1).

### 4.1. Bảng `parents` (tài khoản phụ huynh)

Thời hạn lưu chung: đến khi xóa tài khoản (hiện chưa có chức năng xóa tài khoản trên giao diện, xem mục 13).

| Trường | Dạng lưu | Mục đích | Thời hạn | Ai xem |
| --- | --- | --- | --- | --- |
| `id` | Bản rõ | Khóa chính, liên kết trẻ và thiết bị với đúng phụ huynh (chống IDOR, F5.6) | Chung của bảng | Nội bộ |
| `email` | Bản rõ | Tên đăng nhập duy nhất (OGK không gửi email) | Chung của bảng | Phụ huynh |
| `display_name` | Bản rõ | Tên hiển thị ("Mẹ", "Bố") để trẻ biết ai đặt luật (NT4), đưa vào `rule_owner` của chính sách | Chung của bảng | Phụ huynh, trẻ, agent |
| `password_hash` | Argon2id | Xác thực đăng nhập và thao tác nhạy cảm (ghép đôi, xóa dữ liệu, tạm nghỉ, tắt TOTP, gỡ cài đặt) | Chung của bảng | Nội bộ |
| `role` | Bản rõ | Phân quyền `parent` hoặc `admin` (F5.6) | Chung của bảng | Nội bộ |
| `totp_secret` | AES-GCM | Bí mật xác thực hai yếu tố (F5.1) | Đến khi tắt TOTP (đặt rỗng) | Phụ huynh (một lần khi bật) |
| `totp_enabled` | Bản rõ | Xác định có yêu cầu mã 6 số khi đăng nhập hay không | Chung của bảng | Phụ huynh |
| `failed_logins` | Bản rõ | Đếm số lần nhập sai mật khẩu liên tiếp để khóa tạm sau 5 lần (F5.1) | Đặt về 0 khi đúng hoặc khi khóa | Nội bộ |
| `locked_until` | Bản rõ | Thời điểm hết khóa tạm 15 phút | Xóa khi đăng nhập đúng | Nội bộ (thông báo giờ mở) |
| `pause_until` | Bản rõ | Thời điểm kết thúc "Tạm nghỉ của phụ huynh" (tối đa 2 giờ, F4.6) | Ghi đè mỗi lần bật hoặc tắt | Phụ huynh, trẻ, agent |
| `created_at` | Bản rõ | Thời điểm tạo tài khoản | Chung của bảng | Nội bộ |

### 4.2. Bảng `sessions` (phiên đăng nhập phía máy chủ, F5.2)

Thời hạn lưu chung: 12 giờ với phiên phụ huynh và 2 giờ với phiên trẻ; `purge_expired` xóa các dòng quá `expires_at`.

| Trường | Dạng lưu | Mục đích | Thời hạn | Ai xem |
| --- | --- | --- | --- | --- |
| `id` | Bản rõ | Khóa chính | Chung của bảng | Nội bộ |
| `token_hash` | SHA-256 | Tra phiên từ cookie `ogk_session` (phụ huynh) hoặc `ogk_child_session` (trẻ) | Chung của bảng | Nội bộ |
| `role` | Bản rõ | Vai trò của phiên (`parent`, `admin` hoặc `child-view`) | Chung của bảng | Nội bộ |
| `parent_id` | Bản rõ | Gắn phiên với phụ huynh để lọc quyền sở hữu | Chung của bảng | Nội bộ |
| `child_id` | Bản rõ | Gắn phiên `child-view` với đúng hồ sơ trẻ | Chung của bảng | Nội bộ |
| `csrf_token` | Bản rõ | Đối chiếu với header `X-CSRF-Token` ở mọi thao tác ghi (`main.py::security_middleware`) | Chung của bảng | Trình duyệt của người dùng |
| `created_at` | Bản rõ | Thời điểm tạo phiên | Chung của bảng | Nội bộ |
| `expires_at` | Bản rõ | Thời điểm hết hạn phiên | Chung của bảng | Nội bộ |
| `revoked` | Bản rõ | Hủy hiệu lực phiên phía máy chủ khi đăng xuất hoặc đổi mật khẩu | Chung của bảng | Nội bộ |

Hai cookie `ogk_session` và `ogk_child_session` được tách riêng để mở trang của trẻ trên cùng trình duyệt không làm đăng xuất phụ huynh.

### 4.3. Bảng `children` (hồ sơ trẻ)

Thời hạn lưu chung: đến khi phụ huynh xóa hẳn hồ sơ trẻ (mục 8.2). "Xóa toàn bộ dữ liệu" giữ lại hồ sơ để thiết bị tiếp tục được bảo vệ.

| Trường | Dạng lưu | Mục đích | Thời hạn | Ai xem |
| --- | --- | --- | --- | --- |
| `id` | Bản rõ | Khóa chính liên kết dữ liệu của trẻ | Chung của bảng | Nội bộ |
| `parent_id` | Bản rõ | Lọc quyền sở hữu theo phụ huynh (`deps.py::owned_child`) | Chung của bảng | Nội bộ |
| `display_name` | AES-GCM | Tên gọi ở nhà hiển thị trên dashboard và trang của em (khuyến nghị dùng biệt danh) | Chung của bảng | Phụ huynh, trẻ |
| `birth_year` | Bản rõ | Năm sinh (không bắt buộc) giúp chọn mức lọc; không lưu ngày và tháng sinh | Chung của bảng | Phụ huynh |
| `avatar` | Bản rõ | Tên hình đại diện trong bộ 12 hình sẵn có, hoặc `photo` khi tải ảnh lên | Chung của bảng | Phụ huynh, trẻ |
| `avatar_image` | AES-GCM | Ảnh đại diện phụ huynh tự tải lên (không bắt buộc, mặc định trống) | Đến khi đổi hình, xóa dữ liệu (mục 8.1) hoặc xóa hồ sơ (mục 8.2) | Phụ huynh, trẻ |
| `created_at` | Bản rõ | Thời điểm tạo hồ sơ | Chung của bảng | Nội bộ |

Với `avatar_image`, trình duyệt cắt vuông, thu nhỏ về 256 px và vẽ lại để loại bỏ siêu dữ liệu EXIF trước khi gửi; máy chủ kiểm tra lại, từ chối tệp còn EXIF và chỉ nhận PNG, JPEG, WebP tối đa 200 KB (`server/app/services/avatar_service.py`). Ảnh này không gửi xuống agent hay bên thứ ba.

### 4.4. Bảng `devices` (máy tính của trẻ đã ghép đôi)

Thời hạn lưu chung: đến khi xóa hồ sơ trẻ (mục 8.2). Thiết bị đã gỡ hoặc thay thế được đánh dấu `revoked`.

| Trường | Dạng lưu | Mục đích | Thời hạn | Ai xem |
| --- | --- | --- | --- | --- |
| `id` | Bản rõ | UUID ngẫu nhiên định danh thiết bị, gắn token đúng máy (F5.4) | Chung của bảng | Nội bộ, agent |
| `child_id` | Bản rõ | Gắn thiết bị với trẻ (mô hình 1 phụ huynh, n trẻ, m thiết bị; F4.1) | Chung của bảng | Nội bộ |
| `parent_id` | Bản rõ | Lọc quyền sở hữu (`deps.py::owned_device`) | Chung của bảng | Nội bộ |
| `name` | Bản rõ | Tên hiển thị của máy (mặc định "Máy tính của con") | Chung của bảng | Phụ huynh |
| `fingerprint` | AES-GCM | Bản băm SHA-256 của `"ogk:" + MachineGuid` tính trên agent (`platform/base.py::machine_fingerprint`) | Chung của bảng | Nội bộ |
| `refresh_token_hash` | SHA-256 | Xác thực khi xoay vòng access token | Xóa rỗng khi thu hồi thiết bị | Nội bộ |
| `refresh_expires_at` | Bản rõ | Hạn 90 ngày của refresh token kể từ lần cấp gần nhất (`device_service.issue_tokens`) | Ghi đè mỗi lần làm mới; xóa rỗng khi thu hồi | Nội bộ |
| `revoked` | Bản rõ | Thu hồi thiết bị khi gỡ, thay thế hoặc xóa hồ sơ trẻ (F5.4) | Chung của bảng | Nội bộ |
| `last_seen` | Bản rõ | Xác định trạng thái trực tuyến hoặc ngoại tuyến | Ghi đè mỗi heartbeat (60 giây) | Phụ huynh |
| `policy_version_ack` | Bản rõ | Số phiên bản chính sách agent đã áp dụng (F4.2) | Ghi đè mỗi heartbeat | Phụ huynh |
| `state` | Bản rõ | Trạng thái hiện tại: `active`, `grace`, `locked` hoặc `paused` | Ghi đè mỗi heartbeat | Phụ huynh |
| `used_today_sec` | Bản rõ | Tổng giây đã dùng trong ngày hiển thị trên trang Tổng quan | Ghi đè mỗi heartbeat; về 0 khi xóa dữ liệu | Phụ huynh |
| `remaining_sec` | Bản rõ | Số giây còn lại trong ngày | Ghi đè mỗi heartbeat | Phụ huynh |
| `agent_version` | Bản rõ | Phiên bản phần mềm agent phục vụ hỗ trợ kỹ thuật | Ghi đè mỗi heartbeat | Nội bộ |
| `pending_wipe` | Bản rõ | Báo dashboard đang chờ máy xác nhận lệnh xóa đệm (F3.4) | Về `False` khi agent xác nhận | Phụ huynh |
| `created_at` | Bản rõ | Thời điểm ghép đôi | Chung của bảng | Phụ huynh |

Máy chủ không bao giờ nhận `MachineGuid` gốc. Khi ghép lại cùng một máy cho cùng trẻ (ví dụ cài lại agent), `device_service.enroll` đối chiếu `fingerprint` để thu hồi bản ghi cũ, tránh lặp thiết bị trên dashboard và ghi nhật ký `device.replaced`.

### 4.5. Bảng `access_tokens` (token ngắn hạn của thiết bị, F5.4)

Thời hạn lưu chung: 15 phút; bị xóa khi hết hạn (`purge_expired`, `issue_tokens`) hoặc khi thu hồi thiết bị.

| Trường | Dạng lưu | Mục đích | Thời hạn | Ai xem |
| --- | --- | --- | --- | --- |
| `token_hash` | SHA-256 | Khóa chính, xác thực `Authorization: Bearer` của agent | 15 phút | Nội bộ |
| `device_id` | Bản rõ | Xác định thiết bị sở hữu token | 15 phút | Nội bộ |
| `expires_at` | Bản rõ | Thời điểm hết hạn token | 15 phút | Nội bộ |

### 4.6. Bảng `consents` (bằng chứng đồng ý của cha mẹ, P1)

Thời hạn lưu chung: giữ đến khi xóa hồ sơ trẻ (mục 8.2); không bị tác vụ 90 ngày hay "Xóa toàn bộ dữ liệu" xóa.

| Trường | Dạng lưu | Mục đích | Thời hạn | Ai xem |
| --- | --- | --- | --- | --- |
| `id` | Bản rõ | Khóa chính; `pairing_codes.consent_id` bắt buộc tham chiếu tới cột này | Chung của bảng | Nội bộ |
| `parent_id` | Bản rõ | Phụ huynh đã xác nhận đồng ý | Chung của bảng | Nội bộ |
| `child_id` | Bản rõ | Trẻ được áp dụng | Chung của bảng | Nội bộ |
| `consent_version` | Bản rõ | Phiên bản văn bản đồng ý (hiện là `2026.1`); đổi phiên bản phải đồng ý lại | Chung của bảng | Nội bộ |
| `text_sha256` | SHA-256 | Băm toàn văn nội dung đã hiển thị (`device_service.CONSENT_TEXT`) | Chung của bảng | Nội bộ |
| `ip` | Bản rõ | Địa chỉ IP tại thời điểm xác nhận đồng ý (P1) | Chung của bảng | Nội bộ |
| `created_at` | Bản rõ | Thời điểm xác nhận đồng ý | Chung của bảng | Nội bộ |

Phụ huynh theo dõi lại việc xác nhận qua dòng `consent.given` trong `audit_log` (lưu 90 ngày).

### 4.7. Bảng `pairing_codes` (mã ghép đôi, P1)

Thời hạn lưu chung: mã có hiệu lực 10 phút; bản ghi bị xóa 1 ngày sau khi hết hạn (`purge_expired`).

| Trường | Dạng lưu | Mục đích | Thời hạn | Ai xem |
| --- | --- | --- | --- | --- |
| `id` | Bản rõ | Khóa chính | 1 ngày sau hết hạn | Nội bộ |
| `code_hash` | SHA-256 | Xác thực mã ghép đôi 8 ký tự | 1 ngày sau hết hạn | Phụ huynh (mã rõ, một lần) |
| `parent_id` | Bản rõ | Xác định phụ huynh tạo mã | 1 ngày sau hết hạn | Nội bộ |
| `child_id` | Bản rõ | Xác định hồ sơ trẻ được ghép | 1 ngày sau hết hạn | Nội bộ |
| `consent_id` | Bản rõ | Bắt buộc gắn với một bản ghi trong `consents` | 1 ngày sau hết hạn | Nội bộ |
| `uninstall_verifier` | Argon2id | Bản băm mật khẩu phụ huynh gửi xuống agent để gỡ cài đặt ngoại tuyến (F4.5) | 1 ngày sau hết hạn | Nội bộ, agent |
| `expires_at` | Bản rõ | Hạn 10 phút của mã | 1 ngày sau hết hạn | Nội bộ |
| `used_at` | Bản rõ | Đánh dấu đã sử dụng, ngăn dùng lại mã | 1 ngày sau hết hạn | Nội bộ |

### 4.8. Bảng `policies` (các phiên bản chính sách đã ký, F4.3)

Thời hạn lưu chung: giữ đến khi xóa hồ sơ trẻ (mục 8.2); không bị tác vụ 90 ngày hay "Xóa toàn bộ dữ liệu" xóa.

| Trường | Dạng lưu | Mục đích | Thời hạn | Ai xem |
| --- | --- | --- | --- | --- |
| `id` | Bản rõ | Khóa chính, tham chiếu bởi `events.policy_id` | Chung của bảng | Nội bộ |
| `child_id` | Bản rõ | Trẻ áp dụng chính sách | Chung của bảng | Nội bộ |
| `version` | Bản rõ | Số phiên bản tăng dần để agent từ chối bản cũ | Chung của bảng | Phụ huynh, agent |
| `body_json` | Bản rõ | Nội dung luật (quota, lịch, ứng dụng, web, `web.path_block`, `rule_owner`, NT6, phân loại); lưu bản rõ để kiểm chữ ký | Chung của bảng | Phụ huynh, trẻ (bản tóm tắt), agent |
| `signature` | Bản rõ | Chữ ký Ed25519 xác minh toàn vẹn gói chính sách | Chung của bảng | Agent |
| `created_at` | Bản rõ | Thời điểm phát hành phiên bản | Chung của bảng | Nội bộ |
| `created_by` | Bản rõ | Phụ huynh phát hành phiên bản | Chung của bảng | Nội bộ |

### 4.9. Bảng `events` (sự kiện sử dụng, F3.1, NT2)

Thời hạn lưu chung: 90 ngày; bị xóa khi "Xóa toàn bộ dữ liệu". Bảng gồm 7 cột dữ liệu và 2 cột kỹ thuật (`id`, `idem_key`).

| Trường | Dạng lưu | Mục đích | Thời hạn | Ai xem |
| --- | --- | --- | --- | --- |
| `id` | Bản rõ | Cột kỹ thuật: khóa chính (giải trình ở mục 5.1) | 90 ngày | Nội bộ |
| `idem_key` | Bản rõ | Cột kỹ thuật: UUID chống trùng khi gửi lại lô ngoại tuyến (mục 5.1) | 90 ngày | Nội bộ |
| `ts` | Bản rõ | Dấu thời gian theo giờ tin cậy của agent | 90 ngày | Phụ huynh, trẻ (tổng hợp) |
| `device_id` | Bản rõ | Thiết bị phát sinh (máy chủ lấy từ token, agent không tự khai) | 90 ngày | Nội bộ |
| `child_id` | Bản rõ | Trẻ sở hữu sự kiện (máy chủ lấy từ thiết bị) | 90 ngày | Nội bộ |
| `type` | Bản rõ | Một trong 9 loại: `app_start`, `app_stop`, `domain_query`, `blocked_app`, `blocked_domain`, `quota_warning`, `locked`, `unlock_request`, `override_granted` | 90 ngày | Phụ huynh, trẻ (tổng hợp) |
| `subject` | Bản rõ | Tên ứng dụng hoặc tên miền cấp hai (từ chối URL chứa `/ \ ? :// # @`) | 90 ngày | Phụ huynh, trẻ (top 10, số lần chặn) |
| `duration_sec` | Bản rõ | Thời lượng tính bằng giây (`app_stop` ghi khi tắt hoặc mỗi 10 phút; `domain_query` gộp 300 giây/miền) | 90 ngày | Phụ huynh, trẻ (tổng hợp) |
| `policy_id` | Bản rõ | Phiên bản chính sách đang áp dụng khi phát sinh sự kiện (NT4) | 90 ngày | Nội bộ |

Dashboard và trang của trẻ chỉ hiển thị số liệu tổng hợp (`report_service.build_report`), không liệt kê từng dòng sự kiện thô. Bảng xếp hạng cùng loại bỏ các tiến trình và tên miền chạy nền của Windows, trình duyệt (`background_noise.py`).

### 4.10. Bảng `daily_usage` (tổng thời gian dùng máy theo ngày, F3.2)

Thời hạn lưu chung: 90 ngày (theo `day`); bị xóa khi "Xóa toàn bộ dữ liệu".

| Trường | Dạng lưu | Mục đích | Thời hạn | Ai xem |
| --- | --- | --- | --- | --- |
| `id` | Bản rõ | Khóa chính | 90 ngày | Nội bộ |
| `child_id` | Bản rõ | Trẻ sở hữu bản ghi | 90 ngày | Nội bộ |
| `device_id` | Bản rõ | Thiết bị báo cáo (mỗi máy một dòng mỗi ngày) | 90 ngày | Nội bộ |
| `day` | Bản rõ | Ngày `YYYY-MM-DD` theo giờ tin cậy của agent | 90 ngày | Phụ huynh, trẻ |
| `used_sec` | Bản rõ | Tổng giây dùng máy thật trong ngày (lấy giá trị lớn nhất từ heartbeat) | 90 ngày | Phụ huynh, trẻ (biểu đồ) |
| `updated_at` | Bản rõ | Thời điểm cập nhật gần nhất | 90 ngày | Nội bộ |

### 4.11. Bảng `commands` (lệnh điều khiển thiết bị, P3)

Thời hạn lưu chung: 90 ngày; các lệnh cũ của trẻ bị xóa khi "Xóa toàn bộ dữ liệu".

| Trường | Dạng lưu | Mục đích | Thời hạn | Ai xem |
| --- | --- | --- | --- | --- |
| `id` | Bản rõ | Khóa chính; agent dùng để khử trùng lệnh đến qua cả WS và heartbeat | 90 ngày | Nội bộ, agent |
| `device_id` | Bản rõ | Thiết bị nhận lệnh | 90 ngày | Nội bộ |
| `type` | Bản rõ | Loại lệnh: `lock`, `unlock`, `add_time`, `wipe` hoặc `request_update` (`policy_update` đẩy thẳng qua WS, không lưu bảng này) | 90 ngày | Agent |
| `payload_json` | Bản rõ | Tham số lệnh: số phút, tên người ra lệnh (`by`), `delay_sec`, `scope` (`day` hoặc `keep`), phản hồi yêu cầu | 90 ngày | Agent; trẻ thấy lời nhắn qua Tray |
| `status` | Bản rõ | Trạng thái `pending`, `acked` hoặc `expired` (lệnh cộng giờ/mở khóa qua ngày chưa kịp nhận) | 90 ngày | Phụ huynh |
| `created_at` | Bản rõ | Thời điểm tạo lệnh | 90 ngày | Nội bộ |
| `acked_at` | Bản rõ | Thời điểm agent xác nhận đã thực thi | 90 ngày | Phụ huynh |

### 4.12. Bảng `child_requests` (yêu cầu của trẻ, NT3)

Thời hạn lưu chung: 90 ngày; bị xóa khi "Xóa toàn bộ dữ liệu".

| Trường | Dạng lưu | Mục đích | Thời hạn | Ai xem |
| --- | --- | --- | --- | --- |
| `id` | Bản rõ | Khóa chính | 90 ngày | Nội bộ |
| `child_id` | Bản rõ | Trẻ gửi yêu cầu | 90 ngày | Nội bộ |
| `device_id` | Bản rõ | Thiết bị gửi yêu cầu để cộng giờ đúng máy (đặt rỗng nếu thiết bị bị xóa) | 90 ngày | Nội bộ |
| `kind` | Bản rõ | Loại yêu cầu: `more_time` (xin thêm giờ) hoặc `wrong_block` (báo chặn nhầm) | 90 ngày | Phụ huynh, trẻ |
| `minutes` | Bản rõ | Số phút xin thêm (15 hoặc 30) | 90 ngày | Phụ huynh, trẻ |
| `subject` | Bản rõ | Tên ứng dụng hoặc tên miền cấp hai báo chặn nhầm (từ chối URL) | 90 ngày | Phụ huynh, trẻ |
| `reason` | Bản rõ | Lý do trẻ chọn hoặc tự nhập (tối đa 200 ký tự) | 90 ngày | Phụ huynh, trẻ |
| `status` | Bản rõ | Trạng thái `pending`, `approved` hoặc `rejected` | 90 ngày | Phụ huynh, trẻ |
| `response_message` | Bản rõ | Lời nhắn bắt buộc của phụ huynh khi trả lời (NT3) | 90 ngày | Phụ huynh, trẻ |
| `created_at` | Bản rõ | Thời điểm trẻ gửi yêu cầu | 90 ngày | Phụ huynh, trẻ |
| `responded_at` | Bản rõ | Thời điểm phụ huynh phản hồi | 90 ngày | Phụ huynh, trẻ |

### 4.13. Bảng `tasks` (nhiệm vụ thưởng giờ, F1.7)

Thời hạn lưu chung: 90 ngày (theo `created_at`); bị xóa khi "Xóa toàn bộ dữ liệu".

| Trường | Dạng lưu | Mục đích | Thời hạn | Ai xem |
| --- | --- | --- | --- | --- |
| `id` | Bản rõ | Khóa chính | 90 ngày | Nội bộ |
| `child_id` | Bản rõ | Trẻ được giao nhiệm vụ | 90 ngày | Nội bộ |
| `title` | Bản rõ | Tên nhiệm vụ do phụ huynh đặt (ví dụ "Đọc sách 20 phút") | 90 ngày | Phụ huynh, trẻ |
| `reward_minutes` | Bản rõ | Số phút thưởng khi hoàn thành | 90 ngày | Phụ huynh, trẻ |
| `status` | Bản rõ | Trạng thái `assigned`, `reported`, `approved` hoặc `rejected` | 90 ngày | Phụ huynh, trẻ |
| `created_at` | Bản rõ | Thời điểm giao nhiệm vụ | 90 ngày | Phụ huynh |
| `reported_at` | Bản rõ | Thời điểm trẻ báo đã xong | 90 ngày | Phụ huynh |
| `decided_at` | Bản rõ | Thời điểm phụ huynh duyệt hoặc từ chối | 90 ngày | Phụ huynh |

### 4.14. Bảng `child_login_codes` (mã mở trang của em, mục 10)

Thời hạn lưu chung: mã có hạn 2 phút; dòng bị xóa khi hết hạn (`purge_expired`).

| Trường | Dạng lưu | Mục đích | Thời hạn | Ai xem |
| --- | --- | --- | --- | --- |
| `id` | Bản rõ | Khóa chính | 2 phút | Nội bộ |
| `code_hash` | SHA-256 | Đổi mã lấy phiên `child-view` 2 giờ; mã rõ nằm sau dấu `#` trong URL để không vào log | 2 phút | Agent (mã rõ, một lần) |
| `child_id` | Bản rõ | Gắn phiên mở ra với đúng hồ sơ trẻ | 2 phút | Nội bộ |
| `expires_at` | Bản rõ | Hạn 2 phút | 2 phút | Nội bộ |
| `used` | Bản rõ | Bảo đảm mã chỉ dùng một lần | 2 phút | Nội bộ |

### 4.15. Bảng `audit_log` (nhật ký kiểm toán chỉ ghi thêm, F4.4, NT5)

Thời hạn lưu chung: 90 ngày. "Xóa toàn bộ dữ liệu" giữ nguyên nhật ký; xóa hẳn hồ sơ trẻ xóa các dòng gắn với trẻ đó theo khóa ngoại `CASCADE`.

| Trường | Dạng lưu | Mục đích | Thời hạn | Ai xem |
| --- | --- | --- | --- | --- |
| `id` | Bản rõ | Khóa chính thể hiện thứ tự ghi | 90 ngày | Nội bộ |
| `ts` | Bản rõ | Thời điểm phát sinh hành động | 90 ngày | Phụ huynh, trẻ |
| `parent_id` | Bản rõ | Lọc quyền xem theo phụ huynh | 90 ngày | Nội bộ |
| `child_id` | Bản rõ | Gắn bản ghi với trẻ để hiển thị lịch sử thay đổi luật | 90 ngày | Nội bộ |
| `actor_type` | Bản rõ | Loại tác nhân: `parent`, `device`, `system` hoặc `child` | 90 ngày | Phụ huynh, trẻ (diễn đạt lại) |
| `actor_id` | Bản rõ | Mã tài khoản, mã thiết bị hoặc `auth` | 90 ngày | Phụ huynh |
| `ip` | Bản rõ | Địa chỉ IP thực hiện hành động (F4.4) | 90 ngày | Phụ huynh (ẩn với trẻ) |
| `action` | Bản rõ | Mã hành động (`policy.quota`, `command.lock`, `consent.given`, `login.failed`, `incident.*`, `device.replaced`, `data.wipe`, `child.deleted`...) | 90 ngày | Phụ huynh, trẻ (trừ `login.*`) |
| `target` | Bản rõ | Đối tượng tác động (ví dụ `child:3`, `policy:quota`) | 90 ngày | Phụ huynh |
| `old_value` | Bản rõ | Giá trị trước khi thay đổi | 90 ngày | Phụ huynh, trẻ (diễn đạt lại) |
| `new_value` | Bản rõ | Giá trị mới hoặc mô tả sự cố ngắn (tối đa 500 ký tự, kiểu số hoặc chuỗi) | 90 ngày | Phụ huynh, trẻ (diễn đạt lại) |

Nhật ký kiểm toán chỉ hỗ trợ đọc, không có API sửa hoặc xóa. Khi phụ huynh chạy "Xóa toàn bộ dữ liệu", nhật ký được giữ nguyên vì chỉ ghi hành động quản trị (không chứa dữ liệu sử dụng của trẻ) và bổ sung một dòng `data.wipe` để trẻ biết. Khi xóa hẳn hồ sơ trẻ, các dòng gắn `child_id` bị xóa cascade và chỉ còn lại một dòng `child.deleted` ở mức phụ huynh (không chứa tên trẻ).

### 4.16. Thời hạn gắn với vòng đời hồ sơ và tài khoản

Khi phụ huynh xóa hồ sơ trẻ (mục 8.2), SQLite bật `PRAGMA foreign_keys=ON` (`server/app/db.py`) nên mọi dữ liệu liên quan trong `children`, `devices`, `consents`, `policies` và các bảng con bị xóa theo `ON DELETE CASCADE`. Do hệ thống chưa có chức năng xóa tài khoản phụ huynh trên giao diện, bản ghi trong `parents` và nhật ký mức phụ huynh (như `login.*`, `child.deleted` trong 90 ngày) được giữ tới khi người vận hành xóa thủ công (mục 13).

## 5. Giải trình các cột kỹ thuật và bảng bổ sung

### 5.1. Cột `events.id` và `events.idem_key`

Yêu cầu F3.1 quy định bảng sự kiện gồm 7 trường dữ liệu: `ts`, `device_id`, `child_id`, `type`, `subject`, `duration_sec`, `policy_id`. Bảng `events` bổ sung hai cột kỹ thuật không mang thông tin về trẻ:

- `id`: khóa chính số nguyên tự tăng cần cho ORM (SQLAlchemy) và xóa theo lô trong tác vụ dọn dữ liệu 90 ngày hoặc lệnh xóa toàn bộ.
- `idem_key`: chuỗi UUID ngẫu nhiên (`uuid.uuid4()` sinh tại `agent/ogk_agent/core/events.py`) gắn ràng buộc `unique` để khử trùng khi agent gửi lại cùng một lô sự kiện lúc mạng chập chờn (P4, `event_service.ingest_events`). Chuỗi này không suy ra được thời điểm, thiết bị hay nội dung truy cập.

### 5.2. Bảng bổ sung `daily_usage`

Biểu đồ thời lượng ngày và tuần (F3.2) cần tổng thời gian trẻ thực sự thao tác trên máy, không tính lúc khóa phiên hoặc nhàn rỗi quá 5 phút (F1.3). Giá trị này không cộng trực tiếp từ `events` được vì nhiều ứng dụng chạy đồng thời sẽ làm tổng `app_stop` lớn hơn thời gian thật, còn tiến trình chạy nền vẫn sinh sự kiện. Vì agent đã tính chính xác bộ đếm ngày để áp hạn mức, gửi kèm con số này trong heartbeat là cách hợp lý nhất. Mỗi dòng trong `daily_usage` chỉ chứa mã trẻ, mã máy, ngày và tổng số giây (không có tên ứng dụng hay tên miền), áp dụng cùng thời hạn 90 ngày và bị xóa khi chạy lệnh xóa toàn bộ.

## 6. Dữ liệu lưu trên máy tính của trẻ (OGK-Agent)

Ở chế độ service, dữ liệu lưu tại `C:\ProgramData\OGK` với ACL chỉ cấp quyền đọc và ghi cho SYSTEM và Administrators; tài khoản Users (gồm tài khoản của trẻ) không có quyền truy cập, ngoại trừ thư mục con `C:\ProgramData\OGK\ipc` chỉ chứa `tray_token` được cấp quyền chỉ đọc để Tray giao tiếp cục bộ (`install_agent_service.bat` bước 2). Kiểm tra trên máy ảo ngày 23/12/2026 xác nhận tài khoản chuẩn `be-thu` bị Windows từ chối khi đọc `token.bin`, `agent.db` hoặc ghi vào thư mục cài đặt (`tests/results/m3_vuot_rao.md`). Ở chế độ dev, dữ liệu nằm trong `.\.devdata` không thiết lập ACL. Toàn bộ thư mục dữ liệu bị xóa khi gỡ cài đặt hợp pháp (`uninstall_agent.bat` bước 6).

### 6.1. Cơ sở dữ liệu cục bộ `agent.db` (`agent/ogk_agent/storage/local_db.py`)

| Bảng / khóa | Nội dung và mục đích | Thời hạn lưu |
| --- | --- | --- |
| `event_queue` | Sự kiện 7 trường (kèm `idem_key`, không gồm `device_id` và `child_id`) đệm khi ngoại tuyến (P4) | Xóa ngay khi máy chủ xác nhận hoặc khi chạy lệnh xóa toàn bộ |
| `usage` | Số giây đã dùng theo ngày, theo nhóm ứng dụng và số giây thưởng để duy trì hạn mức khi ngoại tuyến (F1.1, F1.6) | Tối đa 14 ngày (`save_usage` tự dọn); xóa khi chạy lệnh xóa toàn bộ |
| `kv.device_id`, `kv.child_id` | Định danh thiết bị và hồ sơ trẻ để từ chối chính sách của trẻ khác | Đến khi gỡ cài đặt |
| `kv.policy_envelope` | Gói chính sách đã ký gần nhất dùng khi ngoại tuyến (P4, P5); kiểm chữ ký lại mỗi lần khởi động, nếu hỏng chuyển sang `fallback_paired_policy()` và ghi `policy_rejected` | Ghi đè mỗi phiên bản mới; giữ đến khi gỡ cài đặt |
| `kv.policy_pubkey` | Khóa công khai Ed25519 của máy chủ (không phải bí mật) để xác minh chữ ký (F4.3) | Đến khi gỡ cài đặt |
| `kv.uninstall_verifier` | Bản băm Argon2id của mật khẩu phụ huynh tại lúc ghép đôi để xác minh gỡ ngoại tuyến (F4.5) | Đến khi gỡ cài đặt |
| `kv.last_sync_ts` | Thời điểm đồng bộ gần nhất để tính số ngày ngoại tuyến cho P5 (mặc định 7 ngày) | Ghi đè |
| `kv.last_trusted_ts` | Mốc giờ tin cậy gần nhất chống chỉnh lùi đồng hồ qua lần khởi động lại (F1.5) | Ghi đè mỗi 10 giây |
| `kv.pending_incidents` | Tối đa 50 sự cố chờ báo (`clock_tamper`, `policy_rejected`, `policy_expired`, `tray_missing`, `agent_self_stop`, `admin_user_warning`, `uninstall`) | Xóa sau khi gửi kèm heartbeat |
| `kv.pending_requests` | Tối đa 20 yêu cầu chưa gửi được của trẻ khi mất mạng (NT3) | Xóa sau khi gửi hoặc khi chạy lệnh xóa toàn bộ |
| `kv.requests_cache` | 20 yêu cầu gần nhất cùng phản hồi để Tray hiển thị khi ngoại tuyến | Ghi đè; xóa khi chạy lệnh xóa toàn bộ |
| `kv.processed_cmds` | 300 mã lệnh gần nhất đã thực thi để tránh lặp lệnh | Ghi đè (giữ 300 mục) |
| `kv.enforcer` | Trạng thái `manual_lock`, `lock_at`, `override_until` giữ qua khởi động lại | Ghi đè |
| `kv.uninstalled` | Cờ đánh dấu trong quá trình gỡ cài đặt | Xóa cùng thư mục dữ liệu ngay sau đó |

### 6.2. Các tệp khác trong thư mục dữ liệu

| Tệp | Nội dung và cơ chế bảo vệ | Thời hạn lưu |
| --- | --- | --- |
| `token.bin` | `device_id`, `child_id`, access/refresh token và hạn access token; mã hóa bằng DPAPI (`storage/secrets.py`, chế độ service dùng `CRYPTPROTECT_LOCAL_MACHINE`), từ chối lưu nếu thiếu pywin32 | Đến khi gỡ cài đặt (`ApiClient.forget_tokens`) |
| `ipc/tray_token` | Cổng và token ngẫu nhiên của API cục bộ trên `127.0.0.1` (`ipc/local_api.py`), nằm trong thư mục `ipc` chỉ đọc với Users | Sinh mới và ghi đè mỗi lần agent khởi động |
| `agent_config.json` | Địa chỉ máy chủ, pin SHA-256 SPKI, cổng DNS, DNS thượng nguồn và ngưỡng thời gian (`config.py`); không chứa bí mật hay dữ liệu trẻ | Đến khi gỡ cài đặt |
| `agent.log` (`.1` đến `.3`) | Nhật ký vận hành (khởi động, lỗi mạng, áp chính sách, cảnh báo); có thể ghi tên ứng dụng khi lỗi đóng tiến trình, không ghi URL hay phím gõ; bảo vệ bằng ACL | Xoay vòng 1 MB × 3 bản (tối đa khoảng 4 MB); không theo hạn 90 ngày, xóa khi gỡ cài đặt |
| `agent.pid`, `tray.pid` | Mã tiến trình ở chế độ dev dùng cho `stop_demo.bat` | Ghi đè |

Dữ liệu chỉ nằm trong RAM và không ghi xuống đĩa gồm bộ đệm DNS (`dns/proxy.py::DnsCache`), bảng ánh xạ IP vừa phân giải theo tên miền (`dns/connection_guard.py`, tối đa 2000 tên miền, dùng để ngắt trang đang mở khi vừa bị chặn và xóa khi tắt agent hoặc hủy ghép đôi), bộ đệm SHA-256 theo đường dẫn tệp (`apps/hashing.py`), danh sách 50 thông báo gần nhất gửi cho Tray (xóa khi nhận lệnh xóa toàn bộ) và bộ gộp `domain_query` theo chu kỳ 5 phút.

## 7. Thời hạn lưu và tác vụ tự xóa

- Dữ liệu sử dụng lưu tối đa 90 ngày: `events` (theo `ts`), `daily_usage` (theo `day`), `child_requests`, `tasks` (theo `created_at`), `commands` (theo `created_at`) và `audit_log` (theo `ts`).
- Các bí mật ngắn hạn được dọn trong cùng lượt: `sessions`, `access_tokens`, `child_login_codes` sau khi hết hạn và `pairing_codes` sau khi hết hạn 1 ngày.
- Tác vụ `server/app/jobs/retention.py::purge_expired` chạy một lần khi máy chủ khởi động và lặp lại mỗi 6 giờ (`retention_loop` trong `server/app/main.py::lifespan`); lỗi phát sinh được ghi log mà không làm dừng máy chủ.
- Trên máy của trẻ, bảng `usage` chỉ giữ tối đa 14 ngày và `event_queue` xóa ngay sau khi đồng bộ thành công.

## 8. Xóa dữ liệu (F3.4)

### 8.1. Quy trình "Xóa toàn bộ dữ liệu của con tôi"

1. Tại trang Cài đặt trên dashboard (`dashboard/src/pages/Settings.tsx::WipeCard`), phụ huynh gõ cụm `XOA DU LIEU` và nhập lại mật khẩu (`POST /api/v1/children/{id}/wipe`, `routers/parent.py::wipe`). Sai cụm xác nhận trả lỗi 400, sai mật khẩu trả 403 và tài khoản không sở hữu trả 404.
2. Máy chủ xóa các bản ghi liên quan trong `events`, `daily_usage`, `child_requests`, `tasks`, các `commands` cũ, xóa ảnh tải lên `children.avatar_image` (`avatar_service.remove_photo`) và đặt `devices.used_today_sec = 0` (`services/wipe_service.py::wipe_child_data`). Nhật ký kiểm toán giữ nguyên theo quy tắc chỉ ghi thêm (F4.4) và tự hết hạn sau 90 ngày.
3. Máy chủ ghi một dòng `data.wipe` gắn với trẻ (chỉ ghi số bản ghi đã xóa theo từng bảng) để trẻ thấy thông báo trên trang "Luật của em" (NT5).
4. Máy chủ bật cờ `pending_wipe` và gửi lệnh `wipe` xuống mọi máy của trẻ qua WebSocket (dự phòng qua heartbeat).
5. Agent xóa `event_queue`, `usage`, `kv.requests_cache`, `kv.pending_requests` (`storage/local_db.py::wipe_child_data`) cùng danh sách thông báo trong RAM (`runtime.py::handle_command`), hiển thị thông báo cho trẻ rồi xác nhận để tắt cờ `pending_wipe`.
6. Nếu máy của trẻ đang tắt, dashboard hiển thị "đang chờ thiết bị xác nhận" (`GET /children/{id}/wipe-status`) cho đến khi máy bật lại và hoàn tất xóa bộ đệm.
7. Hồ sơ trẻ, thiết bị, chính sách và bản ghi đồng ý được giữ lại để máy tiếp tục được bảo vệ sau khi xóa lịch sử sử dụng.

### 8.2. Xóa hẳn hồ sơ trẻ

1. Phụ huynh gửi yêu cầu `POST /api/v1/children/{id}/delete` (`routers/parent.py::delete_child`), bắt buộc nhập đúng tên hồ sơ trẻ và mật khẩu. Sai tên trả 400, sai mật khẩu trả 403, không có quyền sở hữu trả 404.
2. Máy chủ gửi lệnh xóa bộ đệm qua WebSocket tới các máy đang kết nối rồi thu hồi toàn bộ thiết bị của trẻ để vô hiệu hóa token.
3. Máy chủ xóa bản ghi trong `children`; khóa ngoại `ON DELETE CASCADE` xóa theo mọi dữ liệu gắn với trẻ gồm `devices`, `events`, `daily_usage`, `commands`, `child_requests`, `tasks`, `policies`, `consents`, `pairing_codes`, `child_login_codes`, các phiên `child-view` và các dòng `audit_log` của trẻ.
4. Hệ thống chỉ giữ lại một dòng `child.deleted` ở mức phụ huynh (`target = child:<id>`, không lưu tên trẻ) và tự xóa sau 90 ngày.

Nếu máy của trẻ đang tắt lúc xóa hồ sơ, bộ đệm cục bộ chưa xóa ngay trong lúc ngoại tuyến; khi máy bật lại và nhận mã `401` (thiết bị bị thu hồi) từ máy chủ đã ghim chứng chỉ, `runtime.on_revoked` tự động xóa token, chính sách lưu đệm, hàng đợi sự kiện chưa gửi rồi quay về trạng thái chưa ghép đôi (giữ riêng bộ đếm giờ hôm nay để tránh đặt lại hạn mức nếu ghép lại trong ngày). Chạy `uninstall_agent.bat` sẽ xóa sạch toàn bộ thư mục dữ liệu.

## 9. Ghi nhận sự đồng ý khi ghép đôi và khung pháp lý

Trẻ em là đối tượng được bảo vệ đặc biệt khi xử lý dữ liệu cá nhân. Khung pháp lý đối chiếu tại thời điểm tháng 12/2026 gồm:

1. Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 (thông qua ngày 26/06/2025, hiệu lực từ 01/01/2026): Điều 24 quy định người đại diện theo pháp luật thay mặt trẻ thực hiện quyền của chủ thể dữ liệu; việc công bố, tiết lộ thông tin về đời sống riêng tư, bí mật cá nhân của trẻ từ đủ 07 tuổi trở lên phải có sự đồng ý của cả trẻ và người đại diện theo pháp luật; phải ngừng xử lý khi rút lại sự đồng ý hoặc theo yêu cầu cơ quan có thẩm quyền.
2. Nghị định số 356/2025/NĐ-CP (ban hành ngày 31/12/2025): quy định chi tiết thi hành Luật 91/2025/QH15 và thay thế Nghị định 13/2023/NĐ-CP từ 01/01/2026.
3. Nghị định 13/2023/NĐ-CP (Điều 11 và Điều 20): văn bản được đề bài gốc viện dẫn, đã hết hiệu lực từ 01/01/2026, được nêu lại để làm rõ bối cảnh chuyển tiếp.

Cách hiện thực các yêu cầu về sự đồng ý trong OGK:

1. Đồng ý rõ ràng và tự nguyện: dashboard hiển thị toàn văn `consent_text` (`GET /api/v1/meta`) trước khi tạo mã ghép đôi; phụ huynh phải đánh dấu xác nhận (`consent_accepted`) và nhập lại mật khẩu (`routers/parent.py::create_pairing`), thiếu xác nhận trả lỗi 400.
2. Lưu bằng chứng đầy đủ: bảng `consents` lưu `parent_id`, `created_at`, `ip`, `consent_version` và `text_sha256` (mục 4.6), đồng thời ghi dòng `consent.given` trong nhật ký kiểm toán.
3. Gắn với mục đích cụ thể: văn bản đồng ý (`device_service.CONSENT_TEXT`) liệt kê rõ mục đích quản lý thời gian, lọc nội dung cùng danh mục dữ liệu có thu và không thu.
4. Đồng ý lại khi văn bản thay đổi: máy chủ từ chối yêu cầu tạo mã nếu `consent_version` gửi lên không khớp phiên bản hiện hành.
5. Không đồng ý thì không thu thập: `pairing_codes.consent_id` là bắt buộc nên không thể ghép đôi thiết bị nếu chưa có bản ghi đồng ý.
6. Quyền rút lại đồng ý và xóa dữ liệu: thực hiện qua gỡ thiết bị (`DELETE /devices/{id}`), gỡ cài đặt hợp pháp, xóa toàn bộ dữ liệu (mục 8.1) hoặc xóa hẳn hồ sơ trẻ cùng bản ghi đồng ý (mục 8.2).
7. Ý kiến của trẻ từ đủ 07 tuổi (Điều 24 Luật 91/2025/QH15): văn bản đồng ý có cam kết giải thích cho con biết về OGK trước khi cài, agent thông báo khi khởi động (NT1) và trẻ có trang "Ứng dụng này ghi nhận gì về em". Trong phạm vi đồ án hiện tại, phần mềm chưa ghi nhận riêng sự đồng ý của trẻ trên giao diện; nội dung này thuộc hướng phát triển.

## 10. Quyền của trẻ (NT5, minh bạch hai chiều)

1. Được thông báo về sự hiện diện của hệ thống: biểu tượng khay luôn hiện, thông báo mở lên mỗi lần khởi động, kèm trang "Ứng dụng này ghi nhận gì về em" (`dashboard/src/child/ChildApp.tsx::Privacy`) và tệp `docs/PRIVACY_CHO_EM.md`.
2. Xem cùng bộ báo cáo với phụ huynh: `routers/child.py::report` dùng chung hàm `report_service.build_report` với dashboard phụ huynh. Trẻ truy cập trang của mình qua mã đăng nhập dùng một lần, không cần mật khẩu (`child_login_codes`, mục 4.14).
3. Xem luật hiện hành và lịch sử thay đổi: `routers/child.py::child_audit` và `services/audit.py::friendly_text` diễn đạt thay đổi theo câu ngắn dễ hiểu (ví dụ "Thứ Năm 12/11, Mẹ đổi giờ chơi ngày thường từ 60 phút thành 90 phút, cuối tuần từ 90 phút thành 120 phút."), đồng thời ẩn địa chỉ IP và các bản ghi đăng nhập của phụ huynh.
4. Gửi yêu cầu và nhận phản hồi: trẻ gửi yêu cầu xin thêm giờ hoặc báo chặn nhầm từ Tray qua `ipc/local_api.py` lên `POST /device/requests`; phụ huynh bắt buộc kèm lời nhắn tối thiểu 1 ký tự (`RequestDecisionIn.message`), phản hồi chuyển về Tray qua lệnh `request_update`.
5. Được giải thích lý do chặn: `dns/matcher.py::Decision.reason` và `apps/app_controller.py::AppVerdict.reason` cung cấp lý do và tên người đặt luật qua trang giải thích cục bộ và cửa sổ Tray (NT4).
6. Bảo đảm kênh trợ giúp khẩn cấp: danh sách miễn chặn NT6 (`services/safelist.py`) được tra trước mọi luật chặn; màn hình khóa luôn hiển thị các số 111, 112, 113, 114 và 115.
7. Cô lập quyền xem theo phiên: trang của trẻ lấy `child_id` trực tiếp từ phiên `child-view`, không lấy từ tham số URL.

## 11. Không chia sẻ với bên thứ ba (C3)

- Dữ liệu chỉ truyền giữa máy trẻ và máy chủ OGK do gia đình hoặc phòng lab tự vận hành qua TLS 1.2 trở lên có ghim chứng chỉ.
- Dashboard không tải tài nguyên từ máy chủ ngoài: header CSP đặt `default-src 'self'` (`server/app/main.py`), phông chữ đóng gói sẵn trong `@fontsource` và `assets/fonts`, không nhúng công cụ phân tích hay gửi báo lỗi ra ngoài.
- Lưu lượng duy nhất đi ra Internet là truy vấn DNS (chỉ tên miền, không kèm định danh trẻ) mà agent chuyển tiếp lên DNS thượng nguồn cấu hình trong `agent_config.json` (mặc định `1.1.1.1`, `8.8.8.8`); phụ huynh có thể đổi sang DNS của nhà mạng hoặc router.
- Bảng phân loại tên miền và thư viện `tldextract` hoạt động ngoại tuyến, không tự tải dữ liệu từ Internet.

## 12. Biện pháp bảo vệ kỹ thuật

Chi tiết phân tích mối đe dọa nằm tại `docs/THREATMODEL.md`. Các lớp bảo vệ chính gồm:

- Mật khẩu băm bằng Argon2id, khóa tạm 15 phút sau 5 lần đăng nhập sai, hỗ trợ TOTP.
- Phiên lưu phía máy chủ kèm cookie `HttpOnly; Secure; SameSite=Lax` và mã CSRF cho mọi thao tác ghi.
- Trường nhạy cảm mã hóa AES-256-GCM; token và mã ngắn hạn lưu bản băm SHA-256.
- Gói chính sách ký số Ed25519; agent ghim mã băm SPKI của chứng chỉ máy chủ.
- Lọc quyền sở hữu ở tầng truy vấn (chống IDOR).
- Bảo vệ token thiết bị trên Windows bằng DPAPI và giới hạn truy cập thư mục dữ liệu bằng ACL.
- Nhật ký kiểm toán chỉ ghi thêm.

## 13. Giới hạn hiện tại

| Giới hạn | Tác động | Hướng xử lý đề xuất |
| --- | --- | --- |
| `devices.agent_version` và `policies.created_by` mới lưu trong CSDL, chưa hiển thị | Chưa khai thác trực tiếp trên dashboard | Hiển thị trong màn hình chi tiết thiết bị và lịch sử chính sách |
| Chưa có chức năng xóa tài khoản phụ huynh trên giao diện | Bản ghi `parents` và nhật ký mức phụ huynh cần xóa thủ công | Bổ sung API và giao diện xóa tài khoản (đã có khóa ngoại cascade) |
| `agent.log` xoay vòng 4 MB nhưng không theo hạn 90 ngày và không bị xóa bởi lệnh `wipe` | Tên ứng dụng có thể còn lưu trong tệp log cũ | Xóa `agent.log` khi nhận lệnh `wipe` hoặc ẩn tên ứng dụng khỏi log |
| Xóa hồ sơ trẻ khi máy đang tắt chưa xóa ngay bộ đệm cục bộ | Bộ đệm tồn tại đến khi máy kết nối lại (lúc nhận `401`, `runtime.on_revoked` tự xóa token, chính sách và hàng đợi rồi về trạng thái chưa ghép) | Chấp nhận trong thiết kế ngoại tuyến; hướng dẫn dùng `uninstall_agent.bat` nếu muốn xóa ngay |
| `uninstall_verifier` trên agent không tự cập nhật khi phụ huynh đổi mật khẩu | Gỡ cài đặt ngoại tuyến vẫn đối chiếu mật khẩu lúc ghép đôi | Đẩy bản băm mới xuống agent qua kênh đồng bộ khi đổi mật khẩu |
| Mọi tiến trình chạy dưới tài khoản trẻ đọc được `ipc/tray_token` | Dù các endpoint ghi đã giới hạn 10 lần/60 giây, tiến trình giả mạo vẫn có thể gửi nhịp `/tray/beat` đánh lừa F5.9 | Ký nhịp bằng khóa riêng hoặc để dịch vụ tự kiểm tiến trình Tray (xem `THREATMODEL.md`, T09 và T13) |
| Bảo vệ `agent.db` và `token.bin` phụ thuộc vào ACL của `C:\ProgramData\OGK` | Nếu tài khoản trẻ có quyền Admin hoặc ACL bị sửa, rủi ro T07 và T08 phát sinh | Duy trì tài khoản chuẩn cho trẻ; chuyển DPAPI sang phạm vi SYSTEM |
| Chưa ghi nhận riêng ý kiến của trẻ từ đủ 7 tuổi khi ghép đôi | Chưa đáp ứng đầy đủ bước lấy ý kiến trên giao diện theo Điều 24 Luật 91/2025/QH15 | Bổ sung bước xác nhận của trẻ gắn với bảng `consents` |

## 14. Đối chiếu với bộ kiểm thử tự động

| Hạng mục kiểm chứng | Bài kiểm thử |
| --- | --- |
| Lược đồ `events` đúng 7 cột dữ liệu, 9 loại; chống trùng và từ chối URL | `tests/unit/test_server_security.py::test_event_schema_has_exactly_seven_data_columns`, `test_event_ingest_idempotent_and_rejects_urls`; `tests/unit/test_filtering.py::test_event_recorder_minimal_schema_and_no_urls`; `tests/integration/test_04_07_offline_pin.py::test_4_offline_buffer_then_sync_without_duplicates` |
| Mã hóa AES-GCM, Argon2id, header bảo mật CSP và rà soát API giám sát | `tests/unit/test_server_security.py::test_encrypted_columns_not_plaintext_in_db`, `test_aes_gcm_roundtrip_and_tamper`, `test_argon2id_hash_and_verify`, `test_security_headers`; `tests/unit/test_forbidden.py::test_agent_and_server_have_no_surveillance_apis`, `test_dashboard_has_no_external_resources`, `test_no_secrets_committed` |
| Đồng ý trước khi ghép đôi và hạn dùng một lần của mã ghép đôi | `tests/unit/test_server_security.py::test_pairing_requires_consent`, `test_pairing_code_expiry_and_single_use` |
| Lưu trữ 90 ngày, xóa dữ liệu trên cả hai phía và xóa hồ sơ trẻ | `tests/unit/test_retention_audit.py::test_retention_purges_older_than_90_days`; `tests/integration/test_06_wipe_reports.py::test_6_wipe_server_and_agent`; `tests/integration/test_privacy_hardening.py::test_wipe_keeps_audit_and_clears_unsent_child_text`, `test_delete_child_profile_requires_name_and_password`; `tests/integration/test_device_revoked.py::test_removed_device_returns_to_unpaired_and_can_repair` |
| Minh bạch hai chiều, chống IDOR, nhật ký chỉ ghi thêm và vai trò `admin` | `tests/integration/test_06_wipe_reports.py::test_reports_shared_csv_pdf`; `tests/integration/test_05_idor.py::test_child_view_reads_only_own_data`, `test_parent_b_cannot_access_parent_a`; `tests/unit/test_retention_audit.py::test_audit_has_no_update_or_delete_api`, `test_policy_change_audited_with_old_new_and_friendly_text`; `tests/integration/test_p5_and_hardening.py::test_admin_role_overview_without_personal_data` |
| Chống lạm dụng (mất biểu tượng thì tự dừng), cách ly `ipc/tray_token` và giới hạn API cục bộ | `tests/unit/test_filtering.py::test_no_collection_without_tray_icon`; `tests/unit/test_agent_policy_tokens.py::test_tray_watchdog_relaunch_then_self_stop`; `tests/integration/test_privacy_hardening.py::test_tray_token_in_separate_ipc_folder`; `tests/unit/test_minh_realtime_ipc.py::test_local_api_rejects_bad_token_and_rate_limits_requests` |
| Chính sách dự phòng khi cache hỏng, ghép lại cùng máy, hạn refresh token 90 ngày, P5 và ảnh đại diện bỏ EXIF | `tests/integration/test_privacy_hardening.py::test_tampered_cache_falls_back_to_conservative_policy`, `test_repair_same_machine_revokes_old_device`; `tests/integration/test_p5_and_hardening.py::test_refresh_token_expires_after_90_days`, `test_p5_fail_closed_limited_keeps_rules_but_opens_education`, `test_p5_fail_open_disables_all_enforcement`; `tests/integration/test_avatar.py` |

---

## 15. Phụ lục: Phiên bản dành cho trẻ đọc ("OGK ghi nhận gì về em?")

*(Nội dung đồng bộ với tệp [`docs/PRIVACY_CHO_EM.md`](PRIVACY_CHO_EM.md) và trang "Ứng dụng này ghi nhận gì về em" trong giao diện của trẻ.)*

### Tổng quan

Trang này giải thích những gì OGK làm trên máy tính của em. OGK hỗ trợ bố mẹ và em cùng sắp xếp thời gian dùng máy tính hợp lý. OGK không chạy ẩn: biểu tượng con cú của OGK luôn hiện ở góc dưới màn hình. Nếu biểu tượng không hiển thị được, OGK sẽ ngừng ghi nhận và tự dừng.

### Những gì OGK có ghi

- Tên ứng dụng em mở, ví dụ Scratch hoặc Google Chrome.
- Tên chính của trang web em truy cập, ví dụ `olm.vn`.
- Thời lượng và thời điểm em dùng máy, ví dụ 30 phút vào buổi chiều.
- Các yêu cầu em gửi cho bố mẹ, như xin thêm giờ, báo trang bị chặn nhầm hoặc báo đã làm xong nhiệm vụ.

### Những gì OGK không ghi

- Tin nhắn của em.
- Những chữ em gõ trên bàn phím.
- Ảnh chụp màn hình máy tính.
- Địa chỉ cụ thể của từng trang bên trong một website.
- Bài làm, tài liệu và email của em.
- Nội dung em sao chép vào bộ nhớ tạm (copy).

### Thời gian lưu trữ và người được xem

- Dữ liệu sử dụng được lưu trong 90 ngày (khoảng 3 tháng), sau đó hệ thống tự động xóa.
- Bố mẹ có thể xóa toàn bộ dữ liệu bất cứ lúc nào. Khi đó phần lưu tạm trên máy của em cũng bị xóa và trang "Luật của em" sẽ hiện thông báo để em biết.
- Chỉ có bố mẹ và em xem được các thông tin này. OGK không gửi dữ liệu của em cho bất kỳ bên nào khác bên ngoài.

### Quyền của em

1. Xem cùng báo cáo với bố mẹ: bấm vào biểu tượng OGK để mở "Màn hình của em" và trang "Hôm nay em đã dùng gì".
2. Xin thêm giờ: khi cần thêm 15 hoặc 30 phút để làm nốt bài tập, em có thể gửi yêu cầu cho bố mẹ và nhận lời trả lời trực tiếp.
3. Báo chặn nhầm: nếu một trang học tập bị tạm khóa, em bấm "Em nghĩ trang này bị chặn nhầm" để bố mẹ xem xét và phản hồi.
4. Xem luật và lịch sử thay đổi: trang "Luật của em và ai đã đổi" cho biết hạn mức hiện tại và thời điểm bố mẹ chỉnh sửa luật.
5. Biết lý do khi bị tạm nghỉ: mỗi lần ứng dụng hoặc trang web bị chặn, OGK đều hiển thị lý do và tên người đặt luật.
6. Luôn liên hệ được trợ giúp khẩn cấp: trang Tổng đài Quốc gia bảo vệ trẻ em (`tongdai111.vn`) và các cổng học tập của trường luôn truy cập được. Ngay cả khi máy đang khóa, màn hình vẫn hiện rõ các số khẩn cấp: 111 (Bảo vệ trẻ em), 112 (Cứu nạn), 113 (Công an), 114 (Cứu hỏa) và 115 (Cấp cứu).

Khi có điều gì chưa rõ về thời gian dùng máy hay các trang bị chặn, em hãy trao đổi trực tiếp với bố mẹ nhé.
