# Chính sách quyền riêng tư của OGK (bản dành cho phụ huynh)

> **Phiên bản dành cho trẻ em đọc** (viết bằng ngôn ngữ học sinh tiểu học) được đặt tại [Phụ lục cuối tài liệu này](#15-phụ-lục-phiên-bản-dành-cho-trẻ-đọc-ogk-ghi-nhận-gì-về-em) và phát hành riêng ở tệp [`docs/PRIVACY_CHO_EM.md`](PRIVACY_CHO_EM.md) cũng như hiển thị trực tiếp trong trang *"Ứng dụng này ghi nhận gì về em"* của trẻ.

## 1. Tổng quan

OGK được xây dựng theo nguyên tắc "Công cụ đồng hành, không phải phần mềm theo dõi lén". Tài liệu này đáp ứng yêu cầu F3.5: mỗi trường dữ liệu OGK lưu đều được nêu mục đích, thời hạn lưu và đối tượng được xem.

Danh mục dữ liệu ở mục 4 được lập từ lược đồ thật trong `server/app/models/core.py`, gồm 15 bảng và 125 cột (đếm bằng `Base.metadata` của SQLAlchemy). Khi lược đồ thay đổi, tài liệu này phải được cập nhật trước khi nộp. Phiên bản văn bản đồng ý đang dùng trong mã là `consent_version = "2026.1"` (`server/app/config.py`).

Tóm tắt các cam kết chính:

- Dữ liệu được ghi nhận: tên ứng dụng (ví dụ `scratch.exe`), tên miền cấp hai (ví dụ `olm.vn`), thời lượng và thời điểm sử dụng; các yêu cầu do trẻ chủ động gửi (xin thêm giờ, báo chặn nhầm); các nhiệm vụ do phụ huynh giao.
- Dữ liệu không thu thập: tin nhắn, email, tài liệu, địa chỉ trang đầy đủ (URL), tiêu đề cửa sổ, phím gõ, ảnh màn hình, nội dung clipboard (mục 3).
- Thời hạn lưu: dữ liệu sử dụng được lưu 90 ngày, sau đó tác vụ nền tự xóa; tác vụ chạy khi máy chủ khởi động và lặp lại mỗi 6 giờ (mục 7).
- Đối tượng được xem: phụ huynh sở hữu tài khoản và chính trẻ, vì trẻ xem cùng bộ báo cáo với phụ huynh (NT5). Không ai khác xem được qua giao diện.
- Chia sẻ với bên thứ ba: không có. OGK không dùng analytics, CDN, phông chữ tải từ mạng hay dịch vụ báo lỗi từ xa (C3).
- Quyền xóa: chức năng "Xóa toàn bộ dữ liệu của con tôi" xóa đồng thời trên máy chủ và trong bộ nhớ đệm của máy trẻ (mục 8.1); phụ huynh cũng có thể xóa hẳn hồ sơ trẻ cùng mọi dữ liệu liên quan (mục 8.2).
- Minh bạch với trẻ: biểu tượng OGK luôn hiện ở khay hệ thống; nếu không hiển thị được biểu tượng, OGK ngừng thu thập và tự dừng (F5.9).

### 1.1. Bảng dữ liệu, mục đích, thời hạn và người xem

Bảng dưới đây gồm đủ 125 trường của 15 bảng trên máy chủ; các trường cùng mục đích được gộp một dòng. Giải thích chi tiết từng trường ở mục 4. "Nội bộ" nghĩa là chỉ mã máy chủ dùng, không hiện trên giao diện nào. "Agent" là phần mềm OGK trên máy của trẻ.

| Bảng | Trường dữ liệu | Mục đích | Thời hạn lưu | Ai xem được |
| --- | --- | --- | --- | --- |
| `parents` | `id`, `role` | Liên kết đúng phụ huynh, phân quyền | Đến khi xóa tài khoản | Nội bộ |
|  | `email` | Tên đăng nhập | Đến khi xóa tài khoản | Phụ huynh |
|  | `display_name` | Cho trẻ biết ai đặt luật | Đến khi xóa tài khoản | Phụ huynh, trẻ, agent |
|  | `password_hash` | Xác thực đăng nhập và thao tác nhạy cảm (Argon2id) | Đến khi xóa tài khoản | Nội bộ |
|  | `totp_secret` | Xác thực hai yếu tố (AES-GCM) | Đến khi tắt TOTP | Phụ huynh, một lần khi bật |
|  | `totp_enabled` | Có hỏi mã 6 số hay không | Đến khi xóa tài khoản | Phụ huynh |
|  | `failed_logins`, `locked_until` | Khóa tạm 15 phút sau 5 lần sai | Đến khi đăng nhập đúng | Nội bộ |
|  | `pause_until` | Hạn của "Tạm nghỉ của phụ huynh", tối đa 2 giờ | Ghi đè mỗi lần bật, tắt | Phụ huynh, trẻ, agent |
|  | `created_at` | Ngày tạo tài khoản | Đến khi xóa tài khoản | Nội bộ |
| `sessions` | `id`, `token_hash`, `role`, `parent_id`, `child_id` | Nhận ra phiên và đúng chủ của phiên (SHA-256) | 12 giờ; phiên của trẻ 2 giờ | Nội bộ |
|  | `csrf_token` | Chống giả mạo yêu cầu (CSRF) | Theo phiên | Trình duyệt của người dùng |
|  | `created_at`, `expires_at`, `revoked` | Hết hạn và hủy phiên phía máy chủ | Theo phiên | Nội bộ |
| `children` | `id`, `parent_id`, `created_at` | Liên kết hồ sơ với đúng phụ huynh | Đến khi xóa hồ sơ trẻ | Nội bộ |
|  | `display_name` | Phân biệt các con (AES-GCM) | Đến khi xóa hồ sơ trẻ | Phụ huynh, trẻ |
|  | `birth_year` | Gợi ý mức lọc theo tuổi, không bắt buộc | Đến khi xóa hồ sơ trẻ | Phụ huynh |
|  | `avatar` | Tên hình đại diện | Đến khi xóa hồ sơ trẻ | Phụ huynh, trẻ |
|  | `avatar_image` | Ảnh đại diện tự tải lên, không bắt buộc (AES-GCM) | Đến khi đổi hình, xóa dữ liệu hoặc xóa hồ sơ | Phụ huynh, trẻ |
| `devices` | `id` | Định danh thiết bị, gắn token đúng máy | Đến khi xóa hồ sơ trẻ | Nội bộ, agent |
|  | `child_id`, `parent_id`, `revoked` | Máy thuộc trẻ nào, đã thu hồi chưa | Đến khi xóa hồ sơ trẻ | Nội bộ |
|  | `name`, `created_at` | Phân biệt các máy, ngày ghép đôi | Đến khi xóa hồ sơ trẻ | Phụ huynh |
|  | `fingerprint` | Nhận ra máy được ghép lại (đã băm, AES-GCM) | Đến khi xóa hồ sơ trẻ | Nội bộ |
|  | `refresh_token_hash`, `refresh_expires_at` | Cấp lại token cho thiết bị (SHA-256) | 90 ngày hoặc đến khi thu hồi | Nội bộ |
|  | `last_seen`, `policy_version_ack`, `state` | Máy có trực tuyến, đã nhận luật mới chưa | Ghi đè mỗi 60 giây | Phụ huynh |
|  | `used_today_sec`, `remaining_sec` | Số giây đã dùng và còn lại hôm nay | Ghi đè mỗi 60 giây | Phụ huynh |
|  | `agent_version` | Hỗ trợ kỹ thuật | Ghi đè mỗi 60 giây | Nội bộ |
|  | `pending_wipe` | Đang chờ máy trẻ xác nhận đã xóa dữ liệu | Đến khi máy xác nhận | Phụ huynh |
| `access_tokens` | `token_hash`, `device_id`, `expires_at` | Xác thực yêu cầu của agent (SHA-256) | 15 phút | Nội bộ |
| `consents` | `id`, `parent_id`, `child_id`, `consent_version`, `text_sha256`, `ip`, `created_at` | Bằng chứng đồng ý: ai, cho trẻ nào, văn bản nào, từ đâu, lúc nào | Đến khi xóa hồ sơ trẻ | Nội bộ; phụ huynh xem qua nhật ký |
| `pairing_codes` | `code_hash` | Đổi mã 8 ký tự lấy thiết bị (SHA-256) | Mã 10 phút, dòng xóa sau 1 ngày | Phụ huynh (mã rõ, một lần) |
|  | `id`, `parent_id`, `child_id`, `consent_id`, `expires_at`, `used_at` | Ghép đúng gia đình, có đồng ý, dùng một lần | Như trên | Nội bộ |
|  | `uninstall_verifier` | Kiểm mật khẩu gỡ cài đặt khi ngoại tuyến (Argon2id) | Như trên | Nội bộ, agent |
| `policies` | `id`, `child_id`, `created_at`, `created_by` | Luật của trẻ nào, ai phát hành | Đến khi xóa hồ sơ trẻ | Nội bộ |
|  | `version`, `signature` | Chống luật cũ, luật bị sửa (Ed25519) | Đến khi xóa hồ sơ trẻ | Phụ huynh (số phiên bản), agent |
|  | `body_json` | Nội dung luật | Đến khi xóa hồ sơ trẻ | Phụ huynh, trẻ (bản tóm tắt), agent |
| `events` | `id`, `idem_key` | Cột kỹ thuật: khóa chính, chống đếm trùng (mục 5.1) | 90 ngày | Nội bộ |
|  | `ts`, `type`, `duration_sec` | Vẽ biểu đồ sử dụng: lúc nào, việc gì, bao lâu | 90 ngày | Phụ huynh, trẻ (tổng hợp) |
|  | `subject` | Tên ứng dụng hoặc tên miền cấp hai, không có URL | 90 ngày | Phụ huynh, trẻ (top 10) |
|  | `device_id`, `child_id`, `policy_id` | Từ máy nào, của trẻ nào, theo luật nào | 90 ngày | Nội bộ |
| `daily_usage` | `day`, `used_sec` | Tổng thời gian dùng máy mỗi ngày | 90 ngày | Phụ huynh, trẻ |
|  | `id`, `child_id`, `device_id`, `updated_at` | Liên kết và thời điểm cập nhật | 90 ngày | Nội bộ |
| `commands` | `id`, `type`, `payload_json` | Lệnh khóa, mở, cộng giờ và lời nhắn | 90 ngày | Agent; trẻ thấy lời nhắn |
|  | `device_id`, `created_at` | Gửi cho máy nào, lúc nào | 90 ngày | Nội bộ |
|  | `status`, `acked_at` | Máy đã nhận lệnh chưa | 90 ngày | Phụ huynh |
| `child_requests` | `id`, `child_id`, `device_id` | Yêu cầu của trẻ nào, từ máy nào | 90 ngày | Nội bộ |
|  | `kind`, `minutes`, `subject`, `reason`, `status`, `created_at` | Trẻ xin thêm giờ hoặc báo chặn nhầm | 90 ngày | Phụ huynh, trẻ |
|  | `response_message`, `responded_at` | Phụ huynh trả lời | 90 ngày | Phụ huynh, trẻ |
| `tasks` | `id`, `child_id` | Nhiệm vụ của trẻ nào | 90 ngày | Nội bộ |
|  | `title`, `reward_minutes`, `status` | Nhiệm vụ và số phút thưởng | 90 ngày | Phụ huynh, trẻ |
|  | `created_at`, `reported_at`, `decided_at` | Lúc giao, báo xong, duyệt | 90 ngày | Phụ huynh |
| `child_login_codes` | `code_hash` | Mở trang của em không cần mật khẩu (SHA-256) | 2 phút | Agent (mã rõ, một lần) |
|  | `id`, `child_id`, `expires_at`, `used` | Đúng trẻ, dùng một lần | 2 phút | Nội bộ |
| `audit_log` | `id`, `parent_id`, `child_id` | Lọc quyền xem nhật ký | 90 ngày | Nội bộ |
|  | `ts`, `actor_type`, `action`, `old_value`, `new_value` | Ai đổi gì, lúc nào, từ giá trị nào sang giá trị nào | 90 ngày | Phụ huynh, trẻ |
|  | `actor_id`, `ip`, `target` | Truy vết: tài khoản, địa chỉ IP, đối tượng | 90 ngày | Phụ huynh |

Dữ liệu nằm trên máy tính của trẻ (chi tiết ở mục 6):

| Dữ liệu | Mục đích | Thời hạn lưu | Ai xem được |
| --- | --- | --- | --- |
| `event_queue` | Sự kiện chờ gửi khi mất mạng | Đến khi máy chủ nhận | Agent |
| `usage` | Đếm giờ và ngân sách nhóm khi ngoại tuyến | 14 ngày | Agent; trẻ xem qua Tray |
| `kv.device_id`, `kv.child_id`, `kv.policy_envelope`, `kv.policy_pubkey`, `kv.uninstall_verifier` | Áp đúng luật của đúng trẻ, gỡ cài đặt khi ngoại tuyến | Đến khi gỡ cài đặt | Agent |
| `kv.pending_requests`, `kv.requests_cache` | Yêu cầu của trẻ và phản hồi gần nhất | Đến khi gửi được, hoặc ghi đè | Trẻ (qua Tray) |
| `kv.pending_incidents` | Sự cố chờ báo cho phụ huynh | Đến khi gửi được | Agent; phụ huynh xem qua nhật ký |
| `kv.last_sync_ts`, `kv.last_trusted_ts`, `kv.processed_cmds`, `kv.enforcer`, `kv.uninstalled` | Trạng thái vận hành: giờ tin cậy, lệnh đã làm, trạng thái khóa | Ghi đè | Agent |
| `token.bin` | Token đăng nhập của thiết bị (DPAPI) | Đến khi gỡ cài đặt | Agent |
| `ipc/tray_token`, `agent_config.json`, `agent.pid`, `tray.pid` | Cấu hình và liên lạc giữa agent với Tray | Ghi đè hoặc đến khi gỡ cài đặt | Agent, Tray |
| `agent.log` | Nhật ký vận hành, không có URL hay nội dung | Xoay vòng, tối đa khoảng 4 MB | Quản trị viên máy |

## 2. Phạm vi sử dụng hợp pháp (F5.9)

OGK chỉ được dùng bởi cha mẹ hoặc người giám hộ hợp pháp để hỗ trợ con chưa thành niên của chính mình sử dụng máy tính hợp lý, trên máy tính mà gia đình có quyền quản lý.

Nghiêm cấm dùng OGK để theo dõi người trưởng thành (vợ hoặc chồng, người yêu, nhân viên, người thân đã trưởng thành) hoặc cài lên máy của người khác khi chưa có sự đồng ý. Hành vi đó có thể vi phạm pháp luật về bảo vệ dữ liệu cá nhân và bí mật đời sống riêng tư.

OGK được thiết kế để khó bị dùng sai mục đích (chi tiết và rủi ro còn lại ở `docs/THREATMODEL.md`, mối đe dọa T13):

- Không có chế độ ẩn: biểu tượng khay luôn hiện và thông báo "OGK đang chạy để giúp em dùng máy tính hợp lý" xuất hiện mỗi lần khởi động (`agent/ogk_agent/runtime.py::AgentRuntime.run`).
- Khi không hiển thị được biểu tượng, agent mở lại Tray sau 15 giây; sau 60 giây agent ngừng thu thập, ghi sự cố và tự dừng (`runtime.py::_watch_tray`, `collecting`).
- Dịch vụ Windows hiện tên và mô tả rõ ràng, không ẩn tiến trình, không chặn Task Manager (`apps/app_controller.py::PROTECTED` chứa `taskmgr.exe`).
- Dữ liệu thu thập ở mức tối thiểu (mục 4): không có tin nhắn, URL hay ảnh màn hình, nên không có giá trị cho mục đích theo dõi lén một người lớn.
- Có quy trình gỡ cài đặt hợp pháp bằng mật khẩu phụ huynh (`uninstall_agent.bat`, F4.5).

## 3. Dữ liệu OGK không bao giờ thu thập

- Nội dung tin nhắn, email, tài liệu (C1). Agent chỉ đọc tên tiến trình và SHA-256 của tệp thực thi (`apps/app_controller.py`), tên miền trong truy vấn DNS (`dns/proxy.py`), và thời điểm thao tác cuối qua `GetLastInputInfo` (`tray/tray_app.py::idle_seconds`, không đọc nội dung phím).
- Địa chỉ trang đầy đủ (URL). Lược đồ không có cột URL nào. Agent chỉ thấy tên miền qua DNS; với trang đã bị chặn thì thấy thêm tên máy chủ trong lời chào TLS (`dns/tls_notice.py`) để báo lý do cho trẻ. Agent không giải mã HTTPS. `EventRecorder.record` (agent) và `event_service.subject_is_safe` (máy chủ) từ chối mọi `subject` chứa `/`, `\`, `?`, `://`, `#`, `@`.
- Tiêu đề cửa sổ. Mã không gọi `GetWindowText` hay `GetForegroundWindow`; điều này được kiểm tự động bởi `tests/unit/test_forbidden.py::test_agent_and_server_have_no_surveillance_apis`.
- Phím gõ. Mã không có `SetWindowsHookEx`, `WH_KEYBOARD`, `pynput`; kiểm bởi cùng test trên.
- Ảnh chụp màn hình. Thư mục `agent/` và `server/` không có `ImageGrab`, `BitBlt`, `PrintWindow`; kiểm bởi cùng test trên.
- Nội dung clipboard. Mã không có `OpenClipboard`, `GetClipboardData`, `pyperclip`; kiểm bởi cùng test trên.
- Đường dẫn tệp và tham số dòng lệnh của ứng dụng. Sự kiện chỉ ghi tên ứng dụng (`AppController.scan_once`). Đường dẫn tệp thực thi chỉ được dùng trong RAM để tính SHA-256 (`apps/hashing.py::HashCache`), không ghi xuống đĩa.
- Vị trí, camera, micro. Không có mã truy cập; máy chủ gửi header `Permissions-Policy: camera=(), microphone=(), geolocation=()` (`server/app/main.py`).

## 4. Dữ liệu lưu trên máy chủ (khớp với `server/app/models/core.py`)

### 4.0. Quy ước trình bày

Mỗi trường được mô tả theo thứ tự: tên trường, dạng lưu (nếu khác bản rõ), mục đích, thời hạn lưu (nếu khác thời hạn chung của bảng) và đối tượng được xem. Trường không ghi dạng lưu là trường lưu bản rõ.

Các dạng lưu:

- AES-GCM: cột kiểu `EncryptedText`, mã hóa AES-256-GCM với nonce 12 byte ngẫu nhiên cho mỗi lần ghi, khóa lấy từ biến môi trường `OGK_DATA_KEY` (`server/app/security/crypto.py`). Lộ tệp CSDL mà không có khóa thì không đọc được; bản mã bị sửa thì giải mã báo lỗi.
- SHA-256: chỉ lưu bản băm của token hoặc mã ngẫu nhiên có entropy cao (`crypto.sha256_hex`); máy chủ không giữ bản rõ.
- Argon2id: bản băm mật khẩu (passlib, 64 MiB, 3 vòng, 4 luồng; `server/app/security/passwords.py`).
- Bản rõ: lưu nguyên giá trị; lý do không cần mã hóa được nêu khi cần thiết.

Các đối tượng được xem:

- Phụ huynh: phụ huynh sở hữu tài khoản, xem qua dashboard.
- Trẻ: chính trẻ, xem qua trang của em (vai trò `child-view`) hoặc qua Tray.
- Agent: máy tính của trẻ đã ghép đôi, truy cập qua API thiết bị bằng Bearer token.
- Nội bộ: chỉ mã máy chủ sử dụng, không hiển thị trên giao diện nào.

Về người vận hành máy chủ: người có quyền đọc tệp `server/instance/ogk.db` và tệp `.env` chứa `OGK_DATA_KEY` về mặt kỹ thuật đọc được mọi bảng. Với cài đặt gia đình hoặc phòng lab, người vận hành thường chính là phụ huynh hoặc nhóm phát triển. Vai trò `admin` (`parents.role`) chỉ có một API riêng là `GET /api/v1/admin/overview` (`routers/parent.py::admin_overview`, bảo vệ bởi `security/deps.py::require_admin`). API này chỉ trả về số đếm phụ huynh, hồ sơ trẻ và thiết bị đang hoạt động, không trả dữ liệu cá nhân hay sự kiện sử dụng của bất kỳ gia đình nào (`tests/integration/test_p5_and_hardening.py::test_admin_role_overview_without_personal_data`).

Thời hạn "90 ngày" nghĩa là dữ liệu bị xóa bởi `server/app/jobs/retention.py::purge_expired` (tham số `retention_days`, mặc định 90, thay đổi được qua `OGK_RETENTION_DAYS`). "Xóa toàn bộ" nghĩa là dữ liệu bị xóa bởi `server/app/services/wipe_service.py::wipe_child_data` (mục 8.1).

### 4.1. Bảng `parents`: tài khoản phụ huynh

Thời hạn lưu chung: đến khi tài khoản bị xóa (hệ thống chưa có chức năng xóa tài khoản, xem mục 13).

- `id`: khóa chính, liên kết trẻ và thiết bị với đúng phụ huynh (chống IDOR, F5.6). Đối tượng xem: nội bộ.
- `email`: tên đăng nhập, là duy nhất. Không dùng để gửi thư vì OGK không gửi email. Đối tượng xem: phụ huynh.
- `display_name`: tên hiển thị ("Mẹ", "Bố") để trẻ biết ai đặt luật (NT4); được chép vào chính sách đã ký (`rule_owner`). Đối tượng xem: phụ huynh, trẻ, agent.
- `password_hash` (Argon2id): xác thực đăng nhập và xác thực lại trước thao tác nhạy cảm (ghép đôi, xóa dữ liệu, tạm nghỉ, tắt TOTP, gỡ cài đặt). Đối tượng xem: nội bộ.
- `role`: phân quyền `parent` hoặc `admin` (F5.6). Đối tượng xem: nội bộ.
- `totp_secret` (AES-GCM): bí mật xác thực hai yếu tố (F5.1), chỉ hiện một lần cho phụ huynh lúc bật. Thời hạn: đến khi tắt TOTP (đặt về rỗng). Đối tượng xem: phụ huynh, một lần khi thiết lập.
- `totp_enabled`: cho biết có cần hỏi mã 6 số khi đăng nhập hay không. Đối tượng xem: phụ huynh.
- `failed_logins`: đếm số lần đăng nhập sai liên tiếp để khóa tạm sau 5 lần (F5.1). Thời hạn: về 0 khi đăng nhập đúng hoặc khi bị khóa. Đối tượng xem: nội bộ.
- `locked_until`: thời điểm hết khóa tạm 15 phút. Thời hạn: xóa khi đăng nhập đúng. Đối tượng xem: nội bộ (dùng để thông báo giờ mở khóa).
- `pause_until`: thời điểm kết thúc "Tạm nghỉ của phụ huynh", tối đa 2 giờ (F4.6); trẻ thấy thông báo "Bố/mẹ đang tạm tắt kiểm soát đến HH:MM". Thời hạn: ghi đè mỗi lần bật hoặc tắt. Đối tượng xem: phụ huynh, trẻ, agent.
- `created_at`: ngày tạo tài khoản, phục vụ hỗ trợ và kiểm toán. Đối tượng xem: nội bộ.

### 4.2. Bảng `sessions`: phiên đăng nhập phía máy chủ (F5.2)

Thời hạn lưu chung: phiên phụ huynh 12 giờ, phiên của trẻ 2 giờ; `purge_expired` xóa các dòng có `expires_at` đã qua.

- `id`: khóa chính. Đối tượng xem: nội bộ.
- `token_hash` (SHA-256): tra phiên theo cookie `ogk_session` (phụ huynh) hoặc `ogk_child_session` (trang của trẻ). Trang của trẻ dùng cookie riêng để việc mở trang này trên cùng trình duyệt không đăng xuất phụ huynh. Cookie chỉ mang mã ngẫu nhiên, máy chủ chỉ giữ bản băm. Đối tượng xem: nội bộ.
- `role`: `parent`, `admin` hoặc `child-view`. Đối tượng xem: nội bộ.
- `parent_id`: phiên thuộc phụ huynh nào, dùng để lọc quyền sở hữu. Đối tượng xem: nội bộ.
- `child_id`: phiên `child-view` thuộc trẻ nào; trẻ chỉ đọc được dữ liệu của chính mình. Đối tượng xem: nội bộ.
- `csrf_token`: mã CSRF đồng bộ, so khớp với header `X-CSRF-Token` cho mọi yêu cầu POST, PUT, PATCH, DELETE (`main.py::security_middleware`). Lưu bản rõ vì phải so sánh; mã này vô dụng nếu không có cookie phiên. Đối tượng xem: trình duyệt của chính người dùng.
- `created_at`: thời điểm tạo phiên. Đối tượng xem: nội bộ.
- `expires_at`: hạn của phiên. Đối tượng xem: nội bộ.
- `revoked`: đăng xuất hủy phiên ở phía máy chủ, nên cookie bị lấy cắp cũng không dùng được. Đối tượng xem: nội bộ.

Cột `reauth_at` trước đây không có mục đích sử dụng nên đã bị loại khỏi lược đồ bằng migration `server/alembic/versions/0003_bo_cot_reauth_at.py`, đúng nguyên tắc F3.5.

### 4.3. Bảng `children`: hồ sơ trẻ

Thời hạn lưu chung: đến khi phụ huynh xóa hồ sơ trẻ (mục 8.2).

- `id`: khóa chính, nối mọi dữ liệu của trẻ. Đối tượng xem: nội bộ.
- `parent_id`: trẻ thuộc phụ huynh nào; mọi truy vấn đều lọc theo cột này (`deps.py::owned_child`). Đối tượng xem: nội bộ.
- `display_name` (AES-GCM): tên gọi ở nhà để phụ huynh phân biệt các con, hiển thị trên trang của em. Khuyến nghị dùng biệt danh, không cần họ tên đầy đủ. "Xóa toàn bộ dữ liệu" giữ lại hồ sơ để máy vẫn được bảo vệ. Đối tượng xem: phụ huynh, trẻ.
- `birth_year` (không bắt buộc): giúp phụ huynh chọn mức lọc theo độ tuổi, hiển thị "Sinh năm …" trên dashboard. Hệ thống không tự đổi luật theo năm sinh. Không lưu ngày và tháng sinh. Đối tượng xem: phụ huynh.
- `avatar`: tên hình đại diện trong bộ 12 hình có sẵn, hoặc `photo` nếu phụ huynh tự tải ảnh lên. Đối tượng xem: phụ huynh, trẻ.
- `avatar_image` (AES-GCM, không bắt buộc, mặc định trống): ảnh đại diện phụ huynh tự tải lên để dễ phân biệt các con. Trình duyệt cắt vuông, thu nhỏ còn 256 px và vẽ lại trước khi gửi nên mất siêu dữ liệu EXIF (vị trí, kiểu máy); máy chủ từ chối ảnh còn EXIF và chỉ nhận PNG, JPEG, WebP tối đa 200 KB (`server/app/services/avatar_service.py`). Khuyến nghị dùng tranh con vẽ hoặc hình đồ vật thay cho ảnh mặt. Không gửi xuống agent, không gửi bên thứ ba. Thời hạn: đến khi chọn hình khác, "Xóa toàn bộ dữ liệu" (mục 8.1) hoặc xóa hồ sơ (mục 8.2). Đối tượng xem: phụ huynh, trẻ.
- `created_at`: ngày tạo hồ sơ. Đối tượng xem: nội bộ.

### 4.4. Bảng `devices`: máy tính của trẻ đã ghép đôi

Thời hạn lưu chung: đến khi hồ sơ trẻ bị xóa (mục 8.2). Thiết bị đã gỡ hoặc bị thay thế vẫn giữ dòng và được đánh dấu `revoked`.

- `id` (UUID ngẫu nhiên): định danh thiết bị, gắn token với đúng máy (F5.4). Đối tượng xem: nội bộ, agent.
- `child_id`: máy thuộc trẻ nào (mô hình 1 phụ huynh, n trẻ, m thiết bị; F4.1). Đối tượng xem: nội bộ.
- `parent_id`: lọc quyền sở hữu (`deps.py::owned_device`). Đối tượng xem: nội bộ.
- `name`: tên máy do agent gửi lúc ghép đôi (mặc định "Máy tính của con") để phụ huynh phân biệt nhiều máy. Đối tượng xem: phụ huynh.
- `fingerprint` (AES-GCM): định danh phần cứng ở dạng đã băm sẵn trên agent, là SHA-256 của `"ogk:" + MachineGuid` (`agent/ogk_agent/platform/base.py::machine_fingerprint`); máy chủ không bao giờ nhận MachineGuid gốc. Khi cùng một máy được ghép lại cho cùng trẻ (ví dụ cài lại agent), `device_service.enroll` so khớp fingerprint, thu hồi bản ghi thiết bị cũ (token cũ hết hiệu lực, dashboard không hiện thiết bị trùng) và ghi kiểm toán `device.replaced` (`tests/integration/test_privacy_hardening.py::test_repair_same_machine_revokes_old_device`). Đối tượng xem: nội bộ, không trả về qua API nào.
- `refresh_token_hash` (SHA-256): xác thực khi làm mới access token; được xoay vòng mỗi lần làm mới. Thời hạn: đặt về rỗng khi thu hồi thiết bị. Đối tượng xem: nội bộ.
- `refresh_expires_at`: hạn của refresh token, 90 ngày kể từ lần cấp gần nhất (`device_service.issue_tokens`); quá hạn thì `device_service.refresh` từ chối và thiết bị phải ghép đôi lại (F5.4; migration `0002_han_refresh_token.py`; `tests/integration/test_p5_and_hardening.py::test_refresh_token_expires_after_90_days`). Thời hạn: ghi đè mỗi lần làm mới, đặt về rỗng khi thu hồi. Đối tượng xem: nội bộ.
- `revoked`: danh sách thu hồi (gỡ thiết bị, gỡ cài đặt hợp pháp, máy được ghép lại, xóa hồ sơ trẻ; F5.4). Đối tượng xem: nội bộ.
- `last_seen`: hiển thị trạng thái trực tuyến hoặc ngoại tuyến cho phụ huynh. Thời hạn: ghi đè mỗi heartbeat (60 giây, hoặc sớm hơn khi trạng thái máy thay đổi). Đối tượng xem: phụ huynh.
- `policy_version_ack`: phiên bản chính sách máy đang áp dụng, để dashboard báo "đã áp dụng trên máy của con" (F4.2). Thời hạn: ghi đè mỗi heartbeat. Đối tượng xem: phụ huynh.
- `state`: trạng thái hiện tại, gồm `active`, `grace`, `locked`, `paused`. Thời hạn: ghi đè mỗi heartbeat. Đối tượng xem: phụ huynh.
- `used_today_sec`: số giây đã dùng trong ngày, hiển thị nhanh trên trang tổng quan. Thời hạn: ghi đè mỗi heartbeat, về 0 khi "xóa toàn bộ". Đối tượng xem: phụ huynh.
- `remaining_sec`: số giây còn lại trong ngày. Thời hạn: ghi đè mỗi heartbeat. Đối tượng xem: phụ huynh.
- `agent_version`: phiên bản agent, phục vụ hỗ trợ kỹ thuật và tương thích giao thức; hiện chỉ lưu, chưa hiển thị. Thời hạn: ghi đè mỗi heartbeat. Đối tượng xem: nội bộ.
- `pending_wipe`: cờ "đang chờ thiết bị xác nhận đã xóa bộ nhớ đệm" (F3.4). Thời hạn: về `False` khi agent xác nhận lệnh `wipe`. Đối tượng xem: phụ huynh.
- `created_at`: ngày ghép đôi. Đối tượng xem: phụ huynh.

### 4.5. Bảng `access_tokens`: token ngắn hạn của thiết bị (F5.4)

Thời hạn lưu chung: 15 phút; dòng bị xóa khi hết hạn (`purge_expired`, `issue_tokens`) hoặc khi thu hồi thiết bị.

- `token_hash` (SHA-256, khóa chính): xác thực mọi yêu cầu của agent (`Authorization: Bearer`). Đối tượng xem: nội bộ.
- `device_id`: token thuộc thiết bị nào. Đối tượng xem: nội bộ.
- `expires_at`: hạn 15 phút. Đối tượng xem: nội bộ.

### 4.6. Bảng `consents`: bản ghi sự đồng ý của cha mẹ (P1, Điều 24 Luật 91/2025/QH15)

Thời hạn lưu chung: giữ làm bằng chứng đồng ý cho đến khi phụ huynh xóa hồ sơ trẻ (mục 8.2). Bảng này không thuộc tác vụ 90 ngày và không bị "xóa toàn bộ dữ liệu" xóa.

- `id`: khóa chính; mã ghép đôi trỏ tới bản ghi này, không có đồng ý thì không có mã. Đối tượng xem: nội bộ.
- `parent_id`: ai đồng ý. Đối tượng xem: nội bộ.
- `child_id`: đồng ý cho trẻ nào. Đối tượng xem: nội bộ.
- `consent_version`: phiên bản văn bản đồng ý (hiện là `2026.1`); văn bản thay đổi thì phải đồng ý lại. Đối tượng xem: nội bộ.
- `text_sha256` (SHA-256 của văn bản): chứng minh đúng nội dung đã hiển thị cho phụ huynh (`device_service.CONSENT_TEXT`). Đối tượng xem: nội bộ.
- `ip`: đồng ý từ địa chỉ IP nào (yêu cầu P1). Đối tượng xem: nội bộ.
- `created_at`: đồng ý lúc nào. Đối tượng xem: nội bộ.

Phụ huynh xem được việc đồng ý của mình qua dòng `consent.given` trong nhật ký kiểm toán (bảng `audit_log`, lưu 90 ngày).

### 4.7. Bảng `pairing_codes`: mã ghép đôi (P1)

Thời hạn lưu chung: mã hết hạn sau 10 phút; dòng bị xóa 1 ngày sau khi hết hạn (`purge_expired`).

- `id`: khóa chính. Đối tượng xem: nội bộ.
- `code_hash` (SHA-256): đổi mã 8 ký tự lấy thiết bị; mã rõ chỉ hiện một lần cho phụ huynh. Đối tượng xem: phụ huynh (mã rõ, một lần).
- `parent_id`: thiết bị mới thuộc phụ huynh nào. Đối tượng xem: nội bộ.
- `child_id`: thiết bị mới thuộc trẻ nào. Đối tượng xem: nội bộ.
- `consent_id`: liên kết bắt buộc với bản ghi đồng ý. Đối tượng xem: nội bộ.
- `uninstall_verifier` (Argon2id của mật khẩu phụ huynh): gửi xuống agent để xác minh mật khẩu gỡ cài đặt khi ngoại tuyến (F4.5). Bản sao trên agent được mô tả ở mục 6. Đối tượng xem: nội bộ, agent.
- `expires_at`: hạn 10 phút. Đối tượng xem: nội bộ.
- `used_at`: bảo đảm mã chỉ dùng một lần; mã đã dùng bị từ chối. Đối tượng xem: nội bộ.

### 4.8. Bảng `policies`: các phiên bản chính sách đã ký (F4.3)

Thời hạn lưu chung: mọi phiên bản được giữ đến khi phụ huynh xóa hồ sơ trẻ (mục 8.2). Bảng này không thuộc tác vụ 90 ngày; "xóa toàn bộ" giữ lại chính sách để máy vẫn được bảo vệ.

- `id`: khóa chính, đồng thời là `policy_id` trong sự kiện để giải thích luật nào đã chặn. Đối tượng xem: nội bộ.
- `child_id`: chính sách của trẻ nào. Đối tượng xem: nội bộ.
- `version`: số phiên bản tăng dần; agent từ chối phiên bản cũ hơn (chống phát lại). Đối tượng xem: phụ huynh, agent.
- `body_json`: nội dung luật, gồm quota, lịch, nhóm ứng dụng, danh sách cho phép và chặn, luật chặn theo đường dẫn do phụ huynh đặt (`web.path_block`, F2.8, không phải lịch sử truy cập), `rule_owner` (tên hiển thị của phụ huynh), danh sách NT6 và bảng phân loại. Đây là luật, không phải dữ liệu sử dụng của trẻ, và phải lưu bản rõ để agent kiểm chữ ký. Đối tượng xem: phụ huynh, trẻ (bản tóm tắt "Luật của em"), agent.
- `signature` (chữ ký Ed25519): agent kiểm tính toàn vẹn; sai chữ ký thì từ chối. Đối tượng xem: agent.
- `created_at`: thời điểm phát hành. Đối tượng xem: nội bộ.
- `created_by`: phụ huynh đã phát hành phiên bản; hiện chỉ lưu, người thay đổi được hiển thị qua `audit_log`. Đối tượng xem: nội bộ.

### 4.9. Bảng `events`: sự kiện sử dụng (F3.1, NT2), gồm 7 cột dữ liệu và 2 cột kỹ thuật

Thời hạn lưu chung: 90 ngày; bị xóa khi "xóa toàn bộ".

- `id` (cột kỹ thuật): khóa chính (giải trình ở mục 5.1). Đối tượng xem: nội bộ.
- `idem_key` (cột kỹ thuật, UUID ngẫu nhiên do agent sinh): khóa chống trùng khi gửi lại (giải trình ở mục 5.1). Đối tượng xem: nội bộ.
- `ts`: dấu thời gian theo giờ tin cậy của agent (chống chỉnh đồng hồ), dùng để vẽ biểu đồ theo ngày và tuần. Đối tượng xem: phụ huynh, trẻ (dạng tổng hợp).
- `device_id`: sự kiện từ máy nào khi trẻ có nhiều máy; máy chủ lấy từ token, agent không tự khai. Đối tượng xem: nội bộ.
- `child_id`: sự kiện của trẻ nào; máy chủ lấy từ thiết bị, không tin giá trị agent gửi. Đối tượng xem: nội bộ.
- `type`: một trong 9 loại `app_start`, `app_stop`, `domain_query`, `blocked_app`, `blocked_domain`, `quota_warning`, `locked`, `unlock_request`, `override_granted`; loại khác bị từ chối. Đối tượng xem: phụ huynh, trẻ (dạng tổng hợp).
- `subject`: tên ứng dụng hoặc tên miền cấp hai, không bao giờ là URL (từ chối các ký tự `/ \ ? :// # @`). `domain_query` được gộp tối đa 1 sự kiện cho mỗi miền trong 5 phút. Đối tượng xem: phụ huynh, trẻ (top 10, số lần bị chặn).
- `duration_sec`: thời lượng tính bằng giây, gồm thời gian trẻ thật sự dùng máy khi ứng dụng đang mở (`app_stop`, ghi khi tắt ứng dụng hoặc sau mỗi 10 phút dùng) và 300 giây cho mỗi khoảng `domain_query`. Đối tượng xem: phụ huynh, trẻ (dạng tổng hợp).
- `policy_id`: phiên bản luật đang áp dụng lúc xảy ra sự kiện, để giải thích được vì sao bị chặn (NT4). Đối tượng xem: nội bộ.

Dashboard và trang của em chỉ hiển thị số liệu tổng hợp từ bảng này (top 10 ứng dụng, top 10 tên miền, số lần bị chặn; `report_service.py::build_report`), không hiển thị danh sách từng sự kiện. Bảng xếp hạng bỏ chương trình và tên miền do Windows, trình duyệt tự chạy ngầm (`background_noise.py`), giống nhau ở phía phụ huynh và phía trẻ.

### 4.10. Bảng `daily_usage`: tổng thời gian dùng máy theo ngày (F3.2)

Thời hạn lưu chung: 90 ngày (tính theo `day`); bị xóa khi "xóa toàn bộ".

- `id`: khóa chính. Đối tượng xem: nội bộ.
- `child_id`: của trẻ nào. Đối tượng xem: nội bộ.
- `device_id`: từ máy nào; mỗi máy một dòng cho mỗi ngày. Đối tượng xem: nội bộ.
- `day` (dạng `YYYY-MM-DD`): ngày theo giờ tin cậy của agent. Đối tượng xem: phụ huynh, trẻ.
- `used_sec`: tổng số giây dùng máy trong ngày, lấy giá trị lớn nhất từ các heartbeat. Đối tượng xem: phụ huynh, trẻ (biểu đồ ngày và tuần).
- `updated_at`: lần cập nhật cuối. Đối tượng xem: nội bộ.

### 4.11. Bảng `commands`: lệnh gửi xuống thiết bị (P3)

Thời hạn lưu chung: 90 ngày; "xóa toàn bộ" xóa các lệnh cũ của mọi máy của trẻ.

- `id`: khóa chính; agent bỏ qua lệnh trùng `id` (lệnh có thể đến qua cả WebSocket và heartbeat). Đối tượng xem: nội bộ, agent.
- `device_id`: gửi cho máy nào. Đối tượng xem: nội bộ.
- `type`: `lock`, `unlock`, `add_time`, `wipe` hoặc `request_update`. Thông báo có luật mới (`policy_update`) được đẩy thẳng qua WebSocket, không lưu vào bảng này. Đối tượng xem: agent.
- `payload_json`: tham số của lệnh, gồm số phút, tên người ra lệnh (`by`), tùy chọn `delay_sec` (hẹn khóa sau 60 giây), `scope` (`day` mở hết hôm nay hoặc `keep` giữ giới hạn khi mở khóa) và phản hồi yêu cầu (có lời nhắn của phụ huynh). Đối tượng xem: agent, sau đó trẻ qua thông báo trên Tray.
- `status`: `pending`, `acked` hoặc `expired`, cho biết lệnh đã tới máy hay chưa; `expired` là lệnh mở khóa hoặc cộng giờ của hôm trước mà máy chưa kịp nhận. Đối tượng xem: phụ huynh.
- `created_at`: thời điểm ra lệnh. Đối tượng xem: nội bộ.
- `acked_at`: thời điểm máy xác nhận. Đối tượng xem: phụ huynh.

### 4.12. Bảng `child_requests`: yêu cầu của trẻ (NT3)

Thời hạn lưu chung: 90 ngày; bị xóa khi "xóa toàn bộ".

- `id`: khóa chính. Đối tượng xem: nội bộ.
- `child_id`: yêu cầu của trẻ nào. Đối tượng xem: nội bộ.
- `device_id`: gửi từ máy nào, để cộng giờ đúng máy. Thời hạn: về rỗng nếu thiết bị bị xóa. Đối tượng xem: nội bộ.
- `kind`: `more_time` (xin thêm giờ) hoặc `wrong_block` (báo chặn nhầm). Đối tượng xem: phụ huynh, trẻ.
- `minutes`: số phút xin thêm (15 hoặc 30). Đối tượng xem: phụ huynh, trẻ.
- `subject`: tên miền cấp hai hoặc tên ứng dụng bị báo chặn nhầm (từ chối URL). Đối tượng xem: phụ huynh, trẻ.
- `reason`: lý do trẻ chọn hoặc tự viết (tối đa 200 ký tự), do trẻ chủ động gửi cho phụ huynh. Đối tượng xem: phụ huynh, trẻ.
- `status`: `pending`, `approved` hoặc `rejected`. Đối tượng xem: phụ huynh, trẻ.
- `response_message`: lời nhắn bắt buộc của phụ huynh khi trả lời (NT3, không để yêu cầu không được phản hồi). Đối tượng xem: phụ huynh, trẻ.
- `created_at`: thời điểm gửi. Đối tượng xem: phụ huynh, trẻ.
- `responded_at`: thời điểm được trả lời. Đối tượng xem: phụ huynh, trẻ.

### 4.13. Bảng `tasks`: nhiệm vụ thưởng giờ (F1.7)

Thời hạn lưu chung: 90 ngày (tính theo `created_at`); bị xóa khi "xóa toàn bộ".

- `id`: khóa chính. Đối tượng xem: nội bộ.
- `child_id`: nhiệm vụ của trẻ nào. Đối tượng xem: nội bộ.
- `title`: tên nhiệm vụ do phụ huynh đặt (ví dụ "Đọc sách 20 phút"). Đối tượng xem: phụ huynh, trẻ.
- `reward_minutes`: số phút thưởng. Đối tượng xem: phụ huynh, trẻ.
- `status`: `assigned`, `reported`, `approved` hoặc `rejected`. Đối tượng xem: phụ huynh, trẻ.
- `created_at`: thời điểm giao. Đối tượng xem: phụ huynh.
- `reported_at`: thời điểm trẻ báo đã hoàn thành. Đối tượng xem: phụ huynh.
- `decided_at`: thời điểm phụ huynh duyệt. Đối tượng xem: phụ huynh.

### 4.14. Bảng `child_login_codes`: mã mở trang của em không cần mật khẩu (mục 10)

Thời hạn lưu chung: mã có hạn 2 phút; dòng bị xóa khi hết hạn (`purge_expired`).

- `id`: khóa chính. Đối tượng xem: nội bộ.
- `code_hash` (SHA-256): đổi mã lấy phiên `child-view` có hạn 2 giờ. Mã rõ được đặt sau dấu `#` trong URL nên không xuất hiện trong log máy chủ. Đối tượng xem: agent (mã rõ, một lần).
- `child_id`: phiên mở ra thuộc trẻ nào. Đối tượng xem: nội bộ.
- `expires_at`: hạn 2 phút. Đối tượng xem: nội bộ.
- `used`: bảo đảm mã chỉ dùng một lần. Đối tượng xem: nội bộ.

### 4.15. Bảng `audit_log`: nhật ký kiểm toán chỉ ghi thêm (F4.4, NT5)

Thời hạn lưu chung: 90 ngày (tác vụ lưu trữ). "Xóa toàn bộ dữ liệu" không xóa nhật ký; "xóa hồ sơ trẻ" xóa các dòng gắn với trẻ đó (khóa ngoại `CASCADE`).

- `id`: khóa chính, thể hiện thứ tự ghi. Đối tượng xem: nội bộ.
- `ts`: thời điểm xảy ra. Đối tượng xem: phụ huynh, trẻ.
- `parent_id`: thuộc tài khoản phụ huynh nào, dùng để lọc quyền xem. Đối tượng xem: nội bộ.
- `child_id`: liên quan tới trẻ nào, để trẻ xem được nhật ký thay đổi luật của mình. Đối tượng xem: nội bộ.
- `actor_type`: ai thực hiện, gồm `parent`, `device`, `system`, `child`. Đối tượng xem: phụ huynh, trẻ (diễn đạt lại thành "Mẹ", "Máy tính của em", "OGK").
- `actor_id`: mã tác nhân (id phụ huynh, id thiết bị hoặc `auth`). Đối tượng xem: phụ huynh.
- `ip`: thực hiện từ địa chỉ IP nào (F4.4). Đối tượng xem: phụ huynh; trẻ không thấy IP.
- `action`: hành động, ví dụ `policy.quota`, `command.lock`, `consent.given`, `login.failed`, `incident.clock_tamper`, `incident.agent_self_stop`, `incident.policy_expired`, `device.replaced`, `data.wipe`, `child.deleted`. Đối tượng xem: phụ huynh, trẻ (trừ các dòng `login.*`).
- `target`: đối tượng của hành động (ví dụ `child:3`, `device:…`, `policy:quota`). Đối tượng xem: phụ huynh.
- `old_value`: giá trị cũ (ví dụ quota cũ). Đối tượng xem: phụ huynh, trẻ (diễn đạt lại).
- `new_value`: giá trị mới; với sự cố của agent là chi tiết ngắn (tối đa 500 ký tự, chỉ kiểu số hoặc chuỗi). Đối tượng xem: phụ huynh, trẻ (diễn đạt lại).

Nhật ký không có API sửa hoặc xóa (`tests/unit/test_retention_audit.py::test_audit_has_no_update_or_delete_api`). Chức năng "Xóa toàn bộ dữ liệu của con tôi" giữ nguyên nhật ký, vì F4.4 yêu cầu nhật ký chỉ ghi thêm và nhật ký ghi hành động của phụ huynh chứ không chứa dữ liệu sử dụng của trẻ; đồng thời chức năng này thêm dòng `data.wipe` gắn với trẻ để trẻ cũng thấy (`tests/integration/test_privacy_hardening.py::test_wipe_keeps_audit_and_clears_unsent_child_text`). Chỉ có hai trường hợp làm mất dòng nhật ký: tác vụ lưu trữ 90 ngày, và xóa hẳn hồ sơ trẻ (xóa theo `child_id`; khi đó còn lại một dòng `child.deleted` ở mức phụ huynh, không có tên trẻ).

### 4.16. Ghi chú về thời hạn "đến khi hồ sơ hoặc tài khoản bị xóa"

Phụ huynh xóa được hồ sơ trẻ (mục 8.2): các bảng `children`, `devices`, `consents`, `policies` và mọi dữ liệu gắn với trẻ bị xóa theo khóa ngoại `ondelete="CASCADE"` (SQLite bật `PRAGMA foreign_keys=ON` trong `server/app/db.py`). Hệ thống chưa có chức năng xóa tài khoản phụ huynh: bảng `parents` và các dòng nhật ký ở mức phụ huynh (như `login.*`, `child.deleted` trong 90 ngày) được giữ cho đến khi người vận hành xóa thủ công. Khoảng trống này được ghi ở mục 13.

## 5. Giải trình các cột kỹ thuật và bảng bổ sung

### 5.1. Cột `events.id` và `events.idem_key`

F3.1 quy định sự kiện chỉ gồm 7 trường dữ liệu: `ts`, `device_id`, `child_id`, `type`, `subject`, `duration_sec`, `policy_id`. Bảng `events` có thêm đúng hai cột, không mang thông tin nào về trẻ.

Cột `id` là khóa chính số nguyên tự tăng. SQLAlchemy và SQLite cần khóa chính để quản lý dòng và để xóa theo lô (tác vụ 90 ngày, "xóa toàn bộ") hiệu quả. Giá trị này chỉ là số thứ tự trong CSDL.

Cột `idem_key` là khóa chống trùng (idempotency key, P4). Agent sinh một UUID ngẫu nhiên cho mỗi sự kiện trước khi lưu vào hàng đợi ngoại tuyến. Khi mạng chập chờn, agent có thể gửi lại cùng một lô; máy chủ thấy `idem_key` đã tồn tại thì bỏ qua (`event_service.ingest_events`), nhờ đó thời gian của trẻ không bị đếm trùng. Cột có ràng buộc `unique`. Giá trị là UUID ngẫu nhiên (`uuid.uuid4()` trong `agent/ogk_agent/core/events.py`), không suy ra được thời điểm, máy hay nội dung.

Kiểm chứng: `tests/unit/test_server_security.py::test_event_schema_has_exactly_seven_data_columns` khẳng định tập cột trừ `id` và `idem_key` đúng bằng 7 trường của F3.1 và tập `type` đúng 9 loại; `test_event_ingest_idempotent_and_rejects_urls` khẳng định gửi lại không tạo bản ghi trùng và `subject` dạng URL bị từ chối.

### 5.2. Bảng bổ sung `daily_usage`

Lý do cần bảng: biểu đồ thời lượng dùng máy theo ngày và theo tuần (F3.2) cần tổng thời gian dùng máy thật, tức thời gian trẻ có thao tác, không tính lúc máy khóa phiên hoặc nhàn rỗi quá 5 phút (F1.3). Con số này không suy ra chính xác được từ bảng `events`: nhiều ứng dụng chạy chồng lên nhau (cộng các `app_stop` sẽ vượt thời gian thật), ứng dụng chạy nền vẫn được tính giờ, còn thời gian nhàn rỗi thì không có sự kiện nào. Agent vốn đã đếm chính xác con số này để áp quota, nên gửi kèm heartbeat là phương án đúng nhất.

Tính tối thiểu dữ liệu: mỗi dòng chỉ gồm trẻ nào, máy nào, ngày nào và bao nhiêu giây. Bảng không có tên ứng dụng, tên miền hay giờ cụ thể trong ngày, tức là chứa ít thông tin hơn bảng `events`. Bảng có cùng thời hạn 90 ngày và cùng bị "xóa toàn bộ" xóa.

## 6. Dữ liệu lưu trên máy tính của trẻ (OGK-Agent)

Thư mục dữ liệu ở chế độ service là `C:\ProgramData\OGK`. ACL chỉ cho SYSTEM và Administrators đọc và ghi; tài khoản Users, kể cả tài khoản của trẻ, không có quyền nào. Riêng thư mục con `C:\ProgramData\OGK\ipc` (chỉ chứa `tray_token`) cho Users quyền chỉ đọc để Tray gọi được API cục bộ (`install_agent_service.bat` bước 2). Đã thử trên máy ảo ngày 23/12/2026: tài khoản `be-thu` đọc `token.bin`, `agent.db` và ghi vào thư mục cài đặt đều bị Windows từ chối (`tests/results/m3_vuot_rao.md`). Ở chế độ dev, thư mục dữ liệu là `.\.devdata` và không có ACL. Toàn bộ thư mục bị xóa khi gỡ cài đặt hợp pháp (`uninstall_agent.bat` bước 6).

### 6.1. CSDL cục bộ `agent.db` (SQLite, `agent/ogk_agent/storage/local_db.py`)

- Bảng `event_queue` (`idem_key`, `payload`, `created`). Nội dung: sự kiện theo đúng lược đồ 7 trường (cộng `idem_key`) đang chờ gửi; `payload` không chứa `device_id` và `child_id` vì máy chủ lấy từ token. Mục đích: hàng đợi ngoại tuyến (P4), ghi đĩa trước để không mất khi mất mạng hoặc tắt máy. Thời hạn: xóa ngay khi máy chủ xác nhận (`accepted`, `duplicate` hoặc `rejected`); xóa khi "xóa toàn bộ".
- Bảng `usage` (`day`, `used_sec`, `groups`, `bonus_sec`). Nội dung: số giây đã dùng mỗi ngày, số giây theo nhóm ứng dụng (ví dụ trò chơi), số giây được cho thêm trong ngày. Mục đích: đếm quota và ngân sách nhóm cả khi ngoại tuyến (F1.1, F1.6), không mất khi khởi động lại. Thời hạn: tối đa 14 ngày (`save_usage` tự xóa dữ liệu cũ hơn); xóa khi "xóa toàn bộ".
- Bảng `kv`, khóa `device_id` và `child_id`. Nội dung: định danh thiết bị và trẻ. Mục đích: gắn sự kiện và chính sách với đúng trẻ, từ chối chính sách của trẻ khác. Thời hạn: đến khi gỡ cài đặt.
- `kv.policy_envelope`. Nội dung: chính sách đã ký gần nhất (nội dung và chữ ký). Mục đích: áp luật khi ngoại tuyến (P4, P5); chữ ký được kiểm lại mỗi lần khởi động. Nếu sai chữ ký (tệp bị sửa hoặc hỏng), agent dùng chính sách dự phòng thận trọng `core/policy.py::fallback_paired_policy()` (90/150 phút, chặn mạng xã hội và nhóm không phù hợp, NT6 luôn mở), ghi sự cố `policy_rejected` và tải lại chính sách thật ở lần đồng bộ kế tiếp. Thời hạn: ghi đè mỗi phiên bản mới; giữ đến khi gỡ cài đặt.
- `kv.policy_pubkey`. Nội dung: khóa công khai Ed25519 của máy chủ, không phải bí mật. Mục đích: kiểm chữ ký chính sách (F4.3). Thời hạn: đến khi gỡ cài đặt.
- `kv.uninstall_verifier`. Nội dung: bản băm Argon2id của mật khẩu phụ huynh tại thời điểm ghép đôi. Mục đích: xác minh gỡ cài đặt khi ngoại tuyến (F4.5). Thời hạn: đến khi gỡ cài đặt.
- `kv.last_sync_ts`. Nội dung: thời điểm đồng bộ thành công gần nhất. Mục đích: tính số ngày ngoại tuyến cho cơ chế chính sách hết hạn (P5, mặc định 7 ngày); khi hết hạn, agent ghi sự cố `policy_expired` một lần và báo cho trẻ (`runtime.py::_check_expiry`). Thời hạn: ghi đè.
- `kv.last_trusted_ts`. Nội dung: mốc giờ tin cậy gần nhất. Mục đích: chống chỉnh lùi đồng hồ qua các lần khởi động lại (F1.5, `core/clock_guard.py`). Thời hạn: ghi đè mỗi 10 giây.
- `kv.pending_incidents`. Nội dung: các sự cố chờ báo (tối đa 50), gồm `clock_tamper`, `policy_rejected`, `policy_expired`, `tray_missing`, `agent_self_stop`, `admin_user_warning`, `uninstall`. Mục đích: báo cho phụ huynh qua nhật ký kiểm toán. Thời hạn: xóa khi đã gửi kèm heartbeat.
- `kv.pending_requests`. Nội dung: các yêu cầu của trẻ chưa gửi được (tối đa 20; gồm loại, số phút, tên miền, lý do). Mục đích: không mất yêu cầu khi ngoại tuyến (NT3). Thời hạn: xóa khi gửi thành công; xóa khi "xóa toàn bộ".
- `kv.requests_cache`. Nội dung: 20 yêu cầu gần nhất và phản hồi của phụ huynh. Mục đích: Tray hiển thị trạng thái và phản hồi khi ngoại tuyến. Thời hạn: ghi đè; xóa khi "xóa toàn bộ".
- `kv.processed_cmds`. Nội dung: 300 mã lệnh gần nhất đã thực hiện. Mục đích: không thực hiện một lệnh hai lần. Thời hạn: ghi đè, giữ 300 mục.
- `kv.enforcer`. Nội dung: `manual_lock`, `lock_at`, `override_until`. Mục đích: giữ trạng thái "phụ huynh khóa ngay", "khóa sau 60 giây" và "mở đến hết hôm nay" qua các lần khởi động lại. Thời hạn: ghi đè.
- `kv.uninstalled`. Nội dung: cờ đã gỡ. Mục đích: đánh dấu trong lúc chạy script gỡ cài đặt. Thời hạn: thư mục bị xóa ngay sau đó.

### 6.2. Các tệp khác trong thư mục dữ liệu

- `token.bin`. Nội dung: `device_id`, `child_id`, access token, refresh token, hạn của access token. Bảo vệ: mã hóa bằng DPAPI (`agent/ogk_agent/storage/secrets.py`; chế độ service dùng phạm vi máy `CRYPTPROTECT_LOCAL_MACHINE`); nếu không có pywin32 thì agent từ chối lưu chứ không lưu bản rõ. Thời hạn: đến khi gỡ cài đặt (`ApiClient.forget_tokens`).
- `ipc/tray_token`. Nội dung: cổng và token ngẫu nhiên của API cục bộ giữa agent và Tray. Bảo vệ: nằm riêng trong thư mục con `ipc` (Users chỉ đọc); được sinh mới mỗi lần agent khởi động (`ipc/local_api.py::LocalApiServer`); API chỉ nghe trên `127.0.0.1` và chỉ có các thao tác ở mức quyền của trẻ (`tests/integration/test_privacy_hardening.py::test_tray_token_in_separate_ipc_folder`). Thời hạn: ghi đè mỗi lần khởi động.
- `agent_config.json`. Nội dung: địa chỉ máy chủ, pin SHA-256 của chứng chỉ máy chủ, cổng DNS, DNS thượng nguồn, các ngưỡng thời gian (`agent/ogk_agent/config.py`). Bảo vệ: không chứa bí mật và không chứa dữ liệu của trẻ. Thời hạn: đến khi gỡ cài đặt.
- `agent.log` (cùng các bản `agent.log.1` đến `agent.log.3`). Nội dung: nhật ký vận hành (khởi động, lỗi mạng, áp chính sách, cảnh báo); có thể chứa tên ứng dụng khi không kết thúc được tiến trình; không chứa URL, nội dung hay phím gõ. Bảo vệ: ACL của thư mục. Thời hạn: xoay vòng bằng `RotatingFileHandler`, 1 MB cho mỗi bản, tối đa 3 bản (`agent/ogk_agent/__main__.py`, `service.py`), tổng tối đa khoảng 4 MB; không theo hạn 90 ngày và không bị "xóa toàn bộ" xóa; xóa khi gỡ cài đặt (mục 13).
- `agent.pid`, `tray.pid`. Nội dung: số hiệu tiến trình, chỉ có ở chế độ dev để `stop_demo.bat` sử dụng. Thời hạn: ghi đè.

Dữ liệu chỉ nằm trong RAM, không ghi xuống đĩa: bộ đệm DNS (`dns/proxy.py::DnsCache`), địa chỉ IP vừa trả lời cho từng tên miền (`dns/connection_guard.py`, để ngắt trang đang mở khi trang đó bị chặn; tối đa 2000 tên miền, xóa khi gỡ ghép đôi hoặc tắt agent), bộ đệm SHA-256 theo đường dẫn tệp (`apps/hashing.py`), danh sách 50 thông báo gần nhất cho Tray (bị xóa khi "xóa toàn bộ"), bộ gộp `domain_query` theo khoảng 5 phút.

## 7. Thời hạn lưu và tác vụ tự xóa

- Mọi dữ liệu sử dụng được lưu 90 ngày: `events` (theo `ts`), `daily_usage` (theo `day`), `child_requests`, `tasks` (theo `created_at`), `commands` (theo `created_at`), `audit_log` (theo `ts`).
- Trong cùng lượt chạy, tác vụ dọn các bí mật hết hạn: `sessions`, `access_tokens`, `child_login_codes` (khi hết hạn), `pairing_codes` (1 ngày sau khi hết hạn).
- Tác vụ `server/app/jobs/retention.py::purge_expired` chạy một lần khi máy chủ khởi động và lặp lại mỗi 6 giờ (`retention_loop`, đăng ký trong `server/app/main.py::lifespan`). Lỗi trong tác vụ được ghi log và không làm dừng máy chủ.
- Trên máy của trẻ: bảng `usage` giữ tối đa 14 ngày; `event_queue` chỉ giữ đến khi gửi được.
- Kiểm chứng: `tests/unit/test_retention_audit.py::test_retention_purges_older_than_90_days`.

## 8. Xóa dữ liệu (F3.4)

### 8.1. Quy trình "Xóa toàn bộ dữ liệu của con tôi"

1. Tại dashboard, mục Cài đặt, thẻ xóa dữ liệu (`dashboard/src/pages/Settings.tsx::WipeCard`), phụ huynh gõ cụm xác nhận `XOA DU LIEU` và nhập lại mật khẩu (`POST /api/v1/children/{id}/wipe`, `routers/parent.py::wipe`). Sai cụm xác nhận trả về lỗi 400, sai mật khẩu trả về 403. Chỉ phụ huynh sở hữu trẻ mới gọi được; người khác nhận 404.
2. Máy chủ xóa `events`, `daily_usage`, `child_requests`, `tasks`, các `commands` cũ của mọi máy của trẻ, xóa `children.avatar_image` (ảnh đại diện tự tải lên, `avatar_service.remove_photo`), và đặt `devices.used_today_sec = 0` (`services/wipe_service.py::wipe_child_data`). Nhật ký kiểm toán được giữ nguyên, vì F4.4 yêu cầu chỉ ghi thêm; nhật ký ghi hành động của phụ huynh, không chứa dữ liệu sử dụng và tự hết hạn sau 90 ngày.
3. Máy chủ ghi một dòng kiểm toán `data.wipe` gắn với trẻ, chỉ chứa số dòng đã xóa theo từng bảng, để trẻ thấy thông báo "… xóa toàn bộ dữ liệu của em" trong trang "Luật của em" (NT5).
4. Máy chủ đặt cờ `pending_wipe` và gửi lệnh `wipe` tới mọi máy của trẻ qua WebSocket, dự phòng qua heartbeat.
5. Agent xóa `event_queue`, `usage`, `kv.requests_cache`, `kv.pending_requests` (gồm lý do trẻ đã viết nhưng chưa gửi được) (`storage/local_db.py::wipe_child_data`) và danh sách thông báo trong RAM (`runtime.py::handle_command`), báo cho trẻ "Bố mẹ đã xóa toàn bộ dữ liệu sử dụng của em", rồi gửi xác nhận; cờ `pending_wipe` trở về `False`.
6. Nếu máy của trẻ đang tắt, dashboard hiển thị trạng thái "đang chờ thiết bị xác nhận" (`GET /children/{id}/wipe-status`) cho đến khi máy bật lại.
7. Dữ liệu được giữ lại có chủ đích: hồ sơ trẻ, thiết bị, chính sách và bản ghi đồng ý, để máy vẫn được bảo vệ sau khi xóa lịch sử.

Kiểm chứng: `tests/integration/test_06_wipe_reports.py::test_6_wipe_server_and_agent` (máy tắt, chờ xác nhận, bật lại, bộ đệm bị xóa, xác nhận; thiết bị vẫn còn) và `tests/integration/test_privacy_hardening.py::test_wipe_keeps_audit_and_clears_unsent_child_text` (nhật ký giữ nguyên, yêu cầu chưa gửi bị xóa).

### 8.2. Xóa hẳn hồ sơ trẻ

1. Phụ huynh gọi `POST /api/v1/children/{id}/delete` (`routers/parent.py::delete_child`), phải gõ đúng tên hồ sơ và nhập lại mật khẩu. Sai tên trả về 400, sai mật khẩu trả về 403; người không sở hữu nhận 404.
2. Với mỗi máy của trẻ, máy chủ gửi lệnh xóa bộ đệm qua WebSocket (nếu máy đang kết nối) rồi thu hồi thiết bị, làm token hết hiệu lực.
3. Máy chủ xóa hồ sơ trẻ; khóa ngoại `ON DELETE CASCADE` xóa theo mọi dữ liệu gắn với trẻ: `devices`, `events`, `daily_usage`, `commands`, `child_requests`, `tasks`, `policies`, `consents`, `pairing_codes`, `child_login_codes`, các phiên `child-view` và các dòng `audit_log` của trẻ.
4. Chỉ còn lại một dòng kiểm toán `child.deleted` ở mức phụ huynh (`target = child:<id>`, không có tên trẻ), tự hết hạn sau 90 ngày.

Kiểm chứng: `tests/integration/test_privacy_hardening.py::test_delete_child_profile_requires_name_and_password`, `tests/integration/test_device_revoked.py::test_removed_device_returns_to_unpaired_and_can_repair`. Giới hạn: lệnh xóa bộ đệm tức thời chỉ đến được máy đang kết nối; máy đang tắt giữ bộ đệm cục bộ trong lúc ngoại tuyến, nhưng ngay khi bật lại và nhận phản hồi `401` (thiết bị đã bị thu hồi) qua kênh đã ghim chứng chỉ, agent tự xóa token, chính sách lưu đệm và hàng đợi sự kiện chưa gửi, rồi quay về trạng thái chưa ghép đôi (`runtime.on_revoked`; giữ riêng bộ đếm giờ hôm nay để không tăng quota nếu ghép lại trong ngày). Gỡ cài đặt (`uninstall_agent.bat`) xóa toàn bộ thư mục dữ liệu.

## 9. Ghi nhận sự đồng ý khi ghép đôi (pháp luật bảo vệ dữ liệu cá nhân)

Trẻ em là đối tượng được bảo vệ đặc biệt khi xử lý dữ liệu cá nhân. Khung pháp lý áp dụng (nhóm kiểm chứng ngày 19/12/2026):

1. Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15, thông qua ngày 26/06/2025, có hiệu lực từ 01/01/2026. Điều 24 quy định về bảo vệ dữ liệu cá nhân của trẻ em: người đại diện theo pháp luật thay mặt trẻ thực hiện quyền của chủ thể dữ liệu; việc công bố, tiết lộ thông tin về đời sống riêng tư, bí mật cá nhân của trẻ từ đủ 07 tuổi trở lên phải có sự đồng ý của cả trẻ và người đại diện theo pháp luật; phải ngừng xử lý khi sự đồng ý được rút lại hoặc theo yêu cầu của cơ quan có thẩm quyền.
2. Nghị định số 356/2025/NĐ-CP, ban hành ngày 31/12/2025, quy định chi tiết thi hành Luật 91/2025/QH15 và thay thế Nghị định 13/2023/NĐ-CP từ 01/01/2026.
3. Nghị định 13/2023/NĐ-CP (Điều 11 về sự đồng ý, Điều 20 về dữ liệu cá nhân của trẻ em) là văn bản được đề bài viện dẫn, đã hết hiệu lực từ 01/01/2026. Tài liệu này chỉ nhắc lại để nêu bối cảnh thiết kế ban đầu.

Đối chiếu yêu cầu pháp lý với hiện thực trong OGK:

1. Đồng ý phải rõ ràng, tự nguyện và chứng minh được. Dashboard hiển thị toàn văn nội dung đồng ý (`GET /api/v1/meta`, trường `consent_text`) trước khi tạo mã; phụ huynh phải đánh dấu đồng ý (`consent_accepted`) và nhập lại mật khẩu (`routers/parent.py::create_pairing`). Không đánh dấu thì máy chủ trả về 400 (`test_pairing_requires_consent`).
2. Lưu bằng chứng về người đồng ý, thời điểm, nguồn và nội dung. Bảng `consents` lưu `parent_id`, `created_at`, `ip`, `consent_version`, `text_sha256` (mục 4.6), kèm dòng kiểm toán `consent.given`.
3. Đồng ý gắn với mục đích cụ thể. Văn bản nêu rõ mục đích (quản lý thời gian, lọc nội dung) và danh sách dữ liệu thu và không thu (`device_service.CONSENT_TEXT`).
4. Văn bản thay đổi thì phải đồng ý lại. Máy chủ từ chối nếu `consent_version` gửi lên khác phiên bản hiện hành, kèm thông báo "Nội dung đồng ý đã thay đổi, vui lòng tải lại trang".
5. Không có đồng ý thì không xử lý. Không có bản ghi `consents` thì không có mã ghép đôi (`pairing_codes.consent_id` là bắt buộc), nên agent không ghép đôi được và không thu thập gì.
6. Quyền rút lại đồng ý và xóa dữ liệu. Phụ huynh có thể gỡ thiết bị (`DELETE /devices/{id}`), gỡ cài đặt hợp pháp, dùng chức năng "Xóa toàn bộ dữ liệu" (mục 8.1) hoặc xóa hẳn hồ sơ trẻ kèm bản ghi đồng ý (mục 8.2).
7. Ý kiến của trẻ từ đủ 07 tuổi (Điều 24 Luật 91/2025/QH15). Văn bản đồng ý có cam kết "Tôi sẽ giải thích cho con biết về OGK trước khi cài"; trẻ được thông báo khi agent khởi động (NT1) và có trang "Ứng dụng này ghi nhận gì về em". Mã hiện chưa có bước ghi nhận ý kiến hoặc sự đồng ý của chính trẻ; nhóm chốt giữ phạm vi này cho đồ án và ghi là hướng phát triển.

## 10. Quyền của trẻ (NT5, minh bạch hai chiều)

1. Quyền biết mình đang được hỗ trợ: biểu tượng khay luôn hiện; thông báo xuất hiện mỗi lần khởi động; có trang "Ứng dụng này ghi nhận gì về em" (`dashboard/src/child/ChildApp.tsx::Privacy`) và bản chính sách dành cho trẻ `docs/PRIVACY_CHO_EM.md`.
2. Quyền xem cùng bộ báo cáo phụ huynh xem: `routers/child.py::report` dùng chung `report_service.build_report` với dashboard phụ huynh (`test_reports_shared_csv_pdf`). Trẻ mở trang của mình bằng mã đăng nhập một lần, không cần mật khẩu (bảng `child_login_codes`, mục 4.14).
3. Quyền xem luật hiện tại, biết ai đã đổi luật và đổi lúc nào: `routers/child.py::child_audit` và `services/audit.py::friendly_text` (ví dụ "Thứ Năm 12/11, Mẹ đổi giờ chơi ngày thường từ 60 phút thành 90 phút, cuối tuần từ 90 phút thành 120 phút."). Trẻ không thấy IP và các dòng đăng nhập của phụ huynh.
4. Quyền xin thêm giờ và báo chặn nhầm, luôn nhận được phản hồi: yêu cầu đi từ Tray qua `ipc/local_api.py` tới `POST /device/requests`; phụ huynh bắt buộc trả lời kèm lời nhắn (`RequestDecisionIn.message` tối thiểu 1 ký tự); phản hồi về Tray qua lệnh `request_update`.
5. Quyền biết vì sao bị chặn và ai đặt luật: `dns/matcher.py::Decision.reason`, `apps/app_controller.py::AppVerdict.reason`, trang giải thích cục bộ và thông báo Tray (NT4).
6. Quyền luôn liên hệ được trợ giúp: danh sách miễn chặn NT6 (`services/safelist.py`) được tra trước mọi luật chặn; màn hình khóa luôn hiển thị các số 111, 112, 113, 114, 115.
7. Trang của trẻ chỉ đọc dữ liệu của chính trẻ: `child_id` lấy từ phiên, không lấy từ URL (`test_child_view_reads_only_own_data`).

## 11. Không chia sẻ với bên thứ ba (C3)

- Dữ liệu chỉ truyền giữa máy của trẻ và máy chủ OGK do gia đình hoặc nhóm tự vận hành, qua TLS 1.2 trở lên có ghim chứng chỉ.
- Dashboard không tải tài nguyên nào từ bên ngoài: CSP `default-src 'self'` (`server/app/main.py`), phông chữ được đóng gói qua `@fontsource` và `assets/fonts`, không analytics, không báo lỗi từ xa (`tests/unit/test_forbidden.py::test_dashboard_has_no_external_resources`, `test_server_security.py::test_security_headers`).
- Ngoại lệ kỹ thuật duy nhất ra Internet: agent chuyển tiếp truy vấn DNS (chỉ tên miền) tới DNS thượng nguồn cấu hình trong `agent_config.json` (mặc định `1.1.1.1`, `8.8.8.8`), việc mà mọi máy tính vốn làm khi truy cập mạng. OGK không gửi kèm định danh của trẻ. Phụ huynh có thể đổi sang DNS của nhà mạng hoặc router.
- Bảng phân loại tên miền và thư viện `tldextract` chạy ngoại tuyến, không tải danh sách từ mạng.

## 12. Biện pháp bảo vệ kỹ thuật

Phần này tóm tắt; chi tiết ở `docs/THREATMODEL.md`.

- Mật khẩu băm bằng Argon2id; khóa tạm 15 phút sau 5 lần đăng nhập sai; hỗ trợ TOTP.
- Cookie `HttpOnly; Secure; SameSite=Lax`; phiên lưu phía máy chủ; CSRF cho mọi thao tác ghi.
- Trường nhạy cảm mã hóa AES-256-GCM; token và mã lưu dạng băm SHA-256.
- Chính sách ký bằng Ed25519; agent ghim chứng chỉ máy chủ.
- Lọc quyền sở hữu ở tầng truy vấn (chống IDOR).
- Token trên máy của trẻ được bảo vệ bằng DPAPI.
- Nhật ký kiểm toán chỉ ghi thêm.

## 13. Giới hạn đã biết

1. `devices.agent_version` và `policies.created_by` chỉ được ghi, chưa được hiển thị hay đọc ở đâu. Ảnh hưởng: mục đích đã nêu (hỗ trợ kỹ thuật, biết ai phát hành phiên bản) chưa được dùng trên giao diện. Quyết định: giữ trong lược đồ để phục vụ kiểm toán và hỗ trợ kỹ thuật; có thể hiển thị trên giao diện ở bản nâng cấp.
2. Chưa có chức năng xóa tài khoản phụ huynh (chức năng xóa hồ sơ trẻ đã có, mục 8.2). Ảnh hưởng: bảng `parents` và nhật ký mức phụ huynh được giữ đến khi người vận hành xóa thủ công. Đề xuất: thêm API xóa tài khoản (cơ chế cascade đã có sẵn trong lược đồ).
3. `agent.log` đã được xoay vòng (1 MB, tối đa 3 bản) nhưng không theo hạn 90 ngày và không bị "xóa toàn bộ" xóa. Ảnh hưởng: tên ứng dụng có thể còn trong log cũ. Đề xuất: xóa log khi nhận lệnh `wipe`, hoặc lọc tên ứng dụng khỏi log.
4. Khi xóa hồ sơ trẻ trong lúc máy của trẻ đang tắt, máy không nhận được lệnh xóa bộ đệm ngay lập tức. Ảnh hưởng: bộ đệm cục bộ còn trên máy trong thời gian máy chưa kết nối lại; khi máy bật lại có mạng và nhận phản hồi `401` từ máy chủ đã ghim chứng chỉ, `runtime.on_revoked` tự động xóa token, chính sách lưu đệm, hàng đợi sự kiện chưa gửi và đưa agent về trạng thái chưa ghép đôi (`test_removed_device_returns_to_unpaired_and_can_repair`), chỉ giữ bộ đếm giờ hôm nay để tránh đặt lại hạn mức nếu ghép lại trong ngày.
5. `uninstall_verifier` trên agent là bản băm mật khẩu tại thời điểm ghép đôi; đổi mật khẩu sau đó không cập nhật giá trị này. Ảnh hưởng: gỡ cài đặt ngoại tuyến vẫn dùng mật khẩu cũ. Đề xuất: gửi bản băm mới qua lệnh khi phụ huynh đổi mật khẩu.
6. Mọi tiến trình chạy dưới tài khoản của trẻ đọc được `ipc/tray_token` (cần để Tray hoạt động). Các thao tác ghi gửi yêu cầu và ghép đôi (`/requests/*`, `/pair`) đã được giới hạn tần suất sliding-window (`10 lần/60 giây` trong `ipc/local_api.py`, kiểm chứng bằng `test_local_api_rejects_bad_token_and_rate_limits_requests`). Ảnh hưởng còn lại: tiến trình độc hại dưới tài khoản trẻ hoặc kẻ lạm dụng vẫn có thể giả nhịp `/tray/beat` (`icon_visible=true`) để đánh lừa cơ chế giám sát biểu tượng F5.9. Đề xuất: xem `docs/THREATMODEL.md`, T09 và T13.
7. ACL của `C:\ProgramData\OGK` là lớp bảo vệ duy nhất cho `agent.db` và `token.bin` trước tài khoản của trẻ (đã thử trên máy ảo, đọc bị từ chối). Ảnh hưởng: nếu trẻ có tài khoản Admin hoặc ACL bị sửa, rủi ro T07 và T08 quay lại. Đề xuất: giữ tài khoản của trẻ là tài khoản chuẩn.
8. Chưa ghi nhận ý kiến của chính trẻ khi ghép đôi. Ảnh hưởng: xem mục 9. Quyết định: giữ phạm vi hiện tại (thông báo cho trẻ theo NT1 và cam kết của phụ huynh), ghi là hướng phát triển.

## 14. Đối chiếu với mã và kiểm thử

- Lược đồ sự kiện có đúng 7 cột dữ liệu và 2 cột kỹ thuật, `type` đúng 9 loại: `tests/unit/test_server_security.py::test_event_schema_has_exactly_seven_data_columns`.
- Agent ghi sự kiện tối thiểu và từ chối URL: `tests/unit/test_filtering.py::test_event_recorder_minimal_schema_and_no_urls`.
- Máy chủ chống trùng bằng `idem_key` và từ chối `subject` dạng URL: `tests/unit/test_server_security.py::test_event_ingest_idempotent_and_rejects_urls`.
- Đồng bộ ngoại tuyến không tạo bản ghi trùng: `tests/integration/test_04_07_offline_pin.py::test_4_offline_buffer_then_sync_without_duplicates`.
- Cột mã hóa không lưu bản rõ: `tests/unit/test_server_security.py::test_encrypted_columns_not_plaintext_in_db`, `test_aes_gcm_roundtrip_and_tamper`.
- Argon2id: `tests/unit/test_server_security.py::test_argon2id_hash_and_verify`.
- Bắt buộc đồng ý trước khi tạo mã ghép đôi: `tests/unit/test_server_security.py::test_pairing_requires_consent`; mã hết hạn và chỉ dùng một lần: `test_pairing_code_expiry_and_single_use`.
- Lưu trữ 90 ngày: `tests/unit/test_retention_audit.py::test_retention_purges_older_than_90_days`.
- Xóa toàn bộ trên máy chủ và agent: `tests/integration/test_06_wipe_reports.py::test_6_wipe_server_and_agent`.
- Trẻ xem cùng bộ báo cáo: `tests/integration/test_06_wipe_reports.py::test_reports_shared_csv_pdf`.
- Trẻ chỉ đọc dữ liệu của mình; phụ huynh B không đọc được dữ liệu của phụ huynh A: `tests/integration/test_05_idor.py::test_child_view_reads_only_own_data`, `test_parent_b_cannot_access_parent_a`.
- Nhật ký chỉ ghi thêm, có giá trị cũ và mới, có câu dễ hiểu cho trẻ: `tests/unit/test_retention_audit.py::test_audit_has_no_update_or_delete_api`, `test_policy_change_audited_with_old_new_and_friendly_text`.
- Không có biểu tượng khay thì không thu thập và tự dừng: `tests/unit/test_filtering.py::test_no_collection_without_tray_icon`, `tests/unit/test_agent_policy_tokens.py::test_tray_watchdog_relaunch_then_self_stop`.
- Không có API giám sát (tiêu đề cửa sổ, phím, màn hình, clipboard), không tài nguyên ngoài, không commit bí mật: `tests/unit/test_forbidden.py::test_agent_and_server_have_no_surveillance_apis`, `test_dashboard_has_no_external_resources`, `test_no_secrets_committed`.
- Header bảo mật (CSP chỉ cho phép `self`): `tests/unit/test_server_security.py::test_security_headers`.
- Bộ đệm chính sách bị sửa thì chuyển sang chính sách dự phòng thận trọng, không thoát kiểm soát: `tests/integration/test_privacy_hardening.py::test_tampered_cache_falls_back_to_conservative_policy`.
- Xóa toàn bộ giữ nhật ký và xóa yêu cầu chưa gửi của trẻ: `tests/integration/test_privacy_hardening.py::test_wipe_keeps_audit_and_clears_unsent_child_text`.
- Ghép lại cùng máy thì thu hồi thiết bị cũ (mục đích của `devices.fingerprint`): `tests/integration/test_privacy_hardening.py::test_repair_same_machine_revokes_old_device`.
- `tray_token` nằm riêng trong thư mục `ipc`: `tests/integration/test_privacy_hardening.py::test_tray_token_in_separate_ipc_folder`.
- Xóa hồ sơ trẻ cần gõ đúng tên và nhập mật khẩu: `tests/integration/test_privacy_hardening.py::test_delete_child_profile_requires_name_and_password`.
- Refresh token hết hạn sau 90 ngày (`devices.refresh_expires_at`): `tests/integration/test_p5_and_hardening.py::test_refresh_token_expires_after_90_days`.
- Vai trò admin chỉ thấy số đếm, không thấy dữ liệu cá nhân: `tests/integration/test_p5_and_hardening.py::test_admin_role_overview_without_personal_data`.
- Chính sách hết hạn (P5): `tests/integration/test_p5_and_hardening.py::test_p5_fail_closed_limited_keeps_rules_but_opens_education`, `test_p5_fail_open_disables_all_enforcement`.
- API cục bộ từ chối token sai và giới hạn tần suất gửi yêu cầu/ghép đôi: `tests/unit/test_minh_realtime_ipc.py::test_local_api_rejects_bad_token_and_rate_limits_requests`.
- Thiết bị bị thu hồi (401) tự xóa bộ đệm cục bộ và quay về trạng thái chưa ghép đôi: `tests/integration/test_device_revoked.py::test_removed_device_returns_to_unpaired_and_can_repair`.
- Ảnh đại diện bỏ EXIF, mã hóa AES-GCM và bị xóa khi xóa dữ liệu: `tests/integration/test_avatar.py`.

---

## 15. Phụ lục: Phiên bản dành cho trẻ đọc ("OGK ghi nhận gì về em?")

*(Nội dung đồng bộ với tệp riêng [`docs/PRIVACY_CHO_EM.md`](PRIVACY_CHO_EM.md) và trang "Ứng dụng này ghi nhận gì về em" trong giao diện của trẻ.)*

### Chào em!

Đây là trang nói cho em biết OGK làm gì trên máy tính của em. OGK là bạn đồng hành giúp bố mẹ và em cùng dùng máy tính hợp lý. OGK **không lén lút**. Em luôn thấy biểu tượng con cú OGK ở góc dưới màn hình. Nếu biểu tượng không hiện được, OGK sẽ tự dừng và không ghi gì cả.

### Những gì OGK có ghi

- Tên ứng dụng em mở (ví dụ: Scratch, Google Chrome).
- Tên trang web em vào — chỉ tên trang chính thôi (ví dụ: `olm.vn`).
- Em dùng bao lâu và lúc nào (ví dụ: 30 phút, buổi chiều).
- Những điều em gửi cho bố mẹ (ví dụ: xin thêm giờ, báo trang bị chặn nhầm, báo đã làm xong nhiệm vụ).

### Những gì OGK không ghi

- Tin nhắn của em.
- Chữ em gõ trên bàn phím.
- Hình ảnh màn hình của em.
- Trang cụ thể em đang đọc bên trong một trang web.
- Bài làm, tài liệu, email của em.
- Những gì em sao chép (copy).

### OGK giữ thông tin bao lâu và ai được xem

- Thông tin dùng máy được giữ **90 ngày** (khoảng 3 tháng) rồi tự xóa.
- Bố mẹ cũng có thể xóa hết bất cứ lúc nào. Khi đó, máy tính sẽ xóa luôn phần lưu tạm trên máy em và em sẽ thấy dòng thông báo trong trang **"Luật của em"**.
- Chỉ bố mẹ và em xem được. OGK **không** gửi thông tin của em cho bất kỳ ai khác bên ngoài.

### Quyền của em

1. **Xem mọi thứ bố mẹ xem về em:** Bấm vào biểu tượng OGK để mở *"Màn hình của em"* và trang *"Hôm nay em đã dùng gì"*.
2. **Xin thêm giờ:** Khi cần thêm 15 hoặc 30 phút (ví dụ đang làm dở bài tập), em gửi yêu cầu cho bố mẹ. Bố mẹ luôn có lời trả lời gửi lại cho em.
3. **Báo chặn nhầm:** Khi em nghĩ một trang học tập bị tạm nghỉ nhầm, em bấm *"Em nghĩ trang này bị chặn nhầm"*. Bố mẹ luôn xem và trả lời em.
4. **Biết luật là gì và ai đã đổi luật:** Em xem ở trang *"Luật của em và ai đã đổi"* để biết hạn mức và thời điểm bố mẹ điều chỉnh luật.
5. **Biết lý do khi bị tạm nghỉ:** Mọi lần ứng dụng hoặc trang web tạm nghỉ, OGK luôn giải thích rõ vì sao và ai đặt luật đó.
6. **Luôn được an toàn khi cần giúp đỡ:** Em luôn có thể mở trang Tổng đài Quốc gia bảo vệ trẻ em (`tongdai111.vn`) và các cổng học tập của trường. Kể cả khi máy đang khóa tạm nghỉ, màn hình vẫn luôn hiện rõ các số khẩn cấp: **111** (Bảo vệ trẻ em), **112** (Cứu nạn), **113** (Công an), **114** (Cứu hỏa) và **115** (Cấp cứu).

Nếu em có câu hỏi, em cứ hỏi bố mẹ nhé! Hỏi và cùng trao đổi với bố mẹ là điều rất tốt.
