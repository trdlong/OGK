# Đặc tả giao thức OGK (P1–P5)

Tài liệu này mô tả giao thức giữa ba thành phần của OGK: **OGK-Server** (FastAPI), **OGK-Agent** (Windows) và **Dashboard** (React), cùng API cục bộ giữa Agent và Tray UI. Mọi endpoint, trường dữ liệu và giới hạn dưới đây được đối chiếu trực tiếp với mã nguồn (không suy đoán). Chỗ nào mã khác đặc tả hoặc còn chưa chắc chắn được đánh dấu **[KHÁC ĐẶC TẢ]** hoặc **[CHƯA CHẮC]** và tổng hợp ở mục 9 (9.1 là các điểm đã sửa trong mã, 9.2–9.3 là giới hạn còn lại).

Mã yêu cầu tham chiếu theo đề bài (P1–P5, F1–F5, NT1–NT6). Bảng đối chiếu đầy đủ: `docs/TRACEABILITY.md`. Lý do thiết kế: `docs/QUYET_DINH_THIET_KE.md` (QĐ5, QĐ6, QĐ8).

**Nguồn đối chiếu chính**

| Nội dung | Tệp |
|---|---|
| Tiền tố API, middleware CSRF/rate limit/kích thước, header bảo mật | `server/app/main.py` |
| Endpoint | `server/app/routers/auth.py`, `parent.py`, `device.py`, `child.py` |
| Trường và giới hạn của request | `server/app/schemas/__init__.py` |
| Thân chính sách, `DEFAULT_SETTINGS`, phát hành | `server/app/services/policy_service.py` |
| Ghép đôi, token, lệnh | `server/app/services/device_service.py` |
| Lô sự kiện, idempotency | `server/app/services/event_service.py` |
| WebSocket hub | `server/app/services/ws_hub.py` |
| Chữ ký Ed25519, JSON chuẩn hóa | `server/app/security/signing.py` |
| Xác thực phiên/thiết bị, chống IDOR | `server/app/security/deps.py`, `sessions.py` |
| Tham số cấu hình | `server/app/config.py`, `agent/ogk_agent/config.py` |
| Client của agent | `agent/ogk_agent/sync/api_client.py`, `heartbeat.py`, `ws_client.py`, `offline_queue.py`, `pinning.py` |
| Kiểm tra chính sách phía agent | `agent/ogk_agent/core/policy.py` (`verify_envelope`) |
| Xử lý lệnh, áp chính sách, hết hạn | `agent/ogk_agent/runtime.py` |
| API cục bộ Agent ↔ Tray | `agent/ogk_agent/ipc/local_api.py` |
| Luồng mẫu thật | `tests/integration/test_01_03_sync.py`, `test_04_07_offline_pin.py`, `test_06_wipe_reports.py`, `test_p5_and_hardening.py` |
| Số đo độ trễ | `tests/results/m4/policy_latency_summary.md`, `tests/results/e2e_demo.txt`, `tests/results/pytest_output.txt` |

---

## 1. Tổng quan

### 1.1. Kênh truyền (F5.3)

- **HTTPS, TLS ≥ 1.2.** Server chạy Uvicorn với chứng chỉ ở `certs/server.crt` tại `https://localhost:8443` (cổng 8443, nghe `0.0.0.0`). Python ≥ 3.10 mặc định chỉ chấp nhận TLS ≥ 1.2 cho `PROTOCOL_TLS_SERVER`; agent đặt rõ `ctx.minimum_version = TLSv1_2` (`pinning.make_ssl_context`).
- **CA tự ký cho phòng lab.** `tools/gen_certs.py` sinh CA và chứng chỉ máy chủ (SAN gồm `localhost`, `127.0.0.1`, IP LAN) và ghi pin vào `certs/server_pin.txt`.
- **Ghim khóa công khai.** Agent lưu `pin_sha256` = SHA-256 (hex) của **SubjectPublicKeyInfo** (DER) của chứng chỉ máy chủ. Trình tự trong `open_pinned_socket()`:
  1. Mở TCP, **ưu tiên IPv4** (tránh trễ ~2 giây khi `localhost` phân giải `::1` trước — QĐ8).
  2. Bắt tay TLS. Nếu cấu hình có `ca_file` thì kiểm thêm chuỗi chứng chỉ và tên máy; nếu không, chỉ dựa vào pin.
  3. Lấy chứng chỉ máy chủ, tính SHA-256 của SPKI, so với pin. Sai → đóng socket, ném `PinMismatch`.
  4. Chỉ sau bước 3 mới gửi byte HTTP đầu tiên (có header `Authorization`) hoặc thông điệp WebSocket đầu tiên (có token).
- Hệ quả đã kiểm thử (`test_7_agent_rejects_mismatched_pin`): agent có pin sai **không tiêu hao mã ghép đôi**, vì request `/enroll` chưa hề được gửi.

### 1.2. Các kiểu xác thực

| Kiểu | Dùng cho | Cách mang | Hạn | Mã yêu cầu |
|---|---|---|---|---|
| Phiên phụ huynh | Dashboard (vai trò `parent`, `admin`) | Cookie `ogk_session` (`HttpOnly`, `Secure`, `SameSite=Lax`, `path=/`), cookie chỉ chứa mã ngẫu nhiên; server lưu SHA-256 trong bảng `sessions` | 12 giờ | F5.2 |
| Mã CSRF đồng bộ | Mọi `POST/PUT/PATCH/DELETE` dưới `/api/v1` dùng cookie | Header `X-CSRF-Token`, giá trị lấy từ trường `csrf_token` trong phản hồi `register`/`login`/`me`/`child/login` | Theo phiên | F5.2 |
| Token thiết bị | Agent | Header `Authorization: Bearer <access_token>`; server chỉ lưu SHA-256 | Access 15 phút; refresh 90 ngày, xoay vòng mỗi lần làm mới (xem 1.2.2) | F5.4 |
| Phiên trang của trẻ | Trang web của trẻ (vai trò `child-view`) | Cookie `ogk_session` như trên, tạo bằng mã dùng một lần do agent xin | Mã 2 phút; phiên 2 giờ | NT5, F5.6 |

#### 1.2.1. Phiên phụ huynh và CSRF

- Middleware trong `main.py` kiểm CSRF cho mọi phương thức `POST/PUT/PATCH/DELETE` có đường dẫn bắt đầu bằng `/api/v1`, **trừ** các tiền tố sau (so khớp `startswith`):
  - `/api/v1/auth/login`, `/api/v1/auth/register` (chưa có phiên),
  - `/api/v1/child/login` (chưa có phiên),
  - `/api/v1/enroll` và `/api/v1/device/` (xác thực bằng Bearer token, không dùng cookie).
- Không có phiên hợp lệ → `401 {"detail": "Phiên đăng nhập không hợp lệ."}`; có phiên nhưng thiếu/sai header → `403 {"detail": "Thiếu hoặc sai mã CSRF."}`. So sánh hằng thời gian (`constant_time_equals`).
- Đăng xuất (`POST /auth/logout`) hủy phiên **phía máy chủ** (`revoked = true`) rồi xóa cookie; endpoint này **không** được miễn CSRF.
- Đăng nhập sai 5 lần liên tiếp → tài khoản khóa 15 phút (`423`). Sai mã TOTP cũng tính là một lần sai.

#### 1.2.2. Token thiết bị

- `POST /enroll` trả `access_token` (`secrets.token_urlsafe(32)`, 43 ký tự) và `refresh_token` (`token_urlsafe(48)`, 64 ký tự), `expires_in = 900` giây.
- `POST /device/token/refresh` với `{device_id, refresh_token}` trả **cặp mới**; refresh token cũ mất hiệu lực ngay (server thay bản băm) → **xoay vòng**. Mỗi lần cấp, server đặt `devices.refresh_expires_at = now + 90 ngày` (`refresh_token_days`); quá hạn → `401 "Refresh token đã hết hạn (90 ngày). Hãy ghép đôi lại thiết bị."`. Vì hạn được gia hạn ở mỗi lần làm mới, một agent hoạt động bình thường (làm mới khoảng 15 phút/lần) không bao giờ chạm hạn; hạn 90 ngày chỉ chặn máy đã ngoại tuyến hoặc ngừng hoạt động quá 90 ngày.
- Agent (`ApiClient.call`) gặp `401` thì tự gọi refresh **một lần** rồi gửi lại request.
- Thu hồi thiết bị (phụ huynh xóa thiết bị, xóa hồ sơ trẻ, gỡ cài đặt hợp pháp, hoặc cùng máy được ghép đôi lại): `revoked = true`, xóa mọi access token, xóa bản băm và hạn refresh token → mọi request sau đó nhận `401 "Thiết bị đã bị thu hồi."` hoặc `"Access token không hợp lệ hoặc đã hết hạn."`; kết nối WebSocket đang mở bị đóng 4401 trong vòng ~30 giây (mục 2.6).
- **Ghép đôi lại cùng máy:** khi `/enroll` cho một trẻ mà trẻ đó đã có thiết bị chưa thu hồi với cùng `fingerprint` (ví dụ cài lại agent), server thu hồi bản ghi cũ và ghi kiểm toán `device.replaced` → dashboard không hiện hai thiết bị "ma" cho một máy.
- Phía agent, token được bảo vệ bằng DPAPI (`SecretStore`, F5.5).

#### 1.2.3. Phiên trang của trẻ (`child-view`)

1. Tray gọi API cục bộ `POST /child-web` → agent gọi `POST /api/v1/device/child-login-code` (Bearer) → server trả `code` (`token_urlsafe(24)`, 32 ký tự), hạn **120 giây**, dùng một lần, chỉ lưu SHA-256.
2. Agent trả cho Tray URL `https://localhost:8443/#/child/login?code=<code>`. Mã nằm **sau dấu `#`** nên trình duyệt không gửi lên server, không vào log truy cập (QĐ8).
3. Trang React đọc mã và gọi `POST /api/v1/child/login {"code": ...}` → server đánh dấu `used`, tạo phiên `child-view` hạn **2 giờ**, trả `csrf_token`.
4. Mọi endpoint `/child/*` lấy `child_id` **từ phiên**, không từ URL → không thể IDOR. Thao tác ghi duy nhất là `POST /child/tasks/{task_id}/report` (cần `X-CSRF-Token`).

### 1.3. Quy ước JSON

- Thân request/response là JSON UTF-8 (`Content-Type: application/json`). Agent gửi với `ensure_ascii=False`.
- Mọi lược đồ request kế thừa `Strict` (`extra="forbid"`): **trường lạ bị từ chối** với `422`.
- Thời điểm dạng chuỗi theo ISO 8601 UTC, độ chính xác giây, hậu tố `Z` (ví dụ `"2026-11-17T02:30:00Z"`).
- `server_time` và `ts` của sự kiện là **số thực epoch giây UTC** (ví dụ `1794882600.412`).
- `day` trong heartbeat là ngày địa phương `YYYY-MM-DD` theo giờ tin cậy của agent (UTC+7).
- Danh sách có phân trang (`/requests`, `/audit`) dùng tham số `page` (≥ 1) và `page_size` (1–100, mặc định 20), trả `{"items", "total", "page", "page_size"}`. Các danh sách khác có giới hạn cứng (`limit`) ở truy vấn.
- Tên miền phụ huynh nhập được chuẩn hóa: chữ thường, bỏ `http(s)://`, bỏ đường dẫn/cổng, bỏ `*.`, IDN → punycode (`normalize_domain_input`).
- Sự kiện chỉ mang **tên ứng dụng hoặc tên miền cấp hai** trong `subject`; server từ chối `subject` chứa `/`, `\`, `?`, `://`, `#`, `@` (NT2).
- Mọi phản hồi dưới `/api/v1` có `Cache-Control: no-store`; mọi phản hồi có CSP chỉ cho tải tài nguyên từ chính máy chủ (C3), `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `Strict-Transport-Security`.

### 1.4. Định dạng lỗi

Lỗi do mã OGK sinh ra luôn có dạng:

```json
{"detail": "Mã ghép đôi không đúng, đã hết hạn hoặc đã được dùng."}
```

Hai ngoại lệ về dạng của `detail`:

1. **Đăng nhập cần TOTP:** `detail` là đối tượng:
   ```json
   {"detail": {"message": "Nhập mã 6 số từ ứng dụng xác thực.", "totp_required": true}}
   ```
2. **Lỗi kiểm tra lược đồ Pydantic (`422`)** do FastAPI sinh: `detail` là **mảng** các lỗi (`type`, `loc`, `msg`, `input`…). Thông điệp của validator tự viết là tiếng Việt (ví dụ `"Value error, Lệnh không hợp lệ"`), còn lỗi kiểu/độ dài mặc định của Pydantic là tiếng Anh. **[KHÁC ĐẶC TẢ]** nhẹ — giới hạn đã ghi nhận, xem mục 9.2.

Agent (`ApiClient._raw`) chuyển mọi phản hồi ≥ 400 thành `ApiError(status, detail)`; nếu `detail` là đối tượng thì lấy trường `message`.

### 1.5. Mã trạng thái được dùng

| Mã | Ý nghĩa trong OGK | Ví dụ |
|---|---|---|
| 200 | Thành công | Hầu hết endpoint |
| 201 | Đã tạo | `POST /auth/register`, `POST /children`, `POST /children/{id}/pairing`, `POST /children/{id}/tasks`, `POST /device/requests` |
| 400 | Dữ liệu hợp lệ về kiểu nhưng sai nghiệp vụ | Mã ghép đôi sai/hết hạn/đã dùng; chưa tick đồng ý; `consent_version` cũ; sai cụm `XOA DU LIEU`; gõ sai tên hồ sơ khi xóa hồ sơ trẻ; mã TOTP sai khi bật; quá 20 hồ sơ trẻ |
| 401 | Chưa xác thực / hết hạn | Thiếu/sai cookie phiên; thiếu/sai/hết hạn access token; refresh token sai hoặc quá 90 ngày; sai email/mật khẩu; cần TOTP; mã đăng nhập của trẻ hết hạn |
| 403 | Đã xác thực nhưng không được phép | Sai/thiếu CSRF; sai mật khẩu xác nhận lại (ghép đôi, xóa dữ liệu, xóa hồ sơ trẻ, tạm nghỉ, gỡ cài đặt, tắt TOTP, đổi mật khẩu); sai vai trò (`child-view` gọi API phụ huynh và ngược lại; không phải `admin` gọi `/admin/overview`) |
| 404 | Không tìm thấy **hoặc không thuộc về bạn** (chống IDOR — không tiết lộ ID có tồn tại) | `owned_child`, `owned_device`, yêu cầu/nhiệm vụ/lệnh của phụ huynh khác; chưa có chính sách |
| 409 | Xung đột trạng thái | Email đã đăng ký; TOTP đã bật; yêu cầu/nhiệm vụ đã được trả lời; trẻ chưa có thiết bị khi gửi lệnh |
| 413 | `Content-Length` > 1 000 000 byte | `{"detail": "Dữ liệu gửi lên quá lớn."}` |
| 422 | Sai lược đồ / sai chính sách mật khẩu | Trường lạ, sai kiểu, vượt giới hạn; email sai định dạng; mật khẩu < 10 ký tự; `subject` trông như URL trong `wrong_block`; `ids` không phải mảng ≤ 100 số nguyên ở `/device/commands/ack` |
| 423 | Tài khoản phụ huynh đang tạm khóa | Sau 5 lần đăng nhập sai |
| 429 | Vượt giới hạn tần suất | Toàn cục 600/phút/IP; `/auth/*`, `/enroll`, `/child/login` 20/phút/IP |

Ngoài API: đường dẫn không phải API trả `index.html` của dashboard; nếu chưa có bản build thì `503`. API cục bộ của agent dùng thêm `502`/`503` (mục 6).

---

## 2. Bảng endpoint

Tất cả đường dẫn REST có tiền tố **`/api/v1`**. Cột "Xác thực": **—** = công khai; **Phiên P** = cookie phiên vai trò `parent`/`admin`; **Phiên C** = cookie phiên vai trò `child-view`; **Bearer** = access token thiết bị; **CSRF** = cần header `X-CSRF-Token`.

### 2.1. Auth — `server/app/routers/auth.py` (prefix `/auth`)

| Phương thức | Đường dẫn | Xác thực | Mục đích | Mã YC |
|---|---|---|---|---|
| POST | `/auth/register` | — (rate limit auth) | Đăng ký, tự đăng nhập, trả `csrf_token` (201) | F5.1, F5.2 |
| POST | `/auth/login` | — (rate limit auth) | Đăng nhập (mật khẩu + TOTP nếu đã bật), khóa 15 phút sau 5 lần sai | F5.1, F5.2 |
| POST | `/auth/logout` | Phiên P hoặc C + CSRF | Hủy phiên phía máy chủ, xóa cookie | F5.2 |
| GET | `/auth/me` | — (đọc cookie nếu có) | Trạng thái đăng nhập; chưa đăng nhập vẫn trả 200 với `authenticated: false` | F5.2 |
| POST | `/auth/change-password` | Phiên P + CSRF | Đổi mật khẩu (cần mật khẩu cũ), đăng xuất các trình duyệt khác | F5.1 |
| POST | `/auth/totp/setup` | Phiên P + CSRF | Sinh bí mật TOTP (chưa bật), trả `secret`, `otpauth_uri` | F5.1 |
| POST | `/auth/totp/enable` | Phiên P + CSRF | Bật TOTP sau khi nhập đúng mã | F5.1 |
| POST | `/auth/totp/disable` | Phiên P + CSRF | Tắt TOTP (cần mật khẩu) | F5.1 |

### 2.2. Parent — `server/app/routers/parent.py` (không prefix)

| Phương thức | Đường dẫn | Xác thực | Mục đích | Mã YC |
|---|---|---|---|---|
| GET | `/meta` | — | Nội dung + phiên bản văn bản đồng ý, nhãn nhóm, mẫu lịch, danh sách NT6, số khẩn cấp, cụm xác nhận xóa | P1, NT6, F3.4 |
| GET | `/children` | Phiên P | Danh sách trẻ kèm thiết bị, quota hôm nay, số yêu cầu chờ | F4.1 |
| POST | `/children` | Phiên P + CSRF | Tạo hồ sơ trẻ (tối đa 20), phát hành chính sách mặc định v1 (201) | F4.1, F2.4 |
| GET | `/children/{child_id}` | Phiên P | Chi tiết một trẻ | F4.1, F5.6 |
| PATCH | `/children/{child_id}` | Phiên P + CSRF | Sửa tên, năm sinh, ảnh đại diện | F4.1, F4.4 |
| POST | `/children/{child_id}/pairing` | Phiên P + CSRF | Ghi bản ghi đồng ý, phát mã ghép đôi 8 ký tự (201) | **P1**, F4.5 |
| DELETE | `/devices/{device_id}` | Phiên P + CSRF | Gỡ thiết bị: thu hồi token | F5.4 |
| GET | `/children/{child_id}/policy` | Phiên P | Cài đặt chính sách hiện hành, phiên bản, phiên bản từng thiết bị đã xác nhận | F4.2 |
| PUT | `/children/{child_id}/policy` | Phiên P + CSRF | Lưu chính sách → phiên bản mới, ký Ed25519, đẩy `policy_update` qua WS | F4.2, F4.3, F4.4, F1.x, F2.x, P5 |
| POST | `/children/{child_id}/commands` | Phiên P + CSRF | Lệnh khẩn `lock` / `unlock` / `add_time` tới mọi thiết bị của trẻ | **P3**, F4.2 |
| GET | `/commands/{command_id}` | Phiên P | Trạng thái lệnh (`pending`/`acked`/`expired`) | P3 |
| GET | `/requests` | Phiên P | Danh sách yêu cầu của trẻ (lọc `status`, `child_id`, phân trang) | NT3 |
| POST | `/requests/{request_id}/decision` | Phiên P + CSRF | Duyệt/từ chối yêu cầu, bắt buộc có lời nhắn | NT3, F1.4 |
| GET | `/children/{child_id}/report` | Phiên P | Báo cáo JSON (`days` 1–90, mặc định 7) | F3.2, NT5 |
| GET | `/children/{child_id}/report.csv` | Phiên P | Xuất CSV báo cáo tuần | F3.6 |
| GET | `/children/{child_id}/report.pdf` | Phiên P | Xuất PDF báo cáo tuần | F3.6 |
| GET | `/children/{child_id}/tasks` | Phiên P | Danh sách nhiệm vụ thưởng giờ | F1.7 |
| POST | `/children/{child_id}/tasks` | Phiên P + CSRF | Giao nhiệm vụ (201) | F1.7 |
| POST | `/tasks/{task_id}/decision` | Phiên P + CSRF | Duyệt nhiệm vụ đã báo xong → lệnh `add_time` | F1.7 |
| GET | `/audit` | Phiên P | Nhật ký kiểm toán (chỉ đọc; lọc `child_id`, tiền tố `action`; phân trang) | F4.4 |
| POST | `/settings/pause` | Phiên P + CSRF | Tạm nghỉ của phụ huynh 0–120 phút (0 = tắt), phát hành lại chính sách mọi trẻ | F4.6 |
| POST | `/children/{child_id}/wipe` | Phiên P + CSRF | Xóa toàn bộ dữ liệu của trẻ trên server + gửi lệnh `wipe` tới agent (giữ hồ sơ, thiết bị, chính sách) | F3.4 |
| POST | `/children/{child_id}/delete` | Phiên P + CSRF | Xóa **hẳn** hồ sơ trẻ: báo agent xóa cache, thu hồi mọi thiết bị, xóa hồ sơ và mọi dữ liệu liên quan (cascade), kiểm toán `child.deleted` | F3.4, F4.1 |
| GET | `/children/{child_id}/wipe-status` | Phiên P | Thiết bị còn chờ xác nhận xóa | F3.4 |
| GET | `/admin/overview` | Phiên vai trò `admin` | Chỉ số vận hành tổng quát (đếm phụ huynh, trẻ, thiết bị đang hoạt động) — không trả dữ liệu cá nhân hay sự kiện | F5.6 |

### 2.3. Device / Agent — `server/app/routers/device.py` (không prefix)

| Phương thức | Đường dẫn | Xác thực | Mục đích | Mã YC |
|---|---|---|---|---|
| POST | `/enroll` | Mã ghép đôi trong thân (rate limit 20/phút/IP) | Đổi mã lấy `device_id`, token, khóa công khai, chính sách đã ký, bản băm gỡ cài đặt | **P1**, F4.3, F4.5 |
| POST | `/device/token/refresh` | `device_id` + refresh token trong thân | Cấp cặp token mới (xoay vòng) | F5.4 |
| POST | `/device/heartbeat` | Bearer | Báo trạng thái; nhận `policy_version`, `server_time`, lệnh chờ | **P2**, F1.5, F4.4 |
| POST | `/device/incidents` | Bearer | Báo sự cố ngay (ví dụ agent sắp tự dừng vì mất biểu tượng) | F5.9, F4.4 |
| GET | `/device/policy` | Bearer | Lấy gói chính sách mới nhất (`body` + `signature`) | **P2**, F4.3 |
| POST | `/device/events` | Bearer | Gửi lô ≤ 500 sự kiện với `idem_key` | **P4**, F3.1 |
| POST | `/device/commands/ack` | Bearer | Xác nhận đã thực hiện lệnh | P3 |
| POST | `/device/requests` | Bearer | Trẻ xin thêm giờ / báo chặn nhầm (201) | NT3, NT4 |
| GET | `/device/requests` | Bearer | 20 yêu cầu gần nhất của trẻ (cho Tray) | NT3 |
| POST | `/device/child-login-code` | Bearer | Cấp mã đăng nhập trang của trẻ (2 phút, một lần) | NT5 |
| POST | `/device/uninstall` | Bearer + mật khẩu phụ huynh (5 lần/5 phút/IP) | Gỡ hợp pháp: ghi kiểm toán, thu hồi thiết bị | F4.5 |
| WS | `/device/ws` | Access token trong **thông điệp đầu tiên** | Kênh lệnh khẩn và thông báo chính sách mới | **P3**, F4.2 |

### 2.4. Child-view — `server/app/routers/child.py` (prefix `/child`)

| Phương thức | Đường dẫn | Xác thực | Mục đích | Mã YC |
|---|---|---|---|---|
| POST | `/child/login` | Mã dùng một lần trong thân (rate limit 20/phút/IP) | Tạo phiên `child-view` 2 giờ | NT5, F5.6 |
| GET | `/child/me` | Phiên C | Tên, ảnh, người đặt luật, số liệu hôm nay, `time` (hạn mức hôm nay, thời gian còn lại — ưu tiên số máy của trẻ báo trong 15 phút, `from_device`), tóm tắt luật, tạm nghỉ | NT5, F3.3 |
| GET | `/child/report` | Phiên C | Cùng báo cáo 7 ngày phụ huynh xem | NT5, F3.3 |
| GET | `/child/audit` | Phiên C | 50 thay đổi gần nhất, diễn đạt lại dễ hiểu (bỏ `login.*`) | NT5, F4.4 |
| GET | `/child/requests` | Phiên C | 20 yêu cầu gần nhất và phản hồi | NT3 |
| GET | `/child/tasks` | Phiên C | 50 nhiệm vụ gần nhất | F1.7 |
| POST | `/child/tasks/{task_id}/report` | Phiên C + CSRF | Báo đã làm xong nhiệm vụ | F1.7 |

### 2.5. Meta / Health — `server/app/main.py`

| Phương thức | Đường dẫn | Xác thực | Mục đích | Mã YC |
|---|---|---|---|---|
| GET | `/health` | — | `{"status": "ok"}` | — |
| GET | `/openapi.json` | — | Lược đồ OpenAPI | Mục 5 (API có OpenAPI) |
| GET | `/docs` | — | Giao diện Swagger UI | Mục 5 |

Ngoài `/api/v1`: `GET /assets/*` (tệp tĩnh của dashboard) và `GET /{đường dẫn bất kỳ}` (trả `index.html` của SPA; `api/...` không khớp route nào → `404 {"detail": "Không tìm thấy."}`).

### 2.6. WebSocket

| Hướng | `type` | Trường | Ý nghĩa |
|---|---|---|---|
| Agent → Server | `auth` | `token` | Thông điệp đầu tiên, gửi **sau khi** kiểm pin. Bắt buộc là đối tượng JSON có `type == "auth"`, nếu không server đóng 4401 |
| Server → Agent | `hello` | `server_time`, `policy_version` | Đã xác thực; agent dùng `server_time` để chỉnh giờ tin cậy, và tải luật mới nếu `policy_version` lớn hơn bản đang có |
| Server → Agent | `command` | `command` = `{id, type, payload, created_at}` | Lệnh (gồm cả lệnh còn chờ ngay sau `hello`) |
| Server → Agent | `policy_update` | `version` | Có phiên bản chính sách mới; agent gọi `GET /device/policy` nếu `version` > phiên bản đang dùng |
| Agent → Server | `ack` | `ids` (mảng ≤ 100 số nguyên) | Đã thực hiện lệnh. `ids` sai kiểu → server bỏ qua thông điệp, **không** ngắt kết nối |
| Agent → Server | `ping` | — | Server trả `pong` |
| Server → Agent | `pong` | `server_time` | Trả lời `ping` |
| Server đóng | mã **4401** | — | (a) Không nhận được thông điệp đầu trong 10 giây, JSON hỏng, hoặc `type` khác `auth`; (b) token sai/hết hạn/thiết bị bị thu hồi lúc kết nối; (c) **kiểm lại định kỳ**: cứ 30 giây không nhận được thông điệp nào từ agent, server kiểm lại token và thiết bị, nếu token đã hết hạn (15 phút) hoặc thiết bị bị thu hồi thì đóng |

Hệ quả của (c): vì access token sống 15 phút, mỗi kết nối WebSocket bị đóng 4401 khoảng 15 phút một lần (trễ thêm tối đa ~30 giây); agent làm mới token rồi nối lại ngay (backoff bắt đầu từ 1 giây). Lệnh phát sinh trong khoảng nối lại vẫn nằm trong DB và được giao ngay sau `hello`. Thông điệp khác không phải đối tượng JSON được bỏ qua.

---

## 3. Mẫu JSON

Giá trị mẫu dùng tên miền dành riêng `*.example`. Token và chữ ký được rút gọn bằng `…` (độ dài thật ghi trong chú thích); không phải giá trị đo/sinh thật.

### 3.1. Đăng ký và đăng nhập (F5.1, F5.2)

`POST /api/v1/auth/register`

```json
{"email": "me.na@ogk.example", "password": "MatKhauThu@2026", "display_name": "Mẹ"}
```

Giới hạn: `email` 3–254 ký tự và khớp `^[^@\s]+@[^@\s]+\.[^@\s]+$`; `password` ≥ 10 ký tự (kiểm ở `validate_password_policy`), ≤ 256; `display_name` 1–60, mặc định `"Bố/mẹ"`.

Phản hồi `201` (đồng thời đặt cookie `ogk_session`):

```json
{
  "csrf_token": "Jx0mA9…(43 ký tự)…",
  "role": "parent",
  "child_id": null,
  "parent": {"id": 1, "email": "me.na@ogk.example", "display_name": "Mẹ", "totp_enabled": false, "pause_until": null}
}
```

`POST /api/v1/auth/login`

```json
{"email": "me.na@ogk.example", "password": "MatKhauThu@2026", "totp": null}
```

`totp` tùy chọn, tối đa 10 ký tự. Thành công: `200` với thân giống phản hồi đăng ký.

Tài khoản đã bật TOTP nhưng chưa gửi mã → `401`:

```json
{"detail": {"message": "Nhập mã 6 số từ ứng dụng xác thực.", "totp_required": true}}
```

Dashboard hiện ô nhập mã rồi gửi lại `{"email": ..., "password": ..., "totp": "492817"}`.

Sai mật khẩu → `401 {"detail": "Email hoặc mật khẩu không đúng."}`. Lần sai thứ 5 → `423 {"detail": "Nhập sai 5 lần. Tài khoản tạm khóa 15 phút."}`; trong thời gian khóa → `423 {"detail": "Tài khoản tạm khóa do nhập sai nhiều lần. Thử lại sau 09:45."}` (giờ Việt Nam).

`GET /api/v1/auth/me` khi chưa đăng nhập:

```json
{"authenticated": false, "role": null, "child_id": null, "parent": null, "csrf_token": ""}
```

### 3.2. Tạo mã ghép đôi kèm đồng ý (P1)

Bước 0: dashboard gọi `GET /api/v1/meta` để hiện nội dung đồng ý (rút gọn):

```json
{
  "consent_text": "Tôi là cha/mẹ hoặc người giám hộ hợp pháp của trẻ. Tôi đồng ý cài OGK … Tôi sẽ giải thích cho con biết về OGK trước khi cài.",
  "consent_version": "2026.1",
  "category_labels": {"education": "Giáo dục", "...": "..."},
  "schedule_templates": {"school_day": "…48 ký tự…", "weekend": "…", "all": "111…111"},
  "safe_domains": ["tongdai111.vn", "moet.gov.vn", "chinhphu.vn"],
  "emergency_numbers": [{"number": "111", "label": "Tổng đài bảo vệ trẻ em"}, {"number": "112", "label": "Cứu nạn, cứu hộ"}],
  "wipe_confirm_text": "XOA DU LIEU"
}
```

`POST /api/v1/children/1/pairing` (header `X-CSRF-Token`)

```json
{"password": "MatKhauThu@2026", "consent_accepted": true, "consent_version": "2026.1"}
```

Kiểm tra theo thứ tự: trẻ thuộc phụ huynh (`404`) → `consent_accepted` (`400 "Cần đồng ý với nội dung trước khi tạo mã ghép đôi."`) → `consent_version` khớp server (`400 "Nội dung đồng ý đã thay đổi, vui lòng tải lại trang."`) → mật khẩu (`403`).

Phản hồi `201`:

```json
{"code": "K7QM4XRT", "expires_at": "2026-11-17T02:40:00Z", "ttl_seconds": 600}
```

Server đã ghi bảng `consents` (`parent_id`, `child_id`, `consent_version`, `text_sha256` = SHA-256 của văn bản, `ip`, `created_at`) và dòng kiểm toán `consent.given`. Mã gồm 8 ký tự từ bảng `ABCDEFGHJKMNPQRSTUVWXYZ23456789` (bỏ 0/O/1/I/L), chỉ lưu SHA-256; mật khẩu được băm Argon2id thành `uninstall_verifier` gắn với mã.

### 3.3. Agent ghép đôi — `POST /api/v1/enroll` (P1)

Request (không có Bearer):

```json
{
  "code": "K7QM4XRT",
  "fingerprint": "9c1d4e…(64 ký tự hex = SHA-256 của \"ogk:\" + MachineGuid)…",
  "device_name": "Máy tính của con",
  "agent_version": "1.0.0"
}
```

Giới hạn: `code` đúng 8 ký tự (server bỏ khoảng trắng/gạch nối, đổi chữ hoa); `fingerprint` 8–200; `device_name` ≤ 80; `agent_version` ≤ 20. Mã sai/hết hạn/đã dùng → `400` cùng một thông báo (không cho biết lý do cụ thể).

Phản hồi `200`:

```json
{
  "device_id": "3f2b9c1e-7a4d-4e8b-9c0f-2d6a5b8e1f47",
  "child_id": 1,
  "access_token": "q8ZrT1…(43 ký tự)…",
  "refresh_token": "Hn4vXk…(64 ký tự)…",
  "expires_in": 900,
  "policy_public_key": "kM2y…(44 ký tự base64 = khóa công khai Ed25519 dạng raw 32 byte)…=",
  "policy": {
    "body": {
      "app_groups": {"education": {"budget_min": null}, "entertainment": {"budget_min": null},
                     "games": {"budget_min": 45}, "social": {"budget_min": 0}},
      "apps": {"allow": [], "assign": [], "block": []},
      "child_id": 1,
      "domain_categories": {"edu.vn": "education", "olm.vn": "education", "youtube.com": "entertainment",
                            "facebook.com": "social", "roblox.com": "games", "...": "..."},
      "emergency_numbers": [["111", "Tổng đài bảo vệ trẻ em"], ["112", "Cứu nạn, cứu hộ"], ["113", "Công an"],
                            ["114", "Cứu hỏa"], ["115", "Cấp cứu"]],
      "eye_break": {"enabled": true, "interval_min": 20},
      "issued_at": "2026-11-17T02:28:41Z",
      "offline": {"expiry_days": 7, "mode": "fail_closed_limited"},
      "pause_until": null,
      "policy_id": 1,
      "quota": {"weekday_min": 90, "weekend_min": 150},
      "rule_owner": "Mẹ",
      "safe_domains": ["tongdai111.vn", "moet.gov.vn", "chinhphu.vn"],
      "schedule": ["111111111111111111111111111111111111111111111111", "… 7 chuỗi, mỗi chuỗi 48 ký tự …"],
      "timezone_offset_min": 420,
      "version": 1,
      "web": {"allow": [], "block": [], "safesearch": true, "school_portals": [],
              "categories": {"education": "allow", "entertainment": "allow", "social": "block",
                             "games": "budget", "inappropriate": "block", "uncategorized": "allow"}}
    },
    "signature": "Vt1c…(88 ký tự base64 = chữ ký Ed25519 64 byte)…=="
  },
  "uninstall_verifier": "$argon2id$v=19$m=65536,t=3,p=4$…(muối)…$…(băm)…",
  "server_time": 1794882600.412,
  "heartbeat_seconds": 60
}
```

Ghi chú: thân chính sách ở trên là `DEFAULT_SETTINGS` (QĐ4) vì trẻ vừa tạo. `uninstall_verifier` là chuỗi băm Argon2id của `passlib` với `memory_cost=65536` (64 MiB), `time_cost=3`, `parallelism=4` (`server/app/security/passwords.py`).

Agent lưu `device_id`, `child_id`, `policy_pubkey`, `uninstall_verifier`, `last_sync_ts = server_time`, rồi gọi `apply_envelope(policy)` (mục 4.3).

Nếu trẻ này đã có một thiết bị chưa thu hồi cùng `fingerprint`, server thu hồi thiết bị cũ (kiểm toán `device.replaced`) trước khi tạo `device_id` mới.

### 3.4. Làm mới token — `POST /api/v1/device/token/refresh`

```json
{"device_id": "3f2b9c1e-7a4d-4e8b-9c0f-2d6a5b8e1f47", "refresh_token": "Hn4vXk…(64 ký tự)…"}
```

```json
{"access_token": "Zp0sW2…(43 ký tự)…", "refresh_token": "aL7eQm…(64 ký tự, MỚI)…", "expires_in": 900}
```

Sai/đã xoay vòng/thiết bị bị thu hồi → `401 {"detail": "Refresh token không hợp lệ hoặc thiết bị đã bị thu hồi."}`. Quá 90 ngày kể từ lần cấp gần nhất → `401 {"detail": "Refresh token đã hết hạn (90 ngày). Hãy ghép đôi lại thiết bị."}`.

### 3.5. Heartbeat — `POST /api/v1/device/heartbeat` (P2)

Request (`Authorization: Bearer …`):

```json
{
  "policy_version": 3,
  "state": "active",
  "used_today_sec": 1520,
  "remaining_sec": 3880,
  "day": "2026-11-17",
  "agent_version": "1.0.0",
  "acked_commands": [41],
  "incidents": [
    {"type": "policy_rejected", "reason": "bad_signature", "version": 4, "at": 1794882550}
  ]
}
```

Giới hạn: `policy_version` ≥ 0; `state` ≤ 16 ký tự (agent gửi `active` | `grace` | `locked` | `paused` | `unpaired`); `used_today_sec` 0–172 800; `remaining_sec` −86 400…172 800; `day` ≤ 10; `acked_commands` ≤ 100 phần tử; `incidents` ≤ 50 phần tử. Server chỉ ghi các sự cố có `type` thuộc `{clock_tamper, agent_self_stop, policy_rejected, policy_expired, tray_missing, admin_user_warning, uninstall}` vào **nhật ký kiểm toán** (`incident.<type>`, chỉ giữ giá trị vô hướng, cắt 500 ký tự), không vào bảng `events`.

Phản hồi:

```json
{
  "policy_version": 4,
  "server_time": 1794882660.087,
  "commands": [
    {"id": 42, "type": "add_time", "payload": {"minutes": 15, "by": "Mẹ"}, "created_at": "2026-11-17T02:30:55Z"}
  ],
  "heartbeat_seconds": 60
}
```

`commands` là tối đa 50 lệnh trạng thái `pending` của thiết bị, sắp theo `id`. `heartbeat_seconds` do server quyết định; agent dùng làm chu kỳ heartbeat kế tiếp sau khi kẹp vào khoảng 10–300 giây (`runtime.on_heartbeat`). Server lưu `last_seen`, `state`, `used_today_sec`, `remaining_sec`, `policy_version_ack` và cập nhật bảng `daily_usage` (giữ giá trị lớn nhất trong ngày).

### 3.6. Lấy chính sách — `GET /api/v1/device/policy` (P2)

Phản hồi là **gói chính sách** cùng dạng trường `policy` ở 3.3:

```json
{"body": {"version": 4, "child_id": 1, "policy_id": 9, "quota": {"weekday_min": 60, "weekend_min": 150}, "…": "…"},
 "signature": "pR9a…(88 ký tự base64)…=="}
```

Chưa có chính sách → `404 {"detail": "Chưa có chính sách."}`.

### 3.7. Lô sự kiện — `POST /api/v1/device/events` (P4)

```json
{
  "events": [
    {"idem_key": "6f0c3a52-8d1e-4b7a-a0f4-3c9e2b1d7e65", "ts": 1794880800.125, "type": "app_stop",
     "subject": "minecraft.exe", "duration_sec": 1260, "policy_id": 9},
    {"idem_key": "b2e47d10-5c39-4f8e-9a61-0d7f3e8c2a14", "ts": 1794881100.0, "type": "domain_query",
     "subject": "olm.vn", "duration_sec": 300, "policy_id": 9},
    {"idem_key": "d91a6c03-2f84-4e5b-8b27-6a0e1c9f4d38", "ts": 1794881400.5, "type": "blocked_domain",
     "subject": "facebook.com", "duration_sec": 0, "policy_id": 9}
  ]
}
```

Giới hạn: tối đa 500 sự kiện/lô (agent gửi lô 200; server trả 422 thì agent chia đôi lô để tìm và bỏ đúng sự kiện sai định dạng, các sự kiện khác vẫn được gửi); `idem_key` 8–64 ký tự (agent dùng UUID4); `subject` ≤ 120; `duration_sec` 0–86 400. Agent **không** gửi `device_id`/`child_id`: server lấy từ token nên không giả mạo được. Chín loại hợp lệ (F3.1): `app_start`, `app_stop`, `domain_query`, `blocked_app`, `blocked_domain`, `quota_warning`, `locked`, `unlock_request`, `override_granted`.

Phản hồi (mỗi `idem_key` nằm đúng một danh sách):

```json
{
  "accepted": ["6f0c3a52-8d1e-4b7a-a0f4-3c9e2b1d7e65", "b2e47d10-5c39-4f8e-9a61-0d7f3e8c2a14"],
  "duplicate": ["d91a6c03-2f84-4e5b-8b27-6a0e1c9f4d38"],
  "rejected": []
}
```

- `duplicate`: `idem_key` đã có trong DB hoặc lặp lại trong cùng lô → bỏ qua, **không đếm trùng**.
- `rejected`: loại sự kiện không hợp lệ hoặc `subject` trông như URL.
- Agent xóa khỏi hàng đợi cục bộ **cả ba** danh sách (`offline_queue.flush_queue`).

### 3.8. Lệnh khẩn và các loại lệnh (P3)

Phụ huynh gửi `POST /api/v1/children/1/commands`:

```json
{"type": "add_time", "minutes": 15}
```

`type` ∈ `{lock, unlock, add_time}`; `minutes` 1–240, mặc định 15 (chỉ dùng cho `add_time`); `scope` ∈ `{day, keep}`, mặc định `day` (chỉ dùng cho `unlock`); `delay_sec` ∈ `{0, 60}`, mặc định 0 (chỉ dùng cho `lock`). Phản hồi:

```json
{"command_ids": [42], "delivered_live": ["3f2b9c1e-7a4d-4e8b-9c0f-2d6a5b8e1f47"]}
```

`delivered_live` = thiết bị đang có kết nối WebSocket lúc gửi (không có nghĩa là đã thực hiện; xem `GET /commands/{id}`). Trẻ chưa có thiết bị → `409`.

`GET /api/v1/commands/42` → `{"id": 42, "status": "acked", "acked_at": "2026-11-17T02:30:56Z"}`.

Dạng lệnh tới agent (qua WS `{"type": "command", "command": …}` hoặc mảng `commands` của heartbeat) — `command_dict()`:

| `type` | Ai tạo | `payload` mẫu | Agent làm gì (`runtime.handle_command`) |
|---|---|---|---|
| `lock` | `POST /children/{id}/commands` | `{"by": "Mẹ"}`; `{"by": "Mẹ", "delay_sec": 60}` | `enforcer.lock_now()` — khóa ngay, báo Tray. Có `delay_sec`: `enforcer.lock_soon()` — đếm ngược 60 giây rồi khóa |
| `unlock` | `POST /children/{id}/commands` | `{"by": "Mẹ", "scope": "day"}` | `day`: mở khóa **đến hết hôm nay** (giờ địa phương). `keep`: chỉ gỡ khóa, hạn mức và lịch vẫn áp dụng; hết giờ thì chuyển sang màn hình hết giờ. Cả hai ghi `override_granted` |
| `add_time` | `POST /children/{id}/commands`; duyệt yêu cầu `more_time`; duyệt nhiệm vụ | `{"minutes": 15, "by": "Mẹ"}`; `{"minutes": 15, "by": "Mẹ", "request_id": 7}`; `{"minutes": 15, "by": "Mẹ", "task_id": 3}` | Cộng phút thưởng, gỡ khóa thủ công, ghi `override_granted` |
| `wipe` | `POST /children/{id}/wipe` (lưu DB); `POST /children/{id}/delete` (chỉ đẩy WS, `id = 0`) | `{}` | Xóa hàng đợi sự kiện, bộ đếm, cache yêu cầu, thông báo (giữ chính sách và token) |
| `request_update` | `POST /requests/{id}/decision` | Toàn bộ `request_dict` (xem 3.10) | Cập nhật cache yêu cầu, hiện lời nhắn của phụ huynh trên Tray |
| `policy_update` | **Server hiện không tạo lệnh loại này** | — | Gọi `GET /device/policy`. Thông báo chính sách mới thực tế đi bằng thông điệp WS riêng `{"type": "policy_update", "version": N}` (mục 2.6) |

Sau mỗi lệnh, agent lưu trạng thái cưỡng chế và **đánh thức nhịp quyết định ngay** (`_wake.set()`), không chờ hết nhịp 1 giây — nhờ vậy khóa/mở khóa hiển thị trên Tray trong vài chục mili giây (mục 8).

Ví dụ đầy đủ một lệnh:

```json
{"id": 43, "type": "lock", "payload": {"by": "Mẹ"}, "created_at": "2026-11-17T02:31:10Z"}
```

Xác nhận qua REST `POST /api/v1/device/commands/ack`:

```json
{"ids": [42, 43]}
```

→ `{"ok": true}`. Lệnh `wipe` được ack thì server đặt `pending_wipe = false` cho thiết bị. `ids` không phải mảng, dài hơn 100, hoặc chứa phần tử không phải số nguyên (kể cả `true/false`) → `422 {"detail": "Danh sách id lệnh không hợp lệ."}`.

### 3.9. WebSocket — `wss://localhost:8443/api/v1/device/ws` (P3)

Trình tự thông điệp của một phiên (mỗi dòng là một khung văn bản JSON):

```text
Agent  → {"type": "auth", "token": "q8ZrT1…(access token)…"}
Server → {"type": "hello", "server_time": 1794882600.951, "policy_version": 9}
Server → {"type": "command", "command": {"id": 42, "type": "add_time", "payload": {"minutes": 15, "by": "Mẹ"}, "created_at": "2026-11-17T02:30:55Z"}}
Agent  → {"type": "ack", "ids": [42]}
Server → {"type": "policy_update", "version": 5}
Agent  → {"type": "ping"}
Server → {"type": "pong", "server_time": 1794882630.004}
```

- Thông điệp đầu không có `"type": "auth"`, token sai/hết hạn, hoặc không có thông điệp đầu trong 10 giây → server đóng với mã **4401**. Agent thấy `4401` thì gọi `refresh` trước lần nối lại.
- Trong phiên, cứ 30 giây không nhận được thông điệp nào, server kiểm lại token/thiết bị và đóng 4401 nếu token đã hết hạn hoặc thiết bị bị thu hồi.
- `ack` có `ids` sai kiểu bị bỏ qua, kết nối vẫn giữ.
- Agent không gửi `ping` ứng dụng; nó dùng ping/pong ở tầng giao thức WebSocket của thư viện `websockets` (`ping_interval=20`, `ping_timeout=20`). Server vẫn hỗ trợ `ping` ứng dụng.

### 3.10. Yêu cầu của trẻ và quyết định của phụ huynh (NT3)

Agent gửi `POST /api/v1/device/requests` (Tray → API cục bộ → agent → server):

```json
{"kind": "more_time", "minutes": 15, "subject": "", "reason": "Em đang làm dở bài tập"}
```

`kind` ∈ `{more_time, wrong_block}`; `minutes` 0–60; `subject` ≤ 120 (với `wrong_block` là tên miền cấp hai, không được là URL); `reason` ≤ 200. Phản hồi `201` là `request_dict`:

```json
{"id": 7, "child_id": 1, "kind": "more_time", "minutes": 15, "subject": "", "reason": "Em đang làm dở bài tập",
 "status": "pending", "response_message": "", "created_at": "2026-11-17T02:35:02Z", "responded_at": null}
```

Phụ huynh `POST /api/v1/requests/7/decision`:

```json
{"approve": true, "message": "Mẹ đồng ý, con làm nốt bài nhé!", "minutes": 15}
```

`message` **bắt buộc** 1–300 ký tự; `minutes` 1–240 hoặc `null` (khi đó dùng số phút trẻ xin, mặc định 15). Đã trả lời rồi → `409`. Tác động phía server:

- `more_time` + đồng ý → lệnh `add_time` tới mọi thiết bị của trẻ.
- `wrong_block` + đồng ý → thêm `subject` vào `web.allow`, bỏ khỏi `web.block`, phát hành chính sách mới.
- Luôn gửi lệnh `request_update` (payload = `request_dict` đã cập nhật) để Tray hiện lời nhắn.

Phản hồi là `request_dict` với `status: "approved"`, `response_message`, `responded_at`.

### 3.11. Xóa toàn bộ dữ liệu (F3.4)

`POST /api/v1/children/1/wipe`

```json
{"password": "MatKhauThu@2026", "confirm_text": "XOA DU LIEU"}
```

Sai cụm xác nhận (so sánh sau `strip().upper()`) → `400`; sai mật khẩu → `403`. Phản hồi:

```json
{
  "deleted": {"events": 5, "daily_usage": 1, "child_requests": 1, "tasks": 0, "audit_log": 12},
  "devices_pending": ["3f2b9c1e-7a4d-4e8b-9c0f-2d6a5b8e1f47"]
}
```

Server ghi dòng kiểm toán `data.wipe` (không gắn `child_id`, không chứa dữ liệu của trẻ), đặt `pending_wipe = true`, gửi lệnh `wipe`. Theo dõi bằng `GET /children/1/wipe-status`:

```json
{"pending_devices": [{"id": "3f2b9c1e-7a4d-4e8b-9c0f-2d6a5b8e1f47", "name": "Máy tính của con"}]}
```

Khi agent ack lệnh `wipe`, danh sách về `[]` (`test_6_wipe_server_and_agent`).

### 3.12. Lưu chính sách — `PUT /api/v1/children/1/policy`

Thân là `PolicySettingsIn` (chỉ phần phụ huynh chỉnh được, xem bảng 4.1 nhóm A). Phản hồi:

```json
{"version": 5, "message": "Đã lưu — sẽ áp dụng trên máy của con trong vòng 1 phút."}
```

### 3.13. Gỡ cài đặt hợp pháp — `POST /api/v1/device/uninstall` (F4.5)

```json
{"password": "MatKhauThu@2026"}
```

Đúng → `{"ok": true}`, kiểm toán `device.uninstalled`, thiết bị bị thu hồi. Sai hoặc vượt 5 lần/5 phút/IP → `403 {"detail": "Mật khẩu phụ huynh không đúng."}` và kiểm toán `incident.uninstall_denied`. Ngoại tuyến: agent đối chiếu `uninstall_verifier` (Argon2id) cục bộ và xếp sự cố `{"type": "uninstall", "offline": true}` để báo khi có mạng.

### 3.14. Xóa hẳn hồ sơ trẻ — `POST /api/v1/children/1/delete`

```json
{"password": "MatKhauThu@2026", "confirm_name": "Na"}
```

`confirm_name` ≤ 40 ký tự, phải trùng tên hiển thị của hồ sơ (so sau `strip()`, phân biệt hoa thường) → sai `400 {"detail": "Hãy gõ đúng tên hồ sơ để xác nhận."}`; sai mật khẩu → `403`. Phản hồi `{"ok": true}`. Trình tự phía server:

1. Với mỗi thiết bị chưa thu hồi của trẻ: đẩy qua WebSocket (nếu đang kết nối) thông điệp `{"type": "command", "command": {"id": 0, "type": "wipe", "payload": {}}}` rồi thu hồi thiết bị.
2. Xóa hồ sơ; sự kiện, chính sách, bản ghi đồng ý, nhiệm vụ, yêu cầu… bị xóa theo khóa ngoại `ON DELETE CASCADE`.
3. Ghi một dòng kiểm toán `child.deleted` ở mức phụ huynh (`child_id = null`, không có tên trẻ).

Khác với `wipe` (3.11): lệnh `wipe` ở đây **không lưu DB** (id cố định `0`) nên thiết bị đang ngoại tuyến sẽ không nhận được; khi bật lại, mọi request của nó bị `401` vì đã bị thu hồi (xem mục 9).

### 3.15. Tổng quan quản trị — `GET /api/v1/admin/overview`

Chỉ phiên vai trò `admin` (vai trò khác → `403 "Chức năng này dành cho quản trị."`):

```json
{"parents": 3, "children": 5, "devices_active": 4}
```

Chỉ trả số đếm, không trả dữ liệu cá nhân của trẻ hay sự kiện sử dụng (F5.6, tối thiểu dữ liệu).

---

## 4. Gói chính sách (F4.3)

### 4.1. Các trường của `body`

`body` = phần phụ huynh chỉnh (nhóm A, kiểm tra bởi `PolicySettingsIn`) + phần server ghép thêm (nhóm B, `_build_body`). Toàn bộ `body` nằm dưới chữ ký.

**Nhóm A — phụ huynh chỉnh trên dashboard**

| Trường | Kiểu / giới hạn | Mặc định (`DEFAULT_SETTINGS`) | Ý nghĩa |
|---|---|---|---|
| `quota.weekday_min` | int 0–1440 | 90 | Hạn mức phút/ngày Thứ Hai–Thứ Sáu (F1.1) |
| `quota.weekend_min` | int 0–1440 | 150 | Hạn mức phút/ngày Thứ Bảy, Chủ Nhật |
| `schedule` | đúng 7 chuỗi × 48 ký tự `0/1` | 7 × `"1"*48` (không giới hạn khung giờ, QĐ4) | Lịch tuần, hàng 0 = Thứ Hai … hàng 6 = Chủ Nhật, mỗi ký tự = ô 30 phút; `1` = được dùng (F1.2) |
| `app_groups.<nhóm>.budget_min` | int 0–1440 hoặc `null` | `education`: null, `entertainment`: null, `games`: 45, `social`: 0 | Ngân sách phút/ngày theo nhóm; `null` = không giới hạn riêng (F1.6) |
| `apps.block[]` | ≤ 200 `AppRule` | `[]` | Ứng dụng bị chặn (F2.1) |
| `apps.allow[]` | ≤ 200 `AppRule` | `[]` | Ứng dụng luôn cho phép |
| `apps.assign[]` | ≤ 300 `AppRule` | `[]` | Gán ứng dụng vào nhóm ngân sách |
| `AppRule` | `name` 1–80 (chuyển chữ thường), `sha256` 64 hex hoặc null, `group` ≤ 30, `reason` ≤ 120 | — | Nhận diện ứng dụng theo tên tiến trình và/hoặc SHA-256 tệp (F2.2) |
| `web.categories` | map nhóm → `allow`/`block`/`budget`; nhóm ∈ `education, entertainment, social, games, inappropriate, uncategorized`; `inappropriate` **bắt buộc** `block` | education/entertainment/uncategorized: allow; social: block; games: budget; inappropriate: block | Hành động lọc web theo nhóm (F2.3, QĐ3) |
| `web.allow[]` / `web.block[]` | ≤ 500 tên miền mỗi danh sách, đã chuẩn hóa | `[]` | Danh sách riêng của phụ huynh |
| `web.safesearch` | bool | `true` | Bắt buộc SafeSearch / YouTube Restricted qua DNS (F2.5) |
| `web.school_portals[]` | ≤ 50 tên miền | `[]` | Cổng trường học, được hợp nhất vào danh sách luôn mở (NT6) |
| `web.path_block[]` | ≤ 200 luật dạng `ten-mien/tien-to` (chuẩn hóa: bỏ `http(s)://`, query, `#`; 422 nếu thiếu đường dẫn) | `[]` | F2.8 — chặn theo đường dẫn, CHỈ có tác dụng với HTTP thường khi agent bật proxy tùy chọn (`--http-proxy`, 127.0.0.1:8899, mặc định tắt). HTTPS qua proxy chỉ lọc theo tên máy trong `CONNECT`, không giải mã (`agent/ogk_agent/dns/http_proxy.py`; test `tests/integration/test_http_proxy.py`) |
| `offline.expiry_days` | int 1–60 | 7 | N ngày mất kết nối trước khi chính sách "hết hạn" (P5) |
| `offline.mode` | `fail_closed_limited` \| `fail_open` | `fail_closed_limited` | Hành vi khi hết hạn (P5, QĐ5) |
| `eye_break.enabled` | bool | `true` | Nhắc nghỉ mắt |
| `eye_break.interval_min` | int 10–120 | 20 | Chu kỳ nhắc (phút) |

**Nhóm B — server ghép thêm, phụ huynh không sửa trực tiếp**

| Trường | Ý nghĩa |
|---|---|
| `policy_id` | Khóa chính bản ghi `policies`; agent gắn vào mỗi sự kiện để truy được luật đang áp dụng |
| `child_id` | Trẻ sở hữu chính sách; agent so với `child_id` nhận lúc ghép đôi |
| `version` | Số phiên bản tăng dần theo trẻ (bắt đầu từ 1); dùng cho chống phát lại |
| `issued_at` | Thời điểm ký (ISO UTC). Agent **không** dùng trường này để tính hết hạn (xem P5) |
| `timezone_offset_min` | Cố định `420` (UTC+7); agent dùng để đổi giờ tin cậy UTC sang giờ địa phương cho quota/lịch |
| `rule_owner` | Tên hiển thị của phụ huynh, để Tray nói "Mẹ đã đặt luật…" (NT1) |
| `safe_domains` | Danh sách NT6 trong mã server (`tongdai111.vn`, `moet.gov.vn`, `chinhphu.vn`); agent luôn hợp nhất thêm bản trong mã của agent |
| `emergency_numbers` | Mảng `[số, nhãn]` (111–115) hiện trên màn hình khóa |
| `domain_categories` | Bảng phân loại tên miền → nhóm (đọc từ `server/data/categories.csv`, khoảng 210 dòng) |
| `pause_until` | Thời điểm hết "tạm nghỉ của phụ huynh" (ISO UTC) hoặc `null` (F4.6) |

Server lưu `body_json` và `signature`; `GET /children/{id}/policy` trả lại nhóm A (`policy_settings`) cho dashboard.

### 4.2. JSON chuẩn hóa và chữ ký

Hàm dùng chung (trùng khớp từng ký tự giữa `server/app/security/signing.py` và `agent/ogk_agent/core/policy.py`):

```python
json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
```

- `sort_keys=True`: khóa sắp theo thứ tự ở **mọi cấp** lồng nhau.
- `separators=(",", ":")`: không có khoảng trắng.
- `ensure_ascii=False` + mã hóa UTF-8: tiếng Việt giữ nguyên ký tự (không thành `\uXXXX`), nên cùng nội dung luôn ra cùng chuỗi byte.
- Thứ tự phần tử **mảng** được giữ nguyên (không sắp xếp).

Chữ ký: `signature = base64(Ed25519_sign(khóa_riêng, canonical_json(body)))` — chữ ký 64 byte, base64 chuẩn (88 ký tự). Khóa công khai gửi cho agent ở `/enroll` là 32 byte raw, base64 (44 ký tự). Khóa riêng sinh một lần, lưu `server/instance/policy_signing_key.pem` (PKCS#8, không đặt mật khẩu tệp).

### 4.3. Agent kiểm tra (`verify_envelope`, `apply_envelope`)

Mỗi khi nhận gói (từ `/enroll`, `GET /device/policy`, hoặc khi nạp cache lúc khởi động):

1. **Chữ ký:** giải base64 `signature`, dựng `Ed25519PublicKey` từ `policy_pubkey`, kiểm trên `canonical_json(body)`. Lỗi cấu trúc (`KeyError`, `ValueError`, `TypeError`) hoặc `InvalidSignature` → từ chối, lý do `bad_signature`.
2. **Đúng trẻ:** `body.child_id` phải bằng `child_id` lưu lúc ghép đôi → nếu không, `wrong_child`.
3. **Chống phát lại:** `body.version` phải **≥** phiên bản đang dùng (bằng = nhận lại chính nó, vô hại). Nhỏ hơn → `old_version`.

Khi hợp lệ: thay chính sách trong bộ nhớ, lưu gói vào kho cục bộ (`policy_envelope`), cập nhật bộ lọc DNS, xóa cache DNS; nếu phiên bản thay đổi thì báo Tray "Luật mới" và kích heartbeat ngay để server biết `policy_version_ack` mới.

Khi bị từ chối:

- **Giữ nguyên chính sách cũ** (không áp phần nào của gói mới).
- Thêm sự cố `{"type": "policy_rejected", "reason": "bad_signature|wrong_child|old_version", "version": <version trong gói hoặc -1>, "at": <epoch>}` vào hàng đợi `pending_incidents` (tối đa 50).
- Heartbeat kế tiếp mang sự cố trong `incidents` → server ghi nhật ký kiểm toán `incident.policy_rejected` (phụ huynh và trẻ đều xem được). Heartbeat thất bại thì sự cố được trả lại hàng đợi.
- Lúc khởi động, gói trong cache cũng được kiểm chữ ký (với `current_version = 0`); sai → sự cố với lý do `cache_bad_signature`… và agent dùng chính sách rỗng chỉ để hiển thị.

Đã kiểm thử: `test_policy_with_tampered_signature_rejected` (sửa `quota.weekday_min` thành 999 → bị từ chối, giữ giá trị cũ, server có `incident.policy_rejected`).

### 4.4. Vì sao chữ ký số thay cho HMAC (QĐ6)

- HMAC dùng **cùng một khóa** để tạo và kiểm tra. Muốn agent kiểm được thì khóa phải nằm trên máy trẻ; trẻ rành máy tính (mối đe dọa "chính trẻ là người tấn công" trong STRIDE) đọc được khóa là tự tạo được chính sách "hợp lệ" nới lỏng cho mình.
- Ed25519 là chữ ký bất đối xứng: server giữ khóa riêng, agent chỉ giữ **khóa công khai**. Lộ khóa công khai không giúp giả mạo chữ ký.
- Chữ ký chỉ bảo đảm toàn vẹn và nguồn gốc, không chống phát lại một gói cũ hợp lệ; vì vậy cần thêm kiểm `version` ≥ hiện tại.
- Ed25519 có chữ ký ngắn (64 byte), ký/kiểm nhanh, không cần tham số ngẫu nhiên khi ký (tránh lỗi nonce), có sẵn trong thư viện `cryptography`.

---

## 5. Sơ đồ tuần tự P1–P5

### 5.1. P1 — Ghép đôi và ghi nhận đồng ý

```mermaid
sequenceDiagram
    autonumber
    actor PH as Phụ huynh
    participant D as Dashboard
    participant S as OGK-Server
    participant A as OGK-Agent
    actor T as Trẻ / Tray
    PH->>D: Mở "Tạo mã ghép đôi"
    D->>S: GET /api/v1/meta
    S-->>D: consent_text, consent_version
    D->>PH: Hiện toàn văn nội dung đồng ý
    PH->>D: Tick đồng ý và nhập lại mật khẩu
    D->>S: POST /children/{id}/pairing (cookie + X-CSRF-Token)
    S->>S: Kiểm consent_accepted, consent_version, mật khẩu
    S->>S: Ghi consents (ai, lúc nào, IP, phiên bản, SHA-256 văn bản) + audit consent.given
    S->>S: Sinh mã 8 ký tự (lưu SHA-256, hạn 10 phút) + uninstall_verifier Argon2id
    S-->>D: 201 code, expires_at, ttl_seconds
    D->>PH: Hiện mã K7QM4XRT
    PH->>T: Nhập mã trên máy trẻ (Tray hoặc console)
    T->>A: POST 127.0.0.1/pair (X-OGK-Token)
    A->>S: TCP + bắt tay TLS 1.2+
    A->>A: Kiểm SHA-256 SPKI với pin
    alt Pin sai
        A-->>T: PinMismatch, chưa gửi request, mã chưa bị tiêu hao
    else Pin khớp
        A->>S: POST /enroll code, fingerprint, device_name, agent_version
        S->>S: Kiểm mã (đúng, chưa dùng, chưa hết hạn), đánh dấu đã dùng
        S->>S: Tạo Device, audit device.paired, cấp access 15 phút + refresh
        S-->>A: device_id, child_id, tokens, policy_public_key, policy (body + signature), uninstall_verifier, server_time
        A->>A: Lưu token (DPAPI), khóa công khai, verifier
        A->>A: verify_envelope rồi áp chính sách
        A->>S: Kích heartbeat ngay + mở WebSocket
        A-->>T: Thông báo "Đã ghép đôi"
    end
```

1. Phụ huynh mở chức năng tạo mã; dashboard lấy `consent_text` và `consent_version` từ `GET /meta` và hiện toàn văn **trước khi** tạo mã.
2. Phụ huynh tick đồng ý và nhập lại mật khẩu; dashboard gửi `POST /children/{id}/pairing` kèm cookie và `X-CSRF-Token`.
3. Server kiểm tra quyền sở hữu trẻ, cờ đồng ý, phiên bản văn bản, mật khẩu; ghi bản ghi đồng ý (Luật `91/2025/QH15` Điều 24; trước đây NĐ `13/2023`: ai, lúc nào, IP, phiên bản, SHA-256 văn bản) và dòng kiểm toán `consent.given`.
4. Server sinh mã 8 ký tự hạn 10 phút (chỉ lưu bản băm) và bản băm Argon2id của mật khẩu làm `uninstall_verifier`; trả mã cho dashboard.
5. Trẻ/phụ huynh nhập mã trên máy trẻ; Tray chuyển cho agent qua API cục bộ.
6. Agent mở TLS và **kiểm pin trước**; sai pin thì dừng, không gửi gì (mã vẫn dùng được với agent đúng).
7. Pin khớp: agent gửi `POST /enroll`. Server kiểm mã (sai/hết hạn/đã dùng → `400` cùng thông báo), đánh dấu đã dùng, tạo thiết bị, cấp token.
8. Server trả `device_id`, token, khóa công khai Ed25519, gói chính sách đã ký, `uninstall_verifier`, `server_time`.
9. Agent lưu bí mật bằng DPAPI, kiểm chữ ký chính sách rồi áp dụng, chạy heartbeat ngay và mở WebSocket.

### 5.2. P2 — Heartbeat và lệch phiên bản

```mermaid
sequenceDiagram
    autonumber
    participant A as OGK-Agent (SyncLoop)
    participant S as OGK-Server
    loop Mỗi heartbeat_seconds (mặc định 60 giây, kẹp 10–300), thử lại sau 15 giây nếu lỗi
        A->>S: POST /device/events (xả hàng đợi, nếu có)
        A->>S: POST /device/heartbeat policy_version=3, state, used_today_sec, remaining_sec, day, acked_commands, incidents
        S->>S: Lưu last_seen, state, policy_version_ack, daily_usage, ghi incidents vào audit
        S-->>A: policy_version=4, server_time, commands, heartbeat_seconds
        A->>A: Chỉnh giờ tin cậy theo server_time và RTT, lưu last_sync_ts, đặt chu kỳ = heartbeat_seconds
        A->>A: Thực hiện commands (bỏ qua id đã xử lý)
        opt Có lệnh vừa thực hiện
            A->>S: POST /device/commands/ack ids
        end
        alt policy_version server lớn hơn của agent
            A->>S: GET /device/policy
            S-->>A: body + signature (version 4)
            A->>A: verify_envelope (chữ ký, child_id, version >= 3)
            alt Hợp lệ
                A->>A: Áp chính sách v4, kích heartbeat ngay
                A->>S: POST /device/heartbeat policy_version=4
            else Bị từ chối
                A->>A: Giữ v3, thêm incident policy_rejected
            end
        end
        A->>S: POST /device/events (xả phần còn lại)
    end
```

1. Mỗi nhịp, agent xả hàng đợi sự kiện trước (P4), rồi gửi heartbeat có `policy_version` đang dùng, trạng thái, quota đã dùng/còn lại, ngày địa phương, các lệnh chưa ack được và sự cố đang chờ.
2. Server lưu trạng thái thiết bị (dashboard thấy "trực tuyến" nếu `last_seen` trong 150 giây hoặc đang có WS), cập nhật `daily_usage`, ghi sự cố vào nhật ký kiểm toán.
3. Server trả phiên bản chính sách mới nhất, `server_time` và tối đa 50 lệnh đang chờ.
4. Agent chỉnh giờ tin cậy theo `server_time` (chống chỉnh đồng hồ, ngưỡng 120 giây — M6), lưu `last_sync_ts` (mốc tính P5), xóa cờ "đã báo hết hạn" và đặt chu kỳ heartbeat kế tiếp bằng `heartbeat_seconds` của server (kẹp 10–300 giây).
5. Agent thực hiện các lệnh chưa xử lý và ack qua `POST /device/commands/ack`; ack lỗi thì gửi lại trong `acked_commands` ở heartbeat sau.
6. Nếu phiên bản của server lớn hơn, agent gọi `GET /device/policy`, kiểm gói (mục 4.3). Hợp lệ thì áp dụng và kích heartbeat ngay để server ghi `policy_version_ack`; bị từ chối thì giữ chính sách cũ và báo sự cố ở nhịp sau.
7. Lỗi mạng/lỗi server/sai pin: không làm chết luồng; nhịp kế tiếp sau 15 giây thay vì chu kỳ bình thường.

### 5.3. P3 — Lệnh khẩn qua WebSocket, heartbeat dự phòng, khử trùng theo `id`

```mermaid
sequenceDiagram
    autonumber
    actor PH as Phụ huynh
    participant D as Dashboard
    participant S as OGK-Server
    participant H as WebSocketHub
    participant A as OGK-Agent
    Note over A,S: Kết nối WS: TLS, kiểm pin, rồi mới gửi token
    A->>S: wss://…/api/v1/device/ws
    A->>S: {"type":"auth","token":"…"}
    alt type khác auth, token sai, hết hạn, hoặc quá 10 giây
        S--xA: Đóng mã 4401
        A->>S: POST /device/token/refresh
        A->>A: Chờ backoff 1, 2, 4 … 30 giây (+ ngẫu nhiên 0–0,5 giây) rồi nối lại
    else Hợp lệ
        S-->>A: {"type":"hello","server_time":…}
        S-->>A: Các lệnh pending (nếu có)
    end
    PH->>D: Bấm "Khóa ngay"
    D->>S: POST /children/{id}/commands {"type":"lock"}
    S->>S: Lưu Command id=43 (pending), audit command.lock
    S->>H: notify(device_id, command)
    S-->>D: command_ids [43], delivered_live
    alt WS đang mở
        H-->>A: {"type":"command","command":{"id":43,"type":"lock",…}}
        A->>A: id 43 chưa xử lý: khóa ngay, lưu vào processed_cmds
        A->>S: {"type":"ack","ids":[43]}
        S->>S: Command 43 = acked
    else WS mất
        Note over A: Tự nối lại theo backoff
        A->>S: POST /device/heartbeat (nhịp kế tiếp, tối đa 60 giây)
        S-->>A: commands [{"id":43,"type":"lock",…}]
        A->>A: Khóa ngay
        A->>S: POST /device/commands/ack {"ids":[43]}
    end
    opt Lệnh 43 đến lần nữa qua kênh còn lại
        A->>A: id 43 đã có trong processed_cmds: không thực hiện lại, vẫn ack
    end
    opt 30 giây không có thông điệp từ agent
        S->>S: Kiểm lại token và thiết bị
        S--xA: Đóng 4401 nếu token hết hạn hoặc thiết bị bị thu hồi
    end
```

1. Agent mở WebSocket qua socket TLS đã kiểm pin; token chỉ đi trong thông điệp đầu `{"type":"auth"}`. Sai `type`, token sai/hết hạn, hoặc quá 10 giây → server đóng 4401; agent gọi refresh rồi nối lại theo backoff lũy thừa 1→30 giây có nhiễu ngẫu nhiên.
2. Xác thực xong, server gửi `hello` (kèm `server_time` và `policy_version`) và mọi lệnh đang chờ.
3. Phụ huynh bấm khóa/mở khóa/+15 phút; server **lưu lệnh vào DB trước**, ghi kiểm toán, rồi nhờ hub đẩy qua WS (không chặn request).
4. WS đang mở: agent nhận lệnh, kiểm `id` chưa xử lý, thực hiện, đánh thức nhịp quyết định ngay, gửi `ack` → server đánh dấu `acked`.
5. WS mất: lệnh vẫn ở trạng thái `pending` và được giao ở heartbeat kế tiếp (đường dự phòng, tối đa một chu kỳ heartbeat, mặc định ~60 giây); agent ack qua REST.
6. Một lệnh có thể đến hai lần (WS và heartbeat). Agent giữ tập `processed_cmds` (lưu đĩa, 300 id gần nhất); lệnh trùng `id` không thực hiện lại nhưng vẫn ack (`test_3b_command_still_arrives_via_heartbeat_without_ws`).
7. Trong phiên, cứ 30 giây không có thông điệp nào từ agent, server kiểm lại token/thiết bị; token hết hạn (15 phút) hoặc thiết bị bị thu hồi → đóng 4401, agent làm mới token và nối lại (bước 1).

### 5.4. P4 — Hàng đợi ngoại tuyến và đồng bộ lô có idempotency key

```mermaid
sequenceDiagram
    autonumber
    participant R as EventRecorder
    participant Q as Hàng đợi SQLite cục bộ
    participant A as SyncLoop
    participant S as OGK-Server
    Note over R,Q: Mọi sự kiện ghi vào hàng đợi TRƯỚC, kể cả khi có mạng
    R->>Q: enqueue idem_key=UUID4, ts, type, subject, duration_sec, policy_id
    A->>S: POST /device/events
    S--xA: Mất mạng / server tắt
    A->>A: Giữ hàng đợi, vẫn áp chính sách cache và đếm giờ, thử lại sau 15 giây
    R->>Q: Tiếp tục đệm sự kiện
    Note over A,S: Có mạng trở lại
    A->>Q: peek_events(200)
    A->>S: POST /device/events lô 1 (≤ 200)
    S->>S: idem_key đã có? bỏ qua. Loại/subject sai? rejected. Còn lại ghi
    S-->>A: accepted [...], duplicate [], rejected []
    A->>Q: remove_events(accepted + duplicate + rejected)
    Note over A,S: Trường hợp phản hồi bị mất giữa đường
    A->>S: POST /device/events gửi lại đúng lô 1
    S-->>A: accepted [], duplicate [5 khóa], rejected []
    A->>Q: Xóa 5 khóa khỏi hàng đợi
    Note over S: Bảng events vẫn đúng 5 dòng, không đếm trùng
```

1. Mỗi sự kiện được ghi vào SQLite cục bộ ngay khi phát sinh, kèm `idem_key` UUID4 do agent sinh — không mất dữ liệu khi mất mạng hoặc agent bị tắt đột ngột.
2. Mất mạng: `flush_queue` bắt `OfflineError`, giữ nguyên hàng đợi; agent vẫn áp chính sách cache, vẫn đếm giờ, vẫn đệm sự kiện; heartbeat thử lại mỗi 15 giây.
3. Có mạng: agent gửi lần lượt các lô ≤ 200 sự kiện (tối đa 20 lô/nhịp), cả trước và sau heartbeat.
4. Server tra `idem_key` đã tồn tại (cả trong DB lẫn trong cùng lô) → `duplicate`; loại sai hoặc `subject` dạng URL → `rejected`; còn lại ghi và trả `accepted`.
5. Agent xóa khỏi hàng đợi mọi khóa thuộc cả ba danh sách.
6. Nếu phản hồi bị mất, agent gửi lại đúng lô cũ; server trả toàn bộ là `duplicate`, số dòng trong `events` không đổi (`test_4_offline_buffer_then_sync_without_duplicates`: 5 sự kiện → gửi lại → `accepted == []`, `duplicate` có 5 khóa, DB vẫn 5 dòng).

### 5.5. P5 — Chính sách hết hạn sau N ngày ngoại tuyến

```mermaid
sequenceDiagram
    autonumber
    participant A as OGK-Agent (tick mỗi 1 giây)
    participant C as ClockGuard (giờ tin cậy)
    participant E as Enforcer + DNS + Ứng dụng
    participant T as Tray
    participant S as OGK-Server
    Note over A,S: last_sync_ts = giờ tin cậy lúc heartbeat thành công gần nhất (hoặc server_time lúc enroll)
    S--xA: Mất kết nối kéo dài
    loop Mỗi nhịp
        A->>C: trusted_now()
        A->>A: offline_days = (trusted_now - last_sync_ts) / 86400
        alt offline_days <= offline.expiry_days (mặc định 7)
            A->>E: Áp chính sách cache bình thường
        else Hết hạn, chưa báo
            A->>A: _check_expiry thêm incident policy_expired (offline_days, mode) MỘT lần
            A->>T: Thông báo "Luật đã hết hạn" cho trẻ
        end
        alt Hết hạn và mode = fail_closed_limited (mặc định)
            A->>E: Giữ quota, lịch, bộ lọc của chính sách cache
            A->>E: DNS mở nhóm education kể cả khi chính sách đặt block hoặc budget
            A->>E: NT6 + cổng trường luôn mở (như mọi lúc)
            A->>T: status.expired = true
        else Hết hạn và mode = fail_open
            A->>E: Tắt khóa theo thời gian (state paused, lý do expired_open)
            A->>E: Tắt lọc DNS (chuyển tiếp thẳng lên DNS thượng nguồn) và tắt chặn ứng dụng
            A->>T: status.expired = true, state_text "Luật đã hết hạn — OGK tạm ngừng kiểm soát"
        end
    end
    Note over A,S: Có mạng trở lại
    A->>S: POST /device/heartbeat incidents [policy_expired]
    S->>S: Ghi audit incident.policy_expired (phụ huynh và trẻ xem được)
    S-->>A: server_time, policy_version
    A->>A: last_sync_ts mới, hết trạng thái hết hạn, xóa cờ đã báo, tải chính sách mới nếu lệch phiên bản
```

1. Mốc tính là `last_sync_ts`: giờ tin cậy (mốc server + `time.monotonic()`) lúc heartbeat thành công gần nhất, hoặc `server_time` lúc ghép đôi. Không dùng `issued_at` của chính sách và không dùng đồng hồ Windows, nên chỉnh giờ máy không làm sai số ngày.
2. Mỗi nhịp, `expired()` = đã ghép đôi **và** `offline_days > offline.expiry_days` (mặc định 7; phụ huynh chỉnh 1–60 trên trang Thời gian).
3. Lần đầu phát hiện hết hạn, `runtime._check_expiry()` báo **một lần**: thêm sự cố `{"type": "policy_expired", "offline_days": 8.0, "mode": "fail_closed_limited", "at": …}` vào hàng đợi sự cố và hiện thông báo "Luật đã hết hạn" trên Tray (nội dung theo chế độ, nhắc trẻ báo bố mẹ kiểm tra mạng).
4. **`fail_closed_limited` (mặc định, QĐ5):** enforcer tiếp tục áp quota, lịch và bộ lọc của chính sách cache; bộ lọc DNS mở nhóm `education` kể cả khi chính sách đặt `block`/`budget` (danh sách `web.block` riêng của phụ huynh vẫn được xét trước); NT6 và `school_portals` luôn mở như mọi lúc. Trẻ không thể "vượt rào" chỉ bằng cách rút dây mạng.
5. **`fail_open`:** `expired_fail_open()` đúng → enforcer trả trạng thái `paused` (lý do `expired_open`, bỏ cả khóa thủ công), DNS proxy chuyển tiếp mọi truy vấn lên DNS thượng nguồn không lọc, bộ chặn ứng dụng tắt. `/status` trả `state_text` "Luật đã hết hạn — OGK tạm ngừng kiểm soát" (không nhầm với tạm nghỉ của phụ huynh).
6. Phụ huynh: trong lúc mất kết nối, dashboard thấy thiết bị "ngoại tuyến" (không có `last_seen` trong 150 giây); khi có mạng lại, heartbeat mang sự cố lên và server ghi `incident.policy_expired` vào nhật ký kiểm toán. Phụ huynh chỉ biết chắc chính sách đã hết hạn **sau khi** máy kết nối lại — giới hạn tự nhiên của trạng thái ngoại tuyến.
7. Có mạng lại: heartbeat thành công cập nhật `last_sync_ts`, trạng thái hết hạn tự hết, cờ "đã báo" được xóa (lần hết hạn sau sẽ báo lại), agent tải chính sách mới nếu phiên bản lệch.
8. Kiểm thử: `tests/integration/test_p5_and_hardening.py` — `test_p5_fail_closed_limited_keeps_rules_but_opens_education` (giáo dục mở, mạng xã hội vẫn chặn, NT6 mở, sự cố chỉ báo một lần, có thông báo, server có `incident.policy_expired` sau khi kết nối lại) và `test_p5_fail_open_disables_all_enforcement` (trạng thái `paused`/`expired_open`, tắt lọc DNS và chặn ứng dụng).

---

## 6. API cục bộ Agent ↔ Tray (`agent/ogk_agent/ipc/local_api.py`)

### 6.1. Kênh và xác thực

- HTTP thuần (`ThreadingHTTPServer`) **chỉ nghe `127.0.0.1`**, cổng `local_api_port` = **47913** (cả chế độ dev và service). Máy khác trong mạng không gọi được.
- Mỗi lần agent khởi động sinh token mới `secrets.token_urlsafe(32)` và ghi tệp **`<thư mục dữ liệu>/ipc/tray_token`**, nội dung `{"port": 47913, "token": "…"}`. Ở chế độ service, chỉ thư mục con `ipc` cho nhóm Users **đọc** (để Tray chạy quyền người dùng lấy được token); phần còn lại của thư mục dữ liệu (token thiết bị, CSDL cục bộ) chỉ SYSTEM/Administrators đọc được (F5.5, F5.7).
- Mọi request phải có header **`X-OGK-Token`** đúng (so sánh `hmac.compare_digest`); sai → `401 {"detail": "Sai token cục bộ"}`.
- Thân request tối đa 16 KiB; JSON hỏng hoặc quá lớn → `400`.

### 6.2. Endpoint

| Phương thức | Đường dẫn | Thân request | Phản hồi | Ghi chú |
|---|---|---|---|---|
| GET | `/status?after=<id>` | — | `status_dict`: `paired`, `state`, `state_text`, `reason`, `reason_text`, `unlock_text` (khi khóa: máy mở lại lúc nào), `remaining_sec`, `grace_left`, `quota_min`, `used_sec`, `bonus_sec` (giờ cho thêm hôm nay), `warn_left_sec` (số giây tới lúc khóa, cho cửa sổ nhắc), `games_remaining_sec`, `rule_owner`, `policy_version`, `pause_until`, `online`, `expired`, `dns_error`, `dns_port`, `emergency_numbers`, `notifications` (id > `after`), `last_notification_id`, `requests` (5 gần nhất), `server_url`, `mode` | Tray hỏi định kỳ để hiện thời gian còn lại và thông báo |
| GET | `/requests` | — | `{"items": [...]}` (từ server, ngoại tuyến thì lấy cache) | Lịch sử yêu cầu |
| POST | `/tray/beat` | `{"idle_sec": 12.5, "session_locked": false, "icon_visible": true, "overlay_visible": false, "session_id": 2, "pid": 10234}` | `{"ok": true}` | Nhịp sống của Tray (mỗi 5 giây — QĐ15); dùng cho F1.3 (không đếm khi khóa phiên/rảnh) và F5.9 (mất biểu tượng 15 giây → mở lại Tray, 60 giây → ngừng thu và tự dừng). `session_id` là mã phiên Windows của Tray: nhịp từ tài khoản đang ở nền không được tính (QĐ25) |
| POST | `/requests/more-time` | `{"minutes": 15, "reason": "Em đang làm dở bài tập"}` | `{"ok": true, "queued": false, "request": {...}}` hoặc `{"ok": true, "queued": true}` khi ngoại tuyến | Chỉ chấp nhận 15 hoặc 30 phút (khác → `400`) |
| POST | `/requests/wrong-block` | `{"domain": "olm.vn", "reason": "Trang học của lớp em"}` | Như trên | Agent rút gọn về tên miền cấp hai trước khi gửi |
| POST | `/child-web` | `{}` | `{"url": "https://localhost:8443/#/child/login?code=…"}` hoặc `503` khi không kết nối được server | Mở trang web của trẻ (mục 1.2.3) |
| POST | `/pair` | `{"code": "K7QM4XRT"}` | `{"ok": true}`; đã ghép đôi → `409`; lỗi server/mạng → `502` | Chỉ dùng được **khi chưa ghép đôi** |

Đường dẫn khác → `404 {"detail": "Không có"}`.

### 6.3. Vì sao API cục bộ không thể nới lỏng chính sách

- Không có endpoint nào để cộng giờ, mở khóa, đổi quota/lịch, tắt lọc hay bật tạm nghỉ. Các tác động đó chỉ đến từ server: lệnh do phụ huynh đã đăng nhập (cookie + CSRF) tạo, giao qua kênh TLS đã ghim; hoặc chính sách có chữ ký Ed25519 mà agent kiểm trước khi áp.
- "Xin thêm giờ" chỉ **tạo yêu cầu** gửi phụ huynh; giờ chỉ được cộng khi phụ huynh duyệt (lệnh `add_time` từ server).
- `/tray/beat` chỉ báo trạng thái hiển thị/rảnh/khóa phiên. Báo sai `session_locked`/`idle_sec` chỉ làm agent **không đếm giờ** trong lúc máy thật sự đang khóa/rảnh — đây là giới hạn đã biết của chế độ dev (QĐ15); ở chế độ service agent kết hợp thêm thông báo WTS của Windows. `icon_visible = false` chỉ khiến agent ngừng thu dữ liệu và tự dừng (F5.9), không nới lỏng luật.
- `/pair` bị khóa sau khi đã ghép đôi (`409`), nên không thể ghép máy sang tài khoản khác qua API cục bộ.
- Token đổi mỗi lần khởi động. Tệp `ipc/tray_token` cố ý cho tài khoản người dùng (kể cả trẻ) đọc được, vì vậy an toàn **không** dựa vào việc giữ bí mật token này: mọi tiến trình có token cũng chỉ có quyền ở **mức của trẻ**. Token thiết bị (dùng với server) nằm ngoài thư mục `ipc` và không đọc được bằng quyền người dùng.

---

## 7. Tham số thời gian và giới hạn

| Tham số | Giá trị | Nơi đặt trong mã | Mã YC |
|---|---|---|---|
| Chu kỳ heartbeat | 60 giây, cộng một nhịp ngay khi máy đổi trạng thái hoặc vừa làm lệnh của bố mẹ (server quyết định qua `heartbeat_seconds`; agent kẹp 10–300 giây) | `Settings.heartbeat_seconds = 60`; `runtime.on_heartbeat` đặt `sync.interval`; giá trị khởi đầu `SyncLoop(interval=60.0)` | P2 |
| Thử lại heartbeat khi lỗi/ngoại tuyến | 15 giây | `SyncLoop(offline_retry=15.0)` | P2, P4 |
| Backoff nối lại WebSocket | 1 → 2 → 4 → … tối đa 30 giây, + ngẫu nhiên 0–0,5 giây; về 1 giây sau khi nối thành công | `WsClient.run`, `max_backoff = 30.0` | P3 |
| Ping tầng giao thức WS (agent) | 20 giây, timeout 20 giây | `ws_client._session` | P3 |
| Chờ thông điệp xác thực WS | 10 giây, quá hạn đóng 4401 | `device_ws` | P3 |
| Kiểm lại token/thiết bị trên WS | Sau mỗi 30 giây không nhận thông điệp; hết hạn/thu hồi → đóng 4401 | `device_ws` (`timeout=30`) | P3, F5.4 |
| Access token thiết bị | 15 phút | `access_token_minutes = 15` | F5.4 |
| Refresh token | 90 ngày kể từ lần cấp gần nhất (gia hạn mỗi lần xoay vòng) | `refresh_token_days = 90`, `devices.refresh_expires_at`, `device_service.refresh` | F5.4 |
| Mã ghép đôi | 10 phút, dùng một lần | `pairing_minutes = 10` | P1 |
| Mã đăng nhập trang của trẻ | 2 phút (120 giây), dùng một lần | `device.child_login_code` | NT5 |
| Phiên phụ huynh | 12 giờ | `session_hours = 12` | F5.2 |
| Phiên `child-view` | 2 giờ | `child.child_login` (`hours=2`) | NT5 |
| Hết hạn chính sách khi ngoại tuyến | Mặc định 7 ngày (1–60), mặc định `fail_closed_limited` | `OfflineIn`, `DEFAULT_SETTINGS["offline"]` | P5 |
| Ngưỡng phát hiện chỉnh đồng hồ | 120 giây | `clock_threshold_seconds = 120` | F1.5, M6 |
| Nhịp quyết định của agent | 1 giây; lệnh từ phụ huynh đánh thức nhịp ngay (không chờ hết 1 giây) | `tick_seconds = 1.0`, `runtime._wake` | F1.3, F4.2 |
| Quét ứng dụng | 2 giây | `app_scan_seconds = 2.0` | F2.1 |
| Không thao tác thì không đếm | 300 giây | `idle_limit_seconds = 300` | F1.3 |
| Mất biểu tượng Tray → mở lại / tự dừng | 15 giây / 60 giây | `tray_beat_timeout`, `tray_stop_timeout` | F5.9 |
| Ân hạn trước khi khóa vì hết quota | 60 giây (cảnh báo 10/5/1 phút) | `enforcer.GRACE_SECONDS`, QĐ7 | F1.4 |
| Thiết bị coi là trực tuyến trên dashboard | `last_seen` trong 150 giây hoặc đang có WS | `parent._device_dict` | F4.2 |
| Gộp `domain_query` | ≤ 1 sự kiện / tên miền cấp hai / 5 phút | `events.domain_seen` | NT2, QĐ9 |
| Lưu trữ dữ liệu | 90 ngày (sự kiện, `daily_usage`, yêu cầu, nhiệm vụ, lệnh, nhật ký kiểm toán) | `retention_days = 90`, `jobs/retention.py` | F3.4 |
| Rate limit `/auth/*` | 20 yêu cầu/phút/IP | `rate_limit_auth_per_min = 20` | F5.1 |
| Rate limit `/enroll`, `/child/login` | 20/phút/IP (dùng chung bộ đếm auth, khóa riêng `enroll:` / `child:`) | `device.enroll`, `child.child_login` | P1, NT5 |
| Rate limit toàn cục | 600 yêu cầu/phút/IP cho mọi `/api/v1/*` | `rate_limit_global_per_min = 600` | Mục 6.5 |
| Thử mật khẩu gỡ cài đặt | 5 lần / 5 phút / IP | `ctxless_limiter_allow(limit=5, window=300)` | F4.5 |
| Khóa tài khoản phụ huynh | Sau 5 lần sai liên tiếp, khóa 15 phút | `login_max_failures = 5`, `lockout_minutes = 15` | F5.1 |
| Kích thước request tối đa | 1 000 000 byte (`Content-Length`) | `max_body_bytes` | Mục 6.5 |
| Lô sự kiện | Server ≤ 500/lô; agent gửi 200/lô, ≤ 20 lô/nhịp | `EventBatchIn`, `offline_queue.BATCH_SIZE` | P4 |

---

## 8. Độ trễ đã đo

Chỉ ghi số đã có trong tệp kết quả của repo. Mọi số dưới đây đo **trên cùng một máy** (server và agent nói chuyện qua `localhost`, agent chế độ dev), nên **không** gồm độ trễ mạng LAN/Internet thật.

### 8.1. Đo lặp 30 mẫu (M4)

Nguồn: `tests/results/m4/policy_latency_summary.md` (mẫu thô: `tests/results/m4/policy_latency_samples.csv`), sinh bởi `tools/measure_policy_latency.py`. Điều kiện ghi trong tệp: 2026-11-17 02:24, Windows 11 (10.0.26100), AMD64 16 luồng, 15,3 GiB RAM, Python 3.14.8, chế độ dev. Server và agent chạy thành tiến trình thật trên cùng máy; thời điểm bắt đầu là ngay trước request của phụ huynh, thời điểm kết thúc là khi API cục bộ của agent báo trạng thái mới (hỏi mỗi 20 ms → sai số đo ≤ 20 ms).

| Loại | Yêu cầu | Số mẫu | Quá hạn | TB (ms) | p50 (ms) | p95 (ms) | Max (ms) |
|---|---|---|---|---|---|---|---|
| Áp chính sách mới (`PUT /policy` → WS `policy_update` → `GET /device/policy` → kiểm chữ ký → áp) | ≤ 60 s (F4.2) | 30 | 0 | 62,35 | 71,15 | 81,02 | 121,52 |
| Lệnh Khóa ngay (`lock` → trạng thái `locked`) | < 5 s (P3) | 30 | 0 | 24,32 | 30,13 | 32,45 | 35,06 |
| Lệnh Mở khóa (`unlock` → trạng thái `active`) | < 5 s (P3) | 30 | 0 | 24,73 | 30,24 | 31,49 | 31,70 |

Trên máy đo, cả ba loại đều đạt yêu cầu với khoảng cách lớn (max ≈ 0,12 s so với 60 s và ≈ 0,035 s so với 5 s). Lệnh khẩn nhanh nhờ agent đánh thức nhịp quyết định ngay khi nhận lệnh.

### 8.2. Các lần đo một mẫu trước đó

Các số dưới đây là **một mẫu** mỗi loại. Hai dòng đầu lấy từ lần chạy ngày 22/12/2026, sau khi lệnh khẩn đã đánh thức nhịp quyết định ngay; hai dòng sau lấy từ test tích hợp.

| Đại lượng | Kết quả | Nguồn | Điều kiện đo |
|---|---|---|---|
| Đổi chính sách → agent áp dụng (tiến trình thật) | 0,26 giây | `tests/results/e2e_demo.txt` ("Đặt quota 3 phút — agent áp dụng sau 0.26 giây") | `tools/e2e_demo_check.py`: server + agent dev chạy thành tiến trình riêng; đo từ ngay trước `PUT /children/{id}/policy` đến khi `/status` của API cục bộ báo phiên bản mới (hỏi mỗi 0,2 giây) |
| Phụ huynh duyệt "xin thêm giờ" → máy mở khóa (tiến trình thật) | 0,05 giây | `tests/results/e2e_demo.txt` ("Máy MỞ KHÓA sau 0.05 giây kể từ khi phụ huynh duyệt") | Như trên; đường đi: `POST /requests/{id}/decision` → lệnh `add_time` qua WS → agent → nhịp quyết định kế tiếp (nhịp 1 giây) → `/status` (hỏi mỗi 0,2 giây). Số đo gồm cả độ hạt của nhịp và vòng hỏi |
| Đổi chính sách → agent áp dụng (test tích hợp, agent chạy cùng tiến trình test) | 0,059 giây | `tests/results/pytest_output.txt` (`test_2_policy_change_applied_within_60s`) | Server TLS thật trong luồng nền, agent thật cùng tiến trình pytest |
| Lệnh khẩn qua WS (test tích hợp) | khóa 0,011 giây; cộng giờ 0,006 giây | `tests/results/pytest_output.txt` (`test_3_emergency_commands_under_5s`) | Như trên; đo đến khi trạng thái nội bộ của agent đổi (`manual_lock`, `bonus_sec`) |

### 8.3. Khi mất kết nối, và khi server ở máy khác

Ba dòng đầu đo ngày 22/12/2026 bằng `tools/measure_fallback.py`: 30 agent thật song song với một server, cùng một máy; mẫu thô ở `tests/results/m4/fallback_samples.csv`. Mất mạng được tạo bằng cách ngắt bộ chuyển tiếp TCP, chưa phải rút cáp thật.

Ba dòng cuối đo ngày 23/12/2026 với OGK cài làm dịch vụ trong máy ảo Hyper-V (cổng DNS 53), server trên máy thật; mẫu thô ở `tests/results/m4/service_policy_latency_samples.csv`. Hai máy nối qua mạng ảo của Hyper-V, chưa đo qua Wi-Fi hoặc Internet.

| Đại lượng | Trung vị | p95 | Lớn nhất | Số mẫu |
|---|---|---|---|---|
| Độ trễ lệnh khi mất WS (chỉ còn heartbeat) | 27,10 giây | 52,83 giây | 60,12 giây | 30 |
| WebSocket nối lại sau khi có mạng (mất mạng 5–60 giây) | 5,20 giây | 25,11 giây | 27,32 giây | 30 |
| Heartbeat đầu tiên sau khi có mạng | 18,88 giây | 40,19 giây | 46,20 giây | 30 |
| Áp chính sách, server ở máy thật, agent là dịch vụ trong máy ảo | 0,078 giây | 0,088 giây | 0,096 giây | 30 |
| Lệnh `lock` giữa hai máy đó | 0,080 giây | 0,088 giây | 0,177 giây | 30 |
| Lệnh `unlock` giữa hai máy đó | 0,078 giây | 0,089 giây | 0,090 giây | 30 |

---

## 9. Chênh lệch đặc tả – mã và điểm chưa chắc chắn

### 9.1. Đã sửa trong mã sau lần đối chiếu đầu tiên

Các mục sau được phát hiện khi viết bản đầu của tài liệu này và **đã được sửa trong mã**; nội dung các mục 1–8 ở trên đã cập nhật theo mã mới.

| # | Vấn đề ban đầu | Cách sửa (mã hiện tại) | Kiểm thử |
|---|---|---|---|
| 1 | `refresh_token_days = 90` không được kiểm | Cột `devices.refresh_expires_at`, đặt mỗi lần cấp token; `device_service.refresh` trả `401 "Refresh token đã hết hạn (90 ngày)…"` khi quá hạn | `test_refresh_token_expires_after_90_days` |
| 2 | P5 không báo cho trẻ và phụ huynh | `runtime._check_expiry`: sự cố `policy_expired` một lần (gửi kèm heartbeat khi có mạng → `incident.policy_expired`) + thông báo "Luật đã hết hạn" trên Tray | `test_p5_fail_closed_limited_keeps_rules_but_opens_education` |
| 3 | P5 `fail_open` chỉ bỏ khóa thời gian, chữ hiển thị sai | `runtime.expired_fail_open` tắt khóa thời gian, lọc DNS và chặn ứng dụng; `state_text` "Luật đã hết hạn — OGK tạm ngừng kiểm soát" | `test_p5_fail_open_disables_all_enforcement` |
| 4 | Không có test cho P5 | `tests/integration/test_p5_and_hardening.py` | — |
| 6 | WS chỉ kiểm token lúc kết nối | Cứ 30 giây không có thông điệp, server kiểm lại token/thiết bị, đóng 4401 nếu hết hạn/thu hồi | `test_ws_closes_revoked_device_on_recheck` |
| 7 | Không kiểm `type` của thông điệp WS đầu | Bắt buộc `type == "auth"`, sai → 4401 | `test_ws_requires_auth_message_type` (kiểm đúng mã đóng 4401) |
| 8 | Agent bỏ qua `heartbeat_seconds` | `runtime.on_heartbeat` dùng giá trị server, kẹp 10–300 giây | `test_heartbeat_interval_follows_server` (kiểm cả giá trị mặc định lẫn phần kẹp) |
| 9 | Vai trò `admin` không có endpoint | `GET /admin/overview` (`require_admin`, chỉ số đếm) | `test_admin_role_overview_without_personal_data` |
| 11 | `ids` sai kiểu ở ack → lỗi 500 / ngắt WS | `_parse_ids`: REST trả 422; WS bỏ qua thông điệp, giữ kết nối | REST: trong `test_refresh_token_expires_after_90_days`; WS: trong `test_ws_requires_auth_message_type` |

Thay đổi mới khác được phản ánh trong tài liệu: endpoint `POST /children/{id}/delete` (3.14); ghép đôi lại cùng máy thu hồi thiết bị cũ (`device.replaced`, 1.2.2); tệp token cục bộ chuyển về `<thư mục dữ liệu>/ipc/tray_token` (6.1); lệnh từ phụ huynh đánh thức nhịp quyết định ngay (3.8, mục 8).

### 9.2. Giới hạn còn lại (chưa sửa, ghi nhận có chủ đích)

| # | Nội dung | Mức | Vị trí |
|---|---|---|---|
| 5 | Server không bao giờ tạo **lệnh** loại `policy_update`; agent vẫn xử lý loại này. Thông báo chính sách mới chỉ đi bằng thông điệp WS không lưu DB; nếu WS mất thì dựa vào `policy_version` trong heartbeat (đúng thiết kế, ghi để tránh hiểu nhầm) | Thông tin | `policy_service.publish_policy`, `runtime.handle_command` |
| 10 | Lỗi `422` do Pydantic sinh có `detail` là mảng, thông điệp mặc định tiếng Anh (chỉ validator tự viết và lỗi do mã OGK tự ném là tiếng Việt) | Thấp | FastAPI mặc định |
| 12 | Bộ đếm thử mật khẩu gỡ cài đặt nằm trong bộ nhớ tiến trình (`_uninstall_attempts`), mất khi server khởi động lại | Thấp | `device.ctxless_limiter_allow` |
| 13 | Xoay vòng refresh token: nếu server đã xoay nhưng phản hồi bị mất trước khi agent lưu, refresh token agent giữ không còn hợp lệ → thiết bị phải ghép đôi lại (nay được hỗ trợ gọn nhờ cơ chế `device.replaced`). Chưa có test | Thấp | `device_service.issue_tokens` |
| 14 | `GET /meta` công khai (không cần đăng nhập): chỉ chứa dữ liệu tĩnh (văn bản đồng ý, nhãn, NT6), không có dữ liệu cá nhân | Thông tin | `parent.meta` |

### 9.3. Ghi chú mới phát hiện khi đối chiếu lần hai

| # | Nội dung | Mức | Vị trí |
|---|---|---|---|
| 15 | `POST /children/{id}/delete` gửi lệnh `wipe` chỉ qua WS với `id = 0`, không lưu DB: thiết bị đang ngoại tuyến không nhận được lệnh xóa cache (khi bật lại nó chỉ nhận `401` vì đã bị thu hồi, dữ liệu cục bộ còn lại đến khi gỡ agent). Ngoài ra agent khử trùng lệnh theo `id`, nên nếu cùng một agent nhận lệnh `id = 0` lần thứ hai (ví dụ ghép đôi cho hồ sơ khác rồi hồ sơ đó cũng bị xóa) thì lần sau sẽ bị bỏ qua | Thấp | `parent.delete_child`, `runtime.handle_command` |
| 16 | Kiểm lại định kỳ trên WS chỉ chạy khi 30 giây **không có** thông điệp từ agent; agent hiện chỉ gửi `ack` khi có lệnh nên điều kiện này gần như luôn xảy ra, nhưng về lý thuyết một luồng `ack`/`ping` liên tục dưới 30 giây sẽ làm hoãn việc kiểm lại | Thông tin | `device.device_ws` |
| 17 | Ghép đôi lại cùng máy chỉ thu hồi thiết bị cũ **của cùng trẻ**; cùng máy ghép cho trẻ khác vẫn để lại bản ghi cũ ở trẻ kia (phụ huynh gỡ thủ công) | Thông tin | `device_service.enroll` |


## Phụ lục — Bổ sung sau Chặng C (F2.8)

- Trường mới trong chính sách: `web.path_block` (xem bảng trường của phong bì chính sách). Chính sách cũ không có trường này vẫn hợp lệ (mặc định `[]`).
- Proxy HTTP/HTTPS cục bộ **tùy chọn, mặc định tắt** — không phải một API của server mà là một dịch vụ cục bộ của agent tại `127.0.0.1:8899`, bật bằng `python -m ogk_agent run --http-proxy …`. Trình duyệt phải được cấu hình dùng proxy này.
  - `GET http://host/duong-dan` → tra `DomainMatcher` (như DNS) rồi `web.path_block`; bị chặn → `403` kèm trang giải thích; được phép → chuyển tiếp với `Connection: close`.
  - `CONNECT host:443` → chỉ xét tên máy; bị chặn → `403`; được phép → `200 Connection Established` và nối ống hai chiều, **không giải mã TLS**.
  - Không ghi URL/đường dẫn; khi chặn chỉ báo tên miền cấp hai (sự kiện `blocked_domain`).
