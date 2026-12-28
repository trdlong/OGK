# Chính sách quyền riêng tư của OGK

Tài liệu dành cho phụ huynh, đáp ứng yêu cầu F3.5: mỗi trường dữ liệu có mục đích, thời hạn lưu và người được xem. Phiên bản dành cho trẻ nằm tại [`PRIVACY_CHO_EM.md`](PRIVACY_CHO_EM.md).

Tóm tắt:

- OGK ghi tên ứng dụng, tên miền cấp hai, thời lượng, thời điểm sử dụng và yêu cầu do trẻ gửi.
- OGK không ghi tin nhắn, URL đầy đủ, tiêu đề cửa sổ, nội dung gõ phím và ảnh màn hình.
- Dữ liệu sử dụng tự động bị xóa sau 90 ngày; phụ huynh có thể xóa sớm hơn.
- Chỉ phụ huynh và chính trẻ xem được báo cáo. Dữ liệu lưu trên máy chủ do gia đình tự vận hành.

## 1. Nguyên tắc xử lý dữ liệu

| Nguyên tắc | Cách OGK thực hiện |
| --- | --- |
| NT1. Trẻ biết mình đang được hỗ trợ | Biểu tượng khay luôn hiển thị, có thông báo khi agent khởi động và trang "Ứng dụng này ghi nhận gì về em" |
| NT2. Tối thiểu dữ liệu | Dữ liệu sử dụng chỉ gồm tên ứng dụng, tên miền cấp hai, thời lượng và dấu thời gian |
| NT3. Trẻ có tiếng nói | Yêu cầu xin thêm giờ và báo chặn nhầm được lưu lại; phụ huynh phải kèm lời nhắn khi trả lời |
| NT4. Mọi hành động phải giải thích được | Khi chặn, OGK hiển thị lý do và tên người đặt luật |
| NT5. Minh bạch hai chiều | Trẻ xem cùng bộ báo cáo với phụ huynh và xem được nhật ký thay đổi luật |
| NT6. An toàn có ưu tiên tuyệt đối | Trang của Tổng đài 111 và cổng thông tin trường học không bao giờ bị chặn; màn hình khóa luôn hiển thị các số khẩn cấp |

## 2. Phạm vi sử dụng hợp pháp (F5)

OGK chỉ dành cho cha mẹ hoặc người giám hộ hợp pháp hỗ trợ con chưa thành niên sử dụng máy tính trong gia đình. Không được dùng OGK để theo dõi người trưởng thành hoặc cài trên máy của người khác khi chưa có sự đồng ý.

Các cơ chế hạn chế việc lạm dụng:

- Không có chế độ ẩn: nếu biểu tượng khay không hiển thị được quá 60 giây, agent ngừng thu thập và tự dừng.
- Dịch vụ Windows có tên và mô tả rõ ràng, không ẩn tiến trình, không chặn Task Manager.
- Có quy trình gỡ cài đặt hợp pháp bằng mật khẩu phụ huynh.

Phân tích chi tiết và rủi ro còn lại nằm trong [`THREATMODEL.md`](THREATMODEL.md), mục T13.

## 3. Dữ liệu không thu thập

- Nội dung tin nhắn, email và tài liệu.
- URL đầy đủ: agent chỉ thấy tên miền ở tầng DNS và không giải mã HTTPS. Cả agent và máy chủ đều từ chối dữ liệu có dạng URL.
- Tiêu đề cửa sổ, nội dung gõ phím và clipboard. Agent chỉ đọc thời điểm thao tác cuối để biết máy có đang được sử dụng.
- Ảnh chụp màn hình, camera, micro và vị trí.
- Đường dẫn tệp và tham số dòng lệnh của ứng dụng.

OGK không gửi dữ liệu tới dịch vụ bên thứ ba. Lưu lượng duy nhất đi ra Internet là truy vấn DNS: agent chuyển tên miền cần phân giải tới máy chủ DNS thượng nguồn (mặc định `1.1.1.1` và `8.8.8.8`, có thể thay đổi), không kèm thông tin định danh trẻ.

## 4. Danh mục dữ liệu (F3.5)

Máy chủ có 15 bảng với 125 cột. Trong cột "Ai xem được":

- Phụ huynh: chủ tài khoản, xem qua dashboard.
- Trẻ: xem qua trang của trẻ hoặc giao diện khay.
- Agent: phần mềm OGK trên máy của trẻ.
- Nội bộ: chỉ máy chủ sử dụng, không hiển thị trên giao diện.

Trường nhạy cảm được bảo vệ theo ba cách: mã hóa AES-256-GCM với khóa đặt ngoài mã nguồn, băm SHA-256 cho token và mã ngắn hạn, băm Argon2id cho mật khẩu. Các trường không ghi chú cách bảo vệ được lưu nguyên giá trị.

### 4.1. Dữ liệu sử dụng và yêu cầu của trẻ

| Bảng | Trường | Mục đích | Thời hạn lưu | Ai xem được |
| --- | --- | --- | --- | --- |
| `events` | `ts` | Thời điểm phát sinh sự kiện | 90 ngày | Phụ huynh, trẻ (dạng tổng hợp) |
| `events` | `type` | Loại sự kiện, gồm 9 loại theo F3 | 90 ngày | Phụ huynh, trẻ (dạng tổng hợp) |
| `events` | `subject` | Tên ứng dụng hoặc tên miền cấp hai, dùng để xếp hạng 10 mục dùng nhiều nhất | 90 ngày | Phụ huynh, trẻ (dạng tổng hợp) |
| `events` | `duration_sec` | Thời lượng sử dụng, dùng để vẽ biểu đồ | 90 ngày | Phụ huynh, trẻ (dạng tổng hợp) |
| `events` | `device_id`, `child_id`, `policy_id` | Gắn sự kiện với đúng thiết bị, trẻ và phiên bản luật | 90 ngày | Nội bộ |
| `events` | `id`, `idem_key` | Khóa chính và khóa chống đếm trùng khi đồng bộ lại sau mất mạng; không chứa thông tin về trẻ | 90 ngày | Nội bộ |
| `daily_usage` | `day`, `used_sec` | Tổng thời gian dùng máy mỗi ngày để vẽ biểu đồ | 90 ngày | Phụ huynh, trẻ |
| `daily_usage` | `id`, `child_id`, `device_id`, `updated_at` | Gắn số liệu với đúng trẻ, thiết bị và lần cập nhật | 90 ngày | Nội bộ |
| `child_requests` | `kind`, `minutes`, `subject`, `reason` | Loại yêu cầu, số phút xin thêm, ứng dụng hoặc trang bị báo chặn nhầm và lý do của trẻ | 90 ngày | Phụ huynh, trẻ |
| `child_requests` | `status`, `response_message` | Kết quả duyệt và lời nhắn của phụ huynh (NT3) | 90 ngày | Phụ huynh, trẻ |
| `child_requests` | `created_at`, `responded_at` | Thời điểm gửi và thời điểm trả lời | 90 ngày | Phụ huynh, trẻ |
| `child_requests` | `id`, `child_id`, `device_id` | Gắn yêu cầu với đúng trẻ và thiết bị | 90 ngày | Nội bộ |
| `tasks` | `title`, `reward_minutes`, `status` | Nhiệm vụ thưởng giờ do phụ huynh giao | 90 ngày | Phụ huynh, trẻ |
| `tasks` | `created_at`, `reported_at`, `decided_at` | Thời điểm giao, báo hoàn thành và duyệt | 90 ngày | Phụ huynh |
| `tasks` | `id`, `child_id` | Gắn nhiệm vụ với đúng trẻ | 90 ngày | Nội bộ |

### 4.2. Tài khoản và hồ sơ

| Bảng | Trường | Mục đích | Thời hạn lưu | Ai xem được |
| --- | --- | --- | --- | --- |
| `parents` | `email`, `totp_enabled` | Đăng nhập và trạng thái xác thực hai yếu tố | Đến khi xóa tài khoản | Phụ huynh |
| `parents` | `display_name` | Cho trẻ biết ai đặt luật | Đến khi xóa tài khoản | Phụ huynh, trẻ, agent |
| `parents` | `password_hash` | Xác thực mật khẩu (băm Argon2id) | Đến khi xóa tài khoản | Nội bộ |
| `parents` | `totp_secret` | Bí mật xác thực hai yếu tố (mã hóa AES-GCM) | Đến khi tắt TOTP | Phụ huynh (một lần khi bật) |
| `parents` | `failed_logins`, `locked_until` | Khóa tạm 15 phút sau 5 lần nhập sai mật khẩu | Đến khi đăng nhập đúng | Nội bộ |
| `parents` | `pause_until` | Thời điểm kết thúc chế độ tạm nghỉ của phụ huynh | Ghi đè mỗi lần bật hoặc tắt | Phụ huynh, trẻ, agent |
| `parents` | `id`, `created_at` | Định danh tài khoản và thời điểm tạo | Đến khi xóa tài khoản | Nội bộ |
| `parents` | `role` | Phân quyền `parent` hoặc `admin` | Đến khi xóa tài khoản | Nội bộ |
| `children` | `display_name`, `avatar` | Tên gọi (mã hóa AES-GCM) và hình đại diện của trẻ | Đến khi xóa hồ sơ trẻ | Phụ huynh, trẻ |
| `children` | `avatar_image` | Ảnh đại diện tự tải lên, không bắt buộc (mã hóa AES-GCM) | Đến khi đổi hình, xóa dữ liệu hoặc xóa hồ sơ | Phụ huynh, trẻ |
| `children` | `birth_year` | Gợi ý mức lọc theo độ tuổi, không bắt buộc | Đến khi xóa hồ sơ trẻ | Phụ huynh |
| `children` | `id`, `parent_id`, `created_at` | Liên kết hồ sơ trẻ với đúng phụ huynh | Đến khi xóa hồ sơ trẻ | Nội bộ |
| `sessions` | `id`, `token_hash` | Nhận diện phiên đăng nhập (token băm SHA-256) | 12 giờ (phụ huynh), 2 giờ (trẻ) | Nội bộ |
| `sessions` | `role`, `parent_id`, `child_id` | Xác định vai trò và phạm vi dữ liệu được xem | Như trên | Nội bộ |
| `sessions` | `created_at`, `expires_at`, `revoked` | Kiểm soát thời hạn và hủy phiên khi đăng xuất | Như trên | Nội bộ |
| `sessions` | `csrf_token` | Chống giả mạo yêu cầu (CSRF) | Theo phiên | Trình duyệt của người dùng |
| `child_login_codes` | `code_hash` | Mã mở trang của trẻ, dùng một lần (băm SHA-256) | 2 phút | Agent (mã gốc, một lần) |
| `child_login_codes` | `id`, `child_id`, `expires_at`, `used` | Gắn mã với đúng trẻ và chỉ cho dùng một lần | 2 phút | Nội bộ |

### 4.3. Thiết bị và ghép đôi

| Bảng | Trường | Mục đích | Thời hạn lưu | Ai xem được |
| --- | --- | --- | --- | --- |
| `devices` | `name`, `created_at` | Tên thiết bị và thời điểm ghép đôi | Đến khi xóa hồ sơ trẻ | Phụ huynh |
| `devices` | `last_seen`, `state`, `policy_version_ack` | Trạng thái kết nối, trạng thái khóa và phiên bản luật đang áp dụng | Ghi đè mỗi 60 giây | Phụ huynh |
| `devices` | `used_today_sec`, `remaining_sec` | Thời gian đã dùng và còn lại trong ngày | Ghi đè mỗi 60 giây | Phụ huynh |
| `devices` | `pending_wipe` | Cho biết máy đã xóa bộ đệm hay chưa | Đến khi agent xác nhận | Phụ huynh |
| `devices` | `id` | Định danh thiết bị | Đến khi xóa hồ sơ trẻ | Nội bộ, agent |
| `devices` | `child_id`, `parent_id` | Gắn thiết bị với đúng trẻ và phụ huynh | Đến khi xóa hồ sơ trẻ | Nội bộ |
| `devices` | `fingerprint` | Nhận ra cùng một máy khi ghép đôi lại (định danh máy đã băm, mã hóa AES-GCM) | Đến khi xóa hồ sơ trẻ | Nội bộ |
| `devices` | `revoked` | Vô hiệu hóa thiết bị đã gỡ | Đến khi xóa hồ sơ trẻ | Nội bộ |
| `devices` | `agent_version` | Hỗ trợ kỹ thuật theo phiên bản agent | Ghi đè mỗi 60 giây | Nội bộ |
| `devices` | `refresh_token_hash`, `refresh_expires_at` | Cấp lại token truy cập (băm SHA-256) | 90 ngày hoặc đến khi thu hồi | Nội bộ |
| `access_tokens` | `token_hash`, `device_id`, `expires_at` | Xác thực yêu cầu của agent (băm SHA-256) | 15 phút | Nội bộ |
| `pairing_codes` | `code_hash` | Mã ghép đôi 8 ký tự (băm SHA-256) | Hiệu lực 10 phút, xóa sau khi hết hạn 1 ngày | Phụ huynh (mã gốc, một lần) |
| `pairing_codes` | `uninstall_verifier` | Kiểm tra mật khẩu phụ huynh khi gỡ cài đặt (băm Argon2id) | Như trên | Nội bộ, agent |
| `pairing_codes` | `id`, `parent_id`, `child_id`, `consent_id` | Gắn mã với đúng gia đình và bản ghi đồng ý | Như trên | Nội bộ |
| `pairing_codes` | `expires_at`, `used_at` | Giới hạn thời gian và chỉ cho dùng một lần | Như trên | Nội bộ |
| `consents` | `id`, `parent_id`, `child_id` | Người đồng ý và trẻ được áp dụng | Đến khi xóa hồ sơ trẻ | Nội bộ |
| `consents` | `consent_version`, `text_sha256` | Phiên bản và mã băm của văn bản đã hiển thị | Đến khi xóa hồ sơ trẻ | Nội bộ |
| `consents` | `ip`, `created_at` | Địa chỉ IP và thời điểm đồng ý, dùng làm bằng chứng | Đến khi xóa hồ sơ trẻ | Nội bộ |

### 4.4. Luật, lệnh và nhật ký kiểm toán

| Bảng | Trường | Mục đích | Thời hạn lưu | Ai xem được |
| --- | --- | --- | --- | --- |
| `policies` | `body_json` | Nội dung luật: hạn mức, lịch, ứng dụng và trang web | Đến khi xóa hồ sơ trẻ | Phụ huynh, trẻ (bản tóm tắt), agent |
| `policies` | `version` | Số phiên bản để agent từ chối luật cũ hơn | Đến khi xóa hồ sơ trẻ | Phụ huynh, agent |
| `policies` | `signature` | Chữ ký số Ed25519 để agent từ chối luật bị sửa | Đến khi xóa hồ sơ trẻ | Agent |
| `policies` | `id`, `child_id`, `created_at`, `created_by` | Gắn luật với đúng trẻ, người và thời điểm phát hành | Đến khi xóa hồ sơ trẻ | Nội bộ |
| `commands` | `id`, `type`, `payload_json` | Lệnh khóa, mở khóa, cộng giờ, xóa dữ liệu và phản hồi yêu cầu | 90 ngày | Agent, trẻ (lời nhắn) |
| `commands` | `status`, `acked_at` | Tình trạng thực hiện lệnh | 90 ngày | Phụ huynh |
| `commands` | `device_id`, `created_at` | Thiết bị nhận lệnh và thời điểm tạo | 90 ngày | Nội bộ |
| `audit_log` | `ts`, `actor_type`, `action` | Thời điểm, loại người thực hiện và hành động (F4) | 90 ngày | Phụ huynh, trẻ |
| `audit_log` | `old_value`, `new_value` | Giá trị trước và sau khi thay đổi (F4) | 90 ngày | Phụ huynh, trẻ |
| `audit_log` | `actor_id`, `ip`, `target` | Truy vết tài khoản, địa chỉ IP và đối tượng bị thay đổi | 90 ngày | Phụ huynh |
| `audit_log` | `id`, `parent_id`, `child_id` | Thứ tự ghi và giới hạn quyền xem | 90 ngày | Nội bộ |

### 4.5. Dữ liệu trên máy của trẻ

Dữ liệu nằm trong `C:\ProgramData\OGK`. Chỉ SYSTEM và Administrators có quyền truy cập, trừ thư mục `ipc` mà tài khoản của trẻ được đọc để giao diện khay kết nối với agent.

| Dữ liệu | Mục đích | Thời hạn lưu | Ai xem được |
| --- | --- | --- | --- |
| Hàng đợi sự kiện (`event_queue`) | Giữ sự kiện khi mất mạng | Đến khi máy chủ xác nhận | Agent |
| Bộ đếm thời gian (`usage`) | Áp dụng hạn mức khi mất mạng | Tối đa 14 ngày | Agent, trẻ (qua giao diện khay) |
| Định danh thiết bị, chính sách đã ký, khóa công khai, bản băm mật khẩu gỡ cài đặt (`kv`) | Áp dụng luật và gỡ cài đặt khi mất mạng | Đến khi gỡ cài đặt | Agent |
| Yêu cầu của trẻ và phản hồi gần nhất (`kv`) | Gửi lại khi có mạng và hiển thị cho trẻ | Đến khi gửi xong hoặc bị ghi đè | Trẻ |
| Sự cố chờ báo (`kv`) | Báo lên nhật ký kiểm toán | Đến khi gửi xong | Agent; phụ huynh xem qua nhật ký |
| Mốc thời gian, lệnh đã thực hiện, trạng thái khóa và cờ gỡ cài đặt (`kv`) | Chống chỉnh đồng hồ, chống lặp lệnh, giữ trạng thái sau khi khởi động lại | Ghi đè | Agent |
| `token.bin` | Token của thiết bị (mã hóa DPAPI) | Đến khi gỡ cài đặt | Agent |
| `agent_config.json`, `ipc/tray_token`, `agent.pid`, `tray.pid` | Cấu hình và kết nối giữa agent với giao diện khay | Ghi đè hoặc đến khi gỡ cài đặt | Agent, giao diện khay |
| `agent.log` | Nhật ký vận hành, không chứa URL hay nội dung riêng tư | Xoay vòng, tối đa khoảng 4 MB | Quản trị viên máy |

## 5. Thời hạn lưu và xóa dữ liệu (F3)

Dữ liệu sử dụng được lưu 90 ngày. Tác vụ tự động xóa chạy khi máy chủ khởi động và lặp lại mỗi 6 giờ.

Phụ huynh có hai cách xóa, cả hai đều yêu cầu nhập lại mật khẩu:

| Thao tác | Dữ liệu bị xóa | Dữ liệu được giữ lại |
| --- | --- | --- |
| Xóa toàn bộ dữ liệu của con tôi | Sự kiện, thời gian sử dụng, yêu cầu, nhiệm vụ, lệnh cũ và ảnh đại diện trên máy chủ; hàng đợi sự kiện, bộ đếm và yêu cầu trong bộ đệm của agent | Hồ sơ trẻ, thiết bị, luật, bản ghi đồng ý, nhật ký kiểm toán (đến hết 90 ngày) |
| Xóa hồ sơ trẻ | Hồ sơ và toàn bộ dữ liệu gắn với trẻ, gồm cả thiết bị, luật, bản ghi đồng ý và nhật ký | Một dòng nhật ký ghi việc xóa, không chứa tên trẻ (90 ngày) |

Nếu máy của trẻ đang tắt, bộ đệm của agent được xóa khi máy kết nối lại. Nhật ký ghi lại thao tác xóa để trẻ biết. Gỡ cài đặt agent xóa toàn bộ thư mục dữ liệu trên máy của trẻ.

## 6. Sự đồng ý của phụ huynh

Đề bài yêu cầu ghi nhận sự đồng ý theo Nghị định 13/2023/NĐ-CP. Từ ngày 01/01/2026, nghị định này được thay thế bởi Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 và Nghị định 356/2025/NĐ-CP, nên OGK đối chiếu theo văn bản hiện hành.

- Phụ huynh đọc văn bản đồng ý, đánh dấu xác nhận và nhập lại mật khẩu trước khi tạo mã ghép đôi. Không đồng ý thì không ghép đôi được thiết bị.
- Mỗi lần đồng ý được lưu trong bảng `consents`: người đồng ý, thời điểm, địa chỉ IP và phiên bản văn bản.
- Khi văn bản đồng ý thay đổi phiên bản, phụ huynh phải đồng ý lại trước khi ghép đôi thiết bị mới.
- Phụ huynh rút lại sự đồng ý bằng cách gỡ thiết bị, gỡ cài đặt agent hoặc xóa hồ sơ trẻ.

## 7. Quyền của trẻ

- Xem cùng bộ báo cáo với phụ huynh tại trang "Hôm nay em đã dùng gì" (NT5).
- Xem luật hiện hành và lịch sử thay đổi luật; địa chỉ IP và nhật ký đăng nhập của phụ huynh được ẩn (NT5).
- Gửi yêu cầu xin thêm giờ hoặc báo chặn nhầm và nhận phản hồi (NT3).
- Biết lý do và người đặt luật khi bị chặn (NT4).
- Chỉ xem được dữ liệu của chính mình, không xem được dữ liệu của trẻ khác.

## 8. Giới hạn hiện tại

- Chưa có chức năng xóa tài khoản phụ huynh trên giao diện; người vận hành máy chủ phải xóa thủ công.
- Tệp `agent.log` không theo thời hạn 90 ngày và không bị xóa bởi thao tác xóa dữ liệu; tệp có thể chứa tên ứng dụng và chỉ mất khi xoay vòng hoặc gỡ cài đặt.
- Chưa ghi nhận riêng sự đồng ý của trẻ từ đủ 7 tuổi (Điều 24 Luật 91/2025/QH15).
- Người giữ cả cơ sở dữ liệu và khóa mã hóa của máy chủ có thể giải mã các trường AES-GCM.
