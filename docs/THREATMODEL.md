# Mô hình mối đe dọa OGK và checklist OWASP ASVS (F5.8)

## 1. Tổng quan và phạm vi

### 1.1. Mục đích và quy ước

Tài liệu này đáp ứng yêu cầu F5.8: phân tích STRIDE với ít nhất 8 mối đe dọa, trong đó bắt buộc có kịch bản "chính trẻ là người tấn công" và "sản phẩm bị lạm dụng làm stalkerware theo dõi người lớn". Tài liệu cũng đáp ứng mục 11 của đặc tả: checklist OWASP ASVS, mỗi mục trỏ tới mã hoặc test.

Quy ước:

- Chỉ trích dẫn test có thật trong `tests/` (đã đối chiếu bằng `grep "def test_"`). Không ghi kết quả đo nào chưa chạy.
- Hạng mục cần quyền Administrator hoặc máy ảo để kiểm chứng được ghi "Cần kiểm chứng (Admin)" kèm số mục trong `docs/CHUA_KIEM_CHUNG.md`.
- Phần "Rủi ro còn lại" nêu thẳng những gì OGK không chặn được.

### 1.2. Ranh giới tin cậy

- Trình duyệt của phụ huynh kết nối tới OGK-Server (cổng 8443) qua HTTPS, xác thực bằng cookie phiên và token CSRF.
- Trình duyệt của trẻ kết nối tới OGK-Server qua HTTPS bằng phiên `child-view` có hạn 2 giờ.
- OGK-Agent (chạy dưới LocalSystem) kết nối tới OGK-Server qua HTTPS và WSS, ghim SPKI của chứng chỉ máy chủ và xác thực bằng Bearer token.
- Phía máy chủ lưu CSDL SQLite `ogk.db`, tệp `.env` (chứa `OGK_DATA_KEY`) và khóa ký `policy_signing_key.pem`.
- Phía máy của trẻ lưu `agent.db` và `token.bin` (mã hóa DPAPI). Agent giao tiếp với Tray UI (chạy dưới quyền tài khoản của trẻ) qua API cục bộ `127.0.0.1:47913`, dùng token được sinh mới mỗi lần khởi động.

### 1.3. Tài sản

- A1. Dữ liệu sử dụng của trẻ (`events`, `daily_usage`, `child_requests`, `tasks`). Tầm quan trọng: quyền riêng tư của trẻ (NT2).
- A2. Tài khoản và phiên phụ huynh (`parents`, `sessions`). Tầm quan trọng: ai chiếm được sẽ đổi được luật và xem được báo cáo.
- A3. Tính toàn vẹn của chính sách (`policies`, `kv.policy_envelope`). Tầm quan trọng: chính sách bị sửa thì kiểm soát mất hiệu lực.
- A4. Bộ đếm thời gian và trạng thái khóa trên máy trẻ (`usage`, `kv.enforcer`, `kv.last_trusted_ts`). Tầm quan trọng: bảo đảm quota và lịch (F1).
- A5. Bí mật thiết bị (access token, refresh token, `token.bin`). Tầm quan trọng: lộ thì kẻ tấn công mạo danh được thiết bị.
- A6. Khóa mật mã máy chủ (`OGK_DATA_KEY`, `policy_signing_key.pem`, khóa TLS). Tầm quan trọng: lộ thì mất lớp bảo vệ AES-GCM hoặc giả được chính sách.
- A7. Tính minh bạch (biểu tượng khay, thông báo, nhật ký kiểm toán). Tầm quan trọng: chống lạm dụng làm stalkerware (F5.9, NT1).
- A8. Tính sẵn sàng của máy chủ và kênh lệnh khẩn. Tầm quan trọng: lệnh khẩn phải đến trong vòng 5 giây (P3).

### 1.4. Tác nhân

- Trẻ: dùng tài khoản Windows chuẩn, hiểu biết máy tính khá.
- Người lớn lạm dụng: có quyền Admin trên máy của một người lớn khác.
- Kẻ tấn công mạng: ở cùng mạng LAN hoặc Wi-Fi.
- Phụ huynh khác: có tài khoản hợp lệ trên cùng máy chủ.
- Kẻ đánh cắp CSDL hoặc bản sao lưu.
- Tiến trình cục bộ khác trên máy của trẻ.

## 2. Phân tích STRIDE

Các loại STRIDE: S là Spoofing (giả mạo), T là Tampering (sửa đổi), R là Repudiation (chối bỏ), I là Information disclosure (lộ thông tin), D là Denial of service (từ chối dịch vụ), E là Elevation of privilege (nâng quyền).

Bảng STRIDE gồm 21 mối đe dọa. Mô tả, biện pháp đầy đủ và bằng chứng (mã nguồn, bài kiểm thử) của từng mối đe dọa ở các mục 2.1 đến 2.3. Hai kịch bản bắt buộc là "chính trẻ là người tấn công" (T01 đến T09, T20) và "sản phẩm bị lạm dụng để theo dõi người lớn" (T13).

| Mã | STRIDE | Mối đe dọa | Tác nhân | Biện pháp chính | Rủi ro còn lại |
| --- | --- | --- | --- | --- | --- |
| T01 | T | Chỉnh đồng hồ hệ thống | Trẻ | Giờ tin cậy từ máy chủ và đồng hồ đơn điệu; ghi sự cố | Ngoại tuyến thì nhảy tới vẫn được chấp nhận |
| T02 | S | Đổi tên tệp game | Trẻ | Nhận diện bằng SHA-256 nội dung tệp | Luật chỉ có tên bị vượt khi đổi tên |
| T03 | T, E | Vượt bộ lọc web | Trẻ | Tường lửa chặn DNS ngoài và DoT; NXDOMAIN cho DoH | VPN, IP trực tiếp, mạng khác |
| T04 | D | Tắt agent hoặc Tray | Trẻ | Dịch vụ LocalSystem, tự khởi động lại, mở lại Tray | Trống khoảng 1 phút khi agent tự dừng |
| T05 | T | Sửa tệp chính sách lưu đệm | Trẻ | ACL thư mục, chữ ký Ed25519, luật dự phòng thận trọng | Luật dự phòng không phải luật riêng của gia đình |
| T06 | T | Phát lại chính sách cũ | Trẻ | Từ chối phiên bản nhỏ hơn phiên bản đang dùng | Xóa được `agent.db` thì phiên bản về 0 |
| T07 | S, E | Dò mật khẩu gỡ cài đặt | Trẻ | Cần quyền Admin; Argon2id; giới hạn 5 lần trong 5 phút | Bộ đếm nằm trong RAM của máy chủ |
| T08 | I, S | Trẻ đọc `token.bin` | Trẻ | ACL thư mục, DPAPI, token có hạn | Phụ thuộc ACL được áp đúng |
| T09 | S, E | Tiến trình cục bộ khác lạm dụng API cục bộ | Trẻ, tiến trình cục bộ | Chỉ nghe `127.0.0.1`, token ngẫu nhiên, chỉ có quyền của trẻ | Tiến trình của trẻ đọc được token của Tray |
| T10 | S | Đánh cắp phiên phụ huynh, CSRF | Kẻ tấn công web | Cookie HttpOnly, Secure, SameSite; token CSRF; CSP | Chưa có hạn nhàn rỗi của phiên |
| T11 | S, D | Dò mật khẩu, nhồi thông tin đăng nhập | Kẻ tấn công mạng | Argon2id, khóa 15 phút sau 5 lần sai, giới hạn tần suất, TOTP | Có thể cố ý làm khóa tạm tài khoản |
| T12 | I, E | IDOR giữa các phụ huynh | Phụ huynh khác, trẻ | Lọc quyền sở hữu ngay trong câu truy vấn, trả 404 | API mới phải tự theo mẫu này |
| T13 | I, E | Cài OGK lên máy của người lớn để theo dõi | Người lớn lạm dụng | Biểu tượng luôn hiện, không có chế độ ẩn, tự dừng khi mất biểu tượng, dữ liệu tối thiểu | Người có quyền Admin sửa được mã nguồn |
| T14 | T, I | MITM giữa agent và máy chủ | Kẻ tấn công mạng, trẻ | TLS 1.2 trở lên, ghim khóa công khai, luật có chữ ký | Đổi chứng chỉ thì phải cấu hình lại pin |
| T15 | I | Lộ CSDL | Kẻ đánh cắp CSDL | AES-256-GCM, SHA-256, Argon2id; khóa nằm ngoài CSDL | Tên ứng dụng, tên miền, nhật ký lưu bản rõ |
| T16 | T, S | Giả mạo chính sách | Trẻ, kẻ tấn công mạng | Chữ ký Ed25519, agent chỉ giữ khóa công khai | Chiếm được máy chủ là ký được luật giả |
| T17 | D | Làm ngập API | Kẻ tấn công mạng, thiết bị bị chiếm | Giới hạn tần suất, kích thước và số sự kiện mỗi lô | Giới hạn nằm trong RAM từng tiến trình |
| T18 | R | Chối bỏ hành động | Phụ huynh, trẻ | Nhật ký chỉ ghi thêm, có IP, giá trị cũ và mới | Người vận hành sửa được tệp SQLite |
| T19 | I | Lộ trang của trẻ | Người dùng chung máy, tiến trình cục bộ | Mã 2 phút dùng một lần, phiên 2 giờ chỉ đọc | Phiên còn trên trình duyệt dùng chung |
| T20 | T, D | Rút mạng lâu ngày | Trẻ | Vẫn áp luật đã lưu; sau 7 ngày giữ chế độ fail-closed có giới hạn | Phụ huynh chọn `fail_open` thì rút mạng đủ ngày là vượt được |
| T21 | I, E | Proxy HTTP tùy chọn bị dùng để chặn bắt nội dung | Phụ huynh lạm dụng, kẻ tấn công cục bộ | Mặc định tắt, chỉ nghe `127.0.0.1`, không giải mã TLS, không ghi URL | Với HTTP không mã hóa, proxy thấy đường dẫn để so luật |

### 2.1. Chính trẻ là người tấn công (bắt buộc theo F5.8)

#### T01. Chỉnh đồng hồ hệ thống

Mô tả: trẻ lùi giờ để được cấp quota mới, hoặc nhảy sang khung giờ được phép trong lịch.

- Phân loại: STRIDE T; tác nhân là trẻ; tài sản A4.
- Biện pháp: "giờ tin cậy" bằng mốc thời gian cộng `time.monotonic()`. Mốc chỉ lấy từ giờ máy chủ (qua heartbeat) và không nhỏ hơn `kv.last_trusted_ts` đã lưu. Khi chênh lệch quá 120 giây, agent ghi sự cố `clock_tamper` lên nhật ký kiểm toán và tiếp tục dùng giờ tin cậy. Nhảy lùi không bao giờ được chấp nhận. Tài khoản chuẩn mặc định không có quyền đổi giờ.
- Bằng chứng: `agent/ogk_agent/core/clock_guard.py`; `tests/unit/test_time_rules.py::test_clock_rollback_3h_does_not_increase_quota`, `test_clock_rollback_same_day_quota_unchanged`, `test_clock_rollback_across_restart_detected`, `test_server_time_corrects_wall_drift`.
- Rủi ro còn lại: khi ngoại tuyến, nhảy tới được chấp nhận để không khóa nhầm sau khi máy ngủ (QĐ7). Trẻ có quyền đổi giờ và rút mạng có thể nhảy sang ngày hôm sau để lấy quota mới (sự cố vẫn được ghi). Đã thử trên máy ảo ngày 23/12/2026: tài khoản của trẻ không đổi được giờ; lùi 3 giờ bằng quyền Admin thì thời gian còn lại không tăng và nhật ký có `incident.clock_tamper` (`tests/results/m5_m6_may_ao.md`).

#### T02. Đổi tên tệp game

Mô tả: trẻ đổi tên tệp, ví dụ từ `game.exe` thành `notepad.exe` hoặc thành một tên được bảo vệ như `python.exe`, để lọt danh sách cho phép hoặc né luật chặn.

- Phân loại: STRIDE S; tác nhân là trẻ; tài sản A3, A4.
- Biện pháp: nhận diện ứng dụng bằng SHA-256 nội dung tệp (`apps/hashing.py::HashCache`). Luật cho phép có mã băm thì bắt buộc khớp mã băm. Tên trong danh sách `PROTECTED` chỉ được bỏ qua khi tệp nằm trong `System32`, `SysWOW64` hoặc `SystemApps`; nếu không, tệp vẫn bị chặn khi mã băm khớp luật chặn.
- Bằng chứng: `agent/ogk_agent/apps/app_controller.py::AppRules._match`, `AppController.scan_once`; `tests/unit/test_filtering.py::test_renamed_notepad_detected_by_sha256`, `test_allow_rule_requires_hash_and_protected_processes`.
- Rủi ro còn lại: luật chặn chỉ có tên (không có `sha256`) bị vượt bằng cách đổi tên. Game mới không thuộc luật nào thì không bị chặn, chỉ bị tính vào quota tổng. Sửa vài byte trong tệp sẽ làm đổi mã băm. Đã thử trên máy ảo ngày 25/12/2026: Notepad chép thành `game.exe`, chặn bằng SHA-256 thì không mở được và cửa sổ giải thích hiện đúng tên `notepad.exe` (chưa bấm giờ; CHUA_KIEM_CHUNG mục 6.1, 6.2).

#### T03. Vượt bộ lọc web

Mô tả: trẻ đổi DNS của card mạng, dùng DoH hoặc DoT, VPN, proxy, truy cập thẳng bằng IP, hoặc phát Wi-Fi từ điện thoại.

- Phân loại: STRIDE T, E; tác nhân là trẻ; tài sản A3.
- Biện pháp: tài khoản chuẩn không đổi được DNS. Tường lửa chặn cổng 53 tới các DNS công cộng phổ biến và cổng 853 (DoT) (`tools/dns_config.ps1 -Set`). Miền canary `use-application-dns.net` và 16 điểm cuối DoH trả về NXDOMAIN. Chính sách trình duyệt tắt DoH (`tools/browser_policy.bat`). SafeSearch được bắt buộc qua DNS. Trang đang mở mà vừa bị chặn thì agent đóng các kết nối TCP tới trang đó; tường lửa chặn UDP 443 để trình duyệt không dùng QUIC (`dns/connection_guard.py`, chế độ service).
- Bằng chứng: `agent/ogk_agent/dns/doh.py`, `dns/matcher.py::DomainMatcher.decide` (bước 1 và 7); `tests/unit/test_filtering.py::test_doh_canary_and_endpoints_nxdomain`, `test_safesearch_mapping`; `tests/integration/test_08_domains.py::test_tcp_and_safesearch_and_aaaa`.
- Rủi ro còn lại: kết nối IPv6 đang mở không ngắt được (Windows không có hàm tương ứng); VPN, IP trực tiếp, DoH ít phổ biến, DNS của router và mạng khác (điểm phát Wi-Fi) không bị lọc bằng DNS (QĐ2, M3). Đã thử trên máy ảo ngày 23/12/2026: trẻ không đổi được DNS, DoH trong Edge và DoT cổng 853 bị chặn; hỏi thẳng DNS ít gặp, đi qua proxy bên ngoài và ép đúng IP bằng công cụ dòng lệnh thì vượt được (`tests/results/m3_vuot_rao.md`). Chưa thử trên Chrome và Firefox thật.

#### T04. Tắt agent hoặc Tray

Mô tả: trẻ dùng Task Manager hoặc `taskkill` để thoát giới hạn.

- Phân loại: STRIDE D; tác nhân là trẻ; tài sản A4, A7.
- Biện pháp: dịch vụ chạy dưới LocalSystem nên tài khoản chuẩn không kết thúc được. SCM Recovery khởi động lại dịch vụ sau 60 giây. Tray (chạy dưới quyền của trẻ) bị tắt thì dịch vụ mở lại sau 15 giây; chuyển sang tài khoản khác thì mở ngay cho tài khoản đó. Khi đang khóa mà lớp phủ không hiện, dịch vụ ngắt phiên Windows mỗi 5 giây (`_lock_fallback`); lúc vừa khóa thì chờ 12 giây cho Tray mở lớp phủ. Bộ đếm được lưu mỗi 10 giây. Mọi sự cố (`tray_missing`, `agent_self_stop`) được ghi lên nhật ký của phụ huynh. OGK không vô hiệu hóa Task Manager (thuộc danh mục cấm).
- Bằng chứng: `agent/ogk_agent/runtime.py::_watch_tray`, `_lock_fallback`, `core/timekeeper.py`; `tests/unit/test_agent_policy_tokens.py::test_tray_watchdog_relaunch_then_self_stop`; `tests/unit/test_time_rules.py::test_persist_every_10s_loses_at_most_10s`.
- Rủi ro còn lại: tắt Tray liên tục đủ 60 giây khiến agent tự dừng theo thiết kế F5.9, tạo khoảng trống khoảng 1 phút cho tới khi SCM khởi động lại. Trong khoảng đó DNS trỏ về `127.0.0.1` nhưng không có tiến trình trả lời nên web không truy cập được, còn ứng dụng không bị chặn. Chế độ dev không có lớp bảo vệ này. Đã thử trên máy ảo ngày 23/12/2026: tài khoản của trẻ không dừng được dịch vụ; tắt Tray thì mở lại sau 11 đến 14 giây; tắt liên tục thì agent tự dừng sau 63 giây và chạy lại sau 61 giây (`tests/results/m5_m6_may_ao.md`). Còn cần kiểm: CHUA_KIEM_CHUNG 5.2.

#### T05. Sửa tệp chính sách lưu đệm

Mô tả: trẻ sửa `kv.policy_envelope` trong `agent.db` để nới luật.

- Phân loại: STRIDE T; tác nhân là trẻ; tài sản A3.
- Biện pháp: ACL của `C:\ProgramData\OGK` chỉ cho SYSTEM và Administrators đọc, ghi; Users không có quyền (`install_agent_service.bat` bước 2). Chữ ký Ed25519 được kiểm lại mỗi lần khởi động. Khi sai chữ ký, agent không rơi về chế độ không giới hạn mà dùng chính sách dự phòng thận trọng `fallback_paired_policy()` (90/150 phút, trò chơi 45 phút, chặn mạng xã hội và nhóm không phù hợp, SafeSearch, NT6 luôn mở; bảng phân loại đóng gói sẵn tại `agent/ogk_agent/data/categories.csv`), ghi sự cố `policy_rejected` và tải lại chính sách thật ở lần đồng bộ kế tiếp.
- Bằng chứng: `agent/ogk_agent/runtime.py::_load_cached_policy`, `core/policy.py::verify_envelope`, `fallback_paired_policy`; `tests/unit/test_agent_policy_tokens.py::test_agent_rejects_tampered_and_older_policy`; `tests/integration/test_privacy_hardening.py::test_tampered_cache_falls_back_to_conservative_policy`; `tests/unit/test_filtering.py::test_agent_bundled_categories_identical_to_server`.
- Rủi ro còn lại: khi ngoại tuyến, chính sách dự phòng là mức mặc định cho trẻ 6 đến 11 tuổi, không phải luật riêng do phụ huynh đặt (có thể lỏng hoặc chặt hơn). Chế độ dev không có ACL. ACL đã thử trên máy ảo: trẻ đọc `agent.db`, `token.bin` đều bị từ chối (`tests/results/m3_vuot_rao.md`).

#### T06. Phát lại chính sách cũ

Mô tả: trẻ đưa lại một bản chính sách cũ hợp lệ, có chữ ký, nhưng ít luật hơn.

- Phân loại: STRIDE T; tác nhân là trẻ; tài sản A3.
- Biện pháp: `verify_envelope` từ chối `version` nhỏ hơn phiên bản đang dùng (`old_version`) và chính sách của trẻ khác (`wrong_child`). Heartbeat mỗi 60 giây luôn kéo phiên bản mới nhất.
- Bằng chứng: `agent/ogk_agent/core/policy.py::verify_envelope`, `runtime.py::apply_envelope`; `tests/unit/test_agent_policy_tokens.py::test_agent_rejects_tampered_and_older_policy`; `tests/integration/test_01_03_sync.py::test_policy_with_tampered_signature_rejected`.
- Rủi ro còn lại: nếu kẻ tấn công xóa được cả `agent.db` (cần quyền ghi), phiên bản hiện tại về 0 và một bản cũ hợp lệ sẽ được chấp nhận cho tới khi có mạng.

#### T07. Dò mật khẩu gỡ cài đặt

Mô tả: trẻ dò mật khẩu gỡ cài đặt, trực tuyến qua máy chủ hoặc ngoại tuyến với bản băm trên máy.

- Phân loại: STRIDE S, E; tác nhân là trẻ; tài sản A2, A7.
- Biện pháp: gỡ cài đặt cần quyền Admin (`uninstall_agent.bat` tự yêu cầu nâng quyền) và mật khẩu phụ huynh. Trực tuyến: máy chủ kiểm Argon2id, giới hạn 5 lần trong 5 phút cho mỗi IP, mỗi lần sai ghi `incident.uninstall_denied`. Ngoại tuyến: bản băm Argon2id (64 MiB, 3 vòng) nằm trong `agent.db`, tài khoản Users không đọc được (theo ACL mới).
- Bằng chứng: `server/app/routers/device.py::uninstall`, `ctxless_limiter_allow`; `agent/ogk_agent/__main__.py::cmd_uninstall`; `install_agent_service.bat` bước 2; `tests/integration/test_uninstall_pause.py::test_uninstall_requires_parent_password_online`, `test_uninstall_offline_uses_local_argon2_verifier`.
- Rủi ro còn lại: bộ đếm số lần thử nằm trong RAM của tiến trình máy chủ (mất khi khởi động lại). Bản băm ngoại tuyến không được cập nhật khi phụ huynh đổi mật khẩu. Nếu ACL bị sửa sai, trẻ đọc được bản băm và dò ngoại tuyến; trên máy ảo ACL đã chặn đúng (`tests/results/m3_vuot_rao.md`).

#### T08. Trẻ đọc `token.bin`

Mô tả: trẻ đọc `token.bin` rồi dùng token thiết bị để gửi heartbeat hoặc sự kiện giả (báo dùng ít giờ hơn trên dashboard), hoặc xoay vòng refresh token làm agent thật mất kết nối.

- Phân loại: STRIDE I, S; tác nhân là trẻ; tài sản A5, A1.
- Biện pháp: theo ACL, Users không có quyền trên `C:\ProgramData\OGK` (chỉ đọc được thư mục con `ipc` chứa `tray_token`). Token được mã hóa DPAPI. Refresh token hết hạn sau 90 ngày (`devices.refresh_expires_at`). Máy chủ lấy `device_id` và `child_id` từ token, agent không tự khai. API thiết bị không có thao tác nới chính sách: chính sách luôn có chữ ký, việc khóa và đếm giờ chạy cục bộ. Máy chủ chỉ nhận 9 loại sự kiện và từ chối URL.
- Bằng chứng: `agent/ogk_agent/storage/secrets.py`, `core/events.py::_to_wire`, `server/app/services/device_service.py::refresh`, `services/event_service.py`; `tests/unit/test_agent_policy_tokens.py::test_device_token_expiry_refresh_and_revocation`; `tests/integration/test_p5_and_hardening.py::test_refresh_token_expires_after_90_days`; `tests/integration/test_privacy_hardening.py::test_tray_token_in_separate_ipc_folder`.
- Rủi ro còn lại: chế độ service dùng DPAPI phạm vi máy với entropy cố định trong mã nguồn, nên lớp bảo vệ thực sự là ACL. Nếu ACL không được áp đúng, hoặc trẻ có quyền Admin, rủi ro quay lại. Đã thử trên máy ảo: tài khoản của trẻ đọc `token.bin` bị từ chối (`tests/results/m3_vuot_rao.md`).

#### T09. Tiến trình cục bộ khác lạm dụng API cục bộ

Mô tả: một tiến trình khác trên máy gọi API cục bộ giữa agent và Tray (`127.0.0.1:47913`).

- Phân loại: STRIDE S, E; tác nhân là trẻ hoặc tiến trình cục bộ; tài sản A4, A7.
- Biện pháp: API chỉ nghe trên `127.0.0.1`. Token ngẫu nhiên được sinh mỗi lần khởi động và nằm riêng ở `<data_dir>/ipc/tray_token` (thư mục duy nhất Users được đọc). Token được so sánh trong thời gian hằng. Thân yêu cầu tối đa 16 KiB. Xin thêm giờ, báo chặn nhầm và ghép đôi bị giới hạn 10 lần trong 60 giây cho mỗi loại (quá thì trả 429). API chỉ có các thao tác ở mức quyền của trẻ: xem trạng thái, xin thêm giờ (15 hoặc 30 phút, vẫn cần phụ huynh duyệt), báo chặn nhầm, báo nhịp biểu tượng, mở trang của em, ghép đôi (chỉ khi chưa ghép). API không có thao tác cộng giờ, mở khóa hay tắt lọc.
- Bằng chứng: `agent/ogk_agent/ipc/local_api.py::LocalApiServer`; `tests/integration/test_privacy_hardening.py::test_tray_token_in_separate_ipc_folder`; `tests/unit/test_minh_realtime_ipc.py::test_local_api_rejects_bad_token_and_rate_limits_requests` (sai hoặc thiếu token trả 401, quá giới hạn trả 429).
- Rủi ro còn lại: Tray chạy dưới quyền của trẻ nên mọi tiến trình của trẻ đọc được `tray_token`. Tiến trình đó có thể gửi yêu cầu thay trẻ trong mức giới hạn và giả nhịp "biểu tượng đang hiện" (xem T13). Các thao tác còn lại (xem trạng thái, báo nhịp biểu tượng, mở trang của em) không bị giới hạn tần suất.

### 2.2. Sản phẩm bị lạm dụng làm stalkerware theo dõi người lớn (bắt buộc theo F5.8, F5.9)

#### T13. Cài OGK lên máy của người lớn

Mô tả: một người lớn cài OGK lên máy của vợ hoặc chồng, người yêu, nhân viên để theo dõi lén.

- Phân loại: STRIDE I, E; tác nhân là người lớn lạm dụng có quyền Admin trên máy nạn nhân; tài sản A1, A7.
- Biện pháp:
  1. Biểu tượng khay luôn hiện, kèm thông báo "OGK đang chạy…" mỗi lần khởi động.
  2. Không hiển thị được biểu tượng thì agent ngừng thu thập và tự dừng sau 60 giây; `EventRecorder.record` trả về `None` khi `collecting()` sai.
  3. Không có chế độ ẩn: dịch vụ hiện tên và mô tả rõ ràng, không ẩn tiến trình, không chặn Task Manager; điều này được rà tự động.
  4. Đồng ý khi ghép đôi: người cài tự xác nhận là cha mẹ hoặc người giám hộ hợp pháp của trẻ; hệ thống lưu người đồng ý, thời điểm, IP và phiên bản văn bản.
  5. Dữ liệu tối thiểu: không có tin nhắn, URL, tiêu đề cửa sổ, phím gõ, ảnh màn hình, nên gần như không có giá trị cho mục đích theo dõi lén.
  6. Có quy trình gỡ cài đặt hợp pháp rõ ràng.
  7. Tuyên bố phạm vi sử dụng hợp pháp trong `docs/PRIVACY.md` mục 2 và trong văn bản đồng ý.
- Bằng chứng: `agent/ogk_agent/runtime.py::_watch_tray`, `collecting`, `run`; `core/events.py::EventRecorder.record`; `server/app/services/device_service.py::CONSENT_TEXT`, `create_pairing`; `tests/unit/test_filtering.py::test_no_collection_without_tray_icon`; `tests/unit/test_agent_policy_tokens.py::test_tray_watchdog_relaunch_then_self_stop`; `tests/unit/test_forbidden.py::test_agent_and_server_have_no_surveillance_apis`; `tests/unit/test_server_security.py::test_pairing_requires_consent`.
- Rủi ro còn lại: không loại bỏ được hoàn toàn. Người có quyền Admin có thể sửa mã nguồn Python mở (bỏ kiểm tra biểu tượng), chạy tiến trình giả nhịp `icon_visible=true` qua API cục bộ (T09), hoặc khai man ở bước đồng ý (OGK không xác minh được tuổi hay quan hệ). Windows 11 mặc định có thể đưa biểu tượng mới vào vùng tràn của khay hệ thống, nên biểu tượng tồn tại nhưng có thể không luôn nằm trong tầm mắt. Mức độ theo dõi tối đa vẫn giới hạn ở tên ứng dụng, tên miền và thời lượng. Đã thử trên máy ảo: không có biểu tượng thì agent tự dừng sau 63 giây (`tests/results/m5_m6_may_ao.md`).

### 2.3. Các mối đe dọa khác

Mã T13 dành cho kịch bản stalkerware ở mục 2.2; các mã còn lại được đánh số liên tục.

#### T10. Đánh cắp phiên phụ huynh, CSRF

Mô tả: kẻ tấn công dùng XSS lấy cookie, dùng trang độc gửi POST thay phụ huynh, hoặc dùng lại cookie sau khi đăng xuất.

- Phân loại: STRIDE S; tác nhân là kẻ tấn công web; tài sản A2.
- Biện pháp: cookie `ogk_session` (phụ huynh) và `ogk_child_session` (trang của trẻ, tách riêng để không ghi đè phiên phụ huynh) đều có `HttpOnly`, `Secure`, `SameSite=Lax`, hạn 12 giờ và 2 giờ. Phiên được lưu phía máy chủ (bảng `sessions`); cookie chỉ mang mã ngẫu nhiên 256 bit và máy chủ chỉ giữ SHA-256. Đăng xuất hủy phiên phía máy chủ; đổi mật khẩu hủy mọi phiên phụ huynh khác. Token CSRF đồng bộ qua header `X-CSRF-Token` được kiểm ở middleware cho mọi POST, PUT, PATCH, DELETE. CSP có `script-src 'self'` và `frame-ancestors 'none'`. React tự thoát ký tự. Thao tác nhạy cảm (ghép đôi, xóa dữ liệu, tạm nghỉ, tắt TOTP) yêu cầu nhập lại mật khẩu.
- Bằng chứng: `server/app/security/sessions.py`, `security/deps.py::load_session`, `main.py::security_middleware`; `tests/unit/test_server_security.py::test_session_cookie_flags`, `test_logout_revokes_server_session`, `test_csrf_required_for_writes`, `test_security_headers`.
- Rủi ro còn lại: chưa có hạn nhàn rỗi (idle timeout); phiên không gắn với IP hay thiết bị; `style-src 'unsafe-inline'` còn mở; `/child/login` được miễn CSRF (login CSRF chỉ dẫn vào phiên `child-view` chỉ đọc).

#### T11. Dò mật khẩu, nhồi thông tin đăng nhập

Mô tả: kẻ tấn công dò mật khẩu phụ huynh, hoặc lợi dụng cơ chế khóa tạm để khóa phụ huynh khỏi tài khoản.

- Phân loại: STRIDE S, D; tác nhân là kẻ tấn công mạng; tài sản A2, A8.
- Biện pháp: Argon2id (64 MiB, t = 3, p = 4); mật khẩu tối thiểu 10 ký tự; khóa 15 phút sau 5 lần sai; giới hạn tần suất 20 yêu cầu mỗi phút cho mỗi IP với `/auth` và 600 yêu cầu mỗi phút cho mỗi IP trên toàn hệ thống; TOTP tùy chọn; so sánh với bản băm giả khi email không tồn tại để cân bằng thời gian phản hồi.
- Bằng chứng: `server/app/security/passwords.py`, `routers/auth.py::login`, `security/ratelimit.py`; `tests/unit/test_server_security.py::test_argon2id_hash_and_verify`, `test_lockout_after_5_failures`; `tests/unit/test_retention_audit.py::test_rate_limiter_sliding_window`, `test_totp_login_flow`.
- Rủi ro còn lại: khóa tạm tính theo tài khoản nên kẻ tấn công có thể cố ý khóa phụ huynh 15 phút (DoS). `/auth/register` trả về 409 "Email này đã được đăng ký" nên dò được email đã đăng ký. Chưa kiểm mật khẩu đã bị lộ. Bộ giới hạn tần suất nằm trong RAM, tính riêng cho từng tiến trình.

#### T12. IDOR giữa các phụ huynh

Mô tả: phụ huynh khác đổi `child_id`, `device_id` hoặc `request_id` trên URL để đọc hoặc sửa dữ liệu của gia đình khác; trẻ đọc dữ liệu của anh chị em.

- Phân loại: STRIDE I, E; tác nhân là phụ huynh khác hoặc trẻ; tài sản A1, A3.
- Biện pháp: mọi truy vấn lọc theo `parent_id` ngay trong câu truy vấn (`owned_child`, `owned_device`, phép nối `Child.parent_id`). ID không thuộc người gọi trả về 404, không để lộ việc bản ghi có tồn tại. Vai trò `child-view` lấy `child_id` từ phiên, không lấy từ URL.
- Bằng chứng: `server/app/security/deps.py::owned_child`, `owned_device`, `require_child_view`; `server/app/routers/parent.py`, `routers/child.py`; `tests/integration/test_05_idor.py::test_parent_b_cannot_access_parent_a`, `test_child_view_reads_only_own_data`.
- Rủi ro còn lại: endpoint mới phải tự tuân thủ mẫu này; chưa có kiểm tra tự động bắt buộc cho mọi route.

#### T14. MITM giữa agent và máy chủ

Mô tả: kẻ tấn công dựng Wi-Fi giả, cài CA giả vào máy để chặn bắt HTTPS, hoặc giả máy chủ để đẩy lệnh, chính sách hay lấy token.

- Phân loại: STRIDE T, I; tác nhân là kẻ tấn công mạng hoặc trẻ; tài sản A3, A5.
- Biện pháp: TLS tối thiểu phiên bản 1.2 (`ssl.TLSVersion.TLSv1_2`). Agent ghim SHA-256 của SPKI chứng chỉ máy chủ và kiểm ngay sau bắt tay, trước khi gửi bất kỳ byte HTTP nào. WebSocket gửi token ở thông điệp đầu tiên sau khi đã kiểm pin. Chính sách vẫn phải đúng chữ ký Ed25519 dù kênh truyền bị chiếm.
- Bằng chứng: `agent/ogk_agent/sync/pinning.py::open_pinned_socket`, `check_pin`, `PinnedHTTPSConnection`; `tests/integration/test_04_07_offline_pin.py::test_7_agent_rejects_mismatched_pin` (pin sai thì từ chối, mã ghép đôi không bị tiêu hao).
- Rủi ro còn lại: không cấu hình `ca_file` thì agent tắt kiểm tra chuỗi chứng chỉ và tên máy, chỉ dựa vào pin (an toàn tương đương nếu pin đúng). Đổi chứng chỉ máy chủ thì phải cấu hình lại pin trên mọi máy. Phía trình duyệt của phụ huynh dùng CA tự ký của phòng lab; thói quen bấm bỏ qua cảnh báo chứng chỉ là rủi ro MITM ở phía dashboard.

#### T15. Lộ CSDL

Mô tả: tệp `ogk.db` hoặc bản sao lưu bị đánh cắp.

- Phân loại: STRIDE I; tác nhân là kẻ đánh cắp CSDL; tài sản A1, A2, A5.
- Biện pháp: AES-256-GCM (nonce 96 bit ngẫu nhiên, có xác thực) cho `children.display_name`, `children.avatar_image`, `parents.totp_secret`, `devices.fingerprint`. SHA-256 cho mã phiên, access token, refresh token, mã ghép đôi và mã đăng nhập của trẻ. Argon2id cho mật khẩu và bản băm gỡ cài đặt. Khóa `OGK_DATA_KEY` lấy từ biến môi trường hoặc `.env` (không ghi cứng trong mã, nằm trong `.gitignore`).
- Bằng chứng: `server/app/security/crypto.py::EncryptedText`, `sha256_hex`; `server/app/config.py::get_settings`; `tests/unit/test_server_security.py::test_encrypted_columns_not_plaintext_in_db`, `test_aes_gcm_roundtrip_and_tamper`; `tests/unit/test_forbidden.py::test_no_secrets_committed`.
- Rủi ro còn lại: email phụ huynh, tên ứng dụng, tên miền, lý do yêu cầu và nhật ký kiểm toán được lưu bản rõ. Nếu toàn bộ máy chủ bị chiếm thì `.env` nằm cùng máy và khóa bị lộ. Chưa có cơ chế xoay vòng khóa.

#### T16. Giả mạo chính sách

Mô tả: kẻ tấn công tự tạo chính sách "không giới hạn" có chữ ký hợp lệ.

- Phân loại: STRIDE T, S; tác nhân là trẻ hoặc kẻ tấn công mạng; tài sản A3.
- Biện pháp: chữ ký Ed25519 trên JSON chuẩn hóa (sắp xếp khóa, không khoảng trắng). Agent chỉ giữ khóa công khai, nên lấy được khóa cũng không ký được (khác với HMAC dùng chung khóa, QĐ6). Sai chữ ký thì agent giữ chính sách cũ và ghi sự cố.
- Bằng chứng: `server/app/security/signing.py::PolicySigner`, `canonical_json`; `agent/ogk_agent/core/policy.py::verify_envelope`; `tests/unit/test_server_security.py::test_policy_signature_detects_tamper`; `tests/unit/test_agent_policy_tokens.py::test_agent_rejects_tampered_and_older_policy`; `tests/integration/test_01_03_sync.py::test_policy_with_tampered_signature_rejected`.
- Rủi ro còn lại: khóa riêng được lưu dạng PEM không mã hóa tại `server/instance/policy_signing_key.pem`, nên chiếm được máy chủ là giả được chính sách. Chưa có cơ chế xoay vòng khóa ký.

#### T17. Làm ngập API

Mô tả: kẻ tấn công gửi đăng nhập hàng loạt, lô sự kiện khổng lồ hoặc mở nhiều kết nối WebSocket.

- Phân loại: STRIDE D; tác nhân là kẻ tấn công mạng hoặc thiết bị bị chiếm; tài sản A8.
- Biện pháp: giới hạn tần suất theo cửa sổ trượt cho mỗi IP (toàn hệ thống 600 yêu cầu mỗi phút, `/auth` 20 yêu cầu mỗi phút; `/enroll` và `/child/login` cùng mức 20 yêu cầu mỗi phút với bộ đếm riêng). Thân yêu cầu tối đa 1 MB. Lô sự kiện tối đa 500, sự cố tối đa 50; danh sách id lệnh xác nhận được kiểm kiểu (sai trả về 422). Danh sách yêu cầu và nhật ký được phân trang, tối đa 100 dòng mỗi trang. WebSocket: thông điệp đầu tiên phải là `type=auth` kèm token hợp lệ trong vòng 10 giây; sau đó cứ 30 giây không có tin, máy chủ kiểm lại token và thiết bị, đóng kết nối (mã 4401) nếu thiết bị bị thu hồi hoặc token hết hạn.
- Bằng chứng: `server/app/main.py::security_middleware`, `security/ratelimit.py::SlidingWindowLimiter`, `server/app/schemas/__init__.py`, `routers/device.py::device_ws`; `tests/unit/test_retention_audit.py::test_rate_limiter_sliding_window`; `tests/integration/test_p5_and_hardening.py::test_ws_requires_auth_message_type`.
- Rủi ro còn lại: bộ giới hạn tần suất nằm trong RAM, tính riêng cho từng tiến trình, mất khi khởi động lại và không chia sẻ khi chạy nhiều worker. Giới hạn kích thước chỉ dựa vào header `Content-Length`, nên yêu cầu chunked không có header này không bị chặn sớm. WebSocket không đi qua middleware giới hạn tần suất (kết nối chưa xác thực vẫn chiếm chỗ tối đa 10 giây). Nhiều người dùng sau cùng một NAT dùng chung hạn mức của một IP.

#### T18. Chối bỏ hành động

Mô tả: một bên phủ nhận hành động đã làm, ví dụ "tôi không đổi luật", "con không hề xin thêm giờ", "tôi chưa từng đồng ý".

- Phân loại: STRIDE R; tác nhân là phụ huynh hoặc trẻ; tài sản A7.
- Biện pháp: nhật ký kiểm toán chỉ ghi thêm, không có API sửa hoặc xóa; "Xóa toàn bộ dữ liệu" không xóa nhật ký mà chỉ thêm dòng `data.wipe` gắn với trẻ. Nhật ký ghi người thực hiện, thời điểm, IP, giá trị cũ và giá trị mới. Sự cố của agent được ghi với tác nhân `device`. Có bản ghi đồng ý (`consents`) và dòng `consent.given`. Yêu cầu của trẻ được lưu kèm phản hồi.
- Bằng chứng: `server/app/services/audit.py::record`, `routers/parent.py::list_audit` (chỉ có GET), `services/wipe_service.py`, `services/device_service.py::create_pairing`; `tests/unit/test_retention_audit.py::test_audit_has_no_update_or_delete_api`, `test_policy_change_audited_with_old_new_and_friendly_text`; `tests/integration/test_privacy_hardening.py::test_wipe_keeps_audit_and_clears_unsent_child_text`.
- Rủi ro còn lại: người vận hành có quyền ghi tệp SQLite sửa được nhật ký (chưa có chuỗi băm chống sửa). Nhật ký chỉ giữ 90 ngày. Xóa hồ sơ trẻ sẽ xóa theo (cascade) nhật ký và bản ghi đồng ý của trẻ đó, chỉ còn dòng `child.deleted` không có tên trẻ.

#### T19. Lộ trang của trẻ

Mô tả: mã đăng nhập `child-view` bị lộ, hoặc phiên `child-view` còn lưu trên trình duyệt dùng chung.

- Phân loại: STRIDE I; tác nhân là người dùng chung máy hoặc tiến trình cục bộ; tài sản A1.
- Biện pháp: mã có hạn 2 phút, dùng một lần, chỉ lưu SHA-256, đặt sau dấu `#` trong URL nên không vào log máy chủ. Phiên `child-view` chỉ đọc dữ liệu của chính trẻ, hạn 2 giờ.
- Bằng chứng: `server/app/routers/device.py::child_login_code`, `routers/child.py::child_login`; `agent/ogk_agent/runtime.py::child_web_url`; `tests/integration/test_05_idor.py::test_child_view_reads_only_own_data`.
- Rủi ro còn lại: cookie phiên 2 giờ còn trên trình duyệt, nên anh chị em dùng chung tài khoản Windows có thể xem báo cáo của nhau trong thời gian đó.

#### T20. Rút mạng lâu ngày

Mô tả: trẻ rút mạng hoặc chặn máy chủ OGK để chờ chính sách hết hạn rồi thoát kiểm soát (P5).

- Phân loại: STRIDE T, D; tác nhân là trẻ; tài sản A3, A4.
- Biện pháp: mặc định N = 7 ngày, chế độ fail-closed có giới hạn: vẫn áp quota, lịch và bộ lọc của chính sách lưu đệm; nhóm giáo dục và NT6 luôn mở. Khi hết hạn, agent ghi sự cố `policy_expired` một lần (gửi khi có mạng) và thông báo cho trẻ. Phương án `fail_open` (do phụ huynh tự chọn) tắt đồng thời khóa thời gian, lọc DNS và chặn ứng dụng, kèm thông báo đúng cho trẻ.
- Bằng chứng: `agent/ogk_agent/runtime.py::expired`, `expired_limited`, `expired_fail_open`, `_check_expiry`; `dns/matcher.py::DomainMatcher.decide`; `tests/integration/test_p5_and_hardening.py::test_p5_fail_closed_limited_keeps_rules_but_opens_education`, `test_p5_fail_open_disables_all_enforcement`.
- Rủi ro còn lại: nếu phụ huynh chọn `fail_open`, rút mạng N ngày là vượt được kiểm soát (QĐ5). Nhóm chốt mặc định là fail-closed có giới hạn (vẫn mở NT6 và nhóm giáo dục).

#### T21. Proxy HTTP tùy chọn bị dùng để chặn bắt nội dung

Mô tả: proxy HTTP tùy chọn của OGK bị biến thành công cụ MITM.

- Phân loại: STRIDE I, E; tác nhân là phụ huynh lạm dụng hoặc kẻ tấn công cục bộ; tài sản A1 (quyền riêng tư của trẻ).
- Biện pháp: proxy F2.8 mặc định tắt và chỉ nghe trên 127.0.0.1. Với HTTPS, proxy chỉ đọc tên máy trong `CONNECT` rồi chuyển nguyên byte; không có mã giải mã TLS và không cài CA. Proxy không ghi URL hay đường dẫn; khi chặn chỉ báo tên miền cấp hai.
- Bằng chứng: `agent/ogk_agent/dns/http_proxy.py::HttpFilterProxy._tunnel`, `path_blocked`; `tests/integration/test_http_proxy.py::test_connect_blocks_by_host_and_tunnels_without_decrypting`, `test_http_path_filter_and_forward`, `test_default_off`.
- Rủi ro còn lại: với HTTP không mã hóa, về mặt kỹ thuật proxy thấy được đường dẫn để so luật, nhưng mã không lưu lại. Người sửa mã có thể thêm ghi log; đây là rủi ro chung của mọi phần mềm mã nguồn mở.

## 3. Checklist OWASP ASVS 4.0 (mức 1 và 2, rút gọn)

Các trạng thái: Đạt, Một phần, Chưa, Cần kiểm chứng (Admin). Mỗi mục ghi theo thứ tự: mã ASVS và yêu cầu, cách OGK đáp ứng, bằng chứng (tệp hoặc test), trạng thái.

### 3.1. Xác thực (V2)

- V2.1.1. Mật khẩu đủ dài (ASVS yêu cầu tối thiểu 12 ký tự). Đáp ứng: tối thiểu 10 ký tự theo đặc tả F5.1, tối đa 256 ký tự. Bằng chứng: `server/app/security/passwords.py::validate_password_policy`. Trạng thái: Một phần.
- V2.1.7. Kiểm mật khẩu đã bị lộ. Đáp ứng: chưa có (nếu làm phải chạy ngoại tuyến để không vi phạm C3). Bằng chứng: không có. Trạng thái: Chưa.
- V2.2.1. Chống tự động hóa bằng giới hạn tần suất và khóa tài khoản. Đáp ứng: 20 yêu cầu mỗi phút cho mỗi IP với `/auth`; khóa 15 phút sau 5 lần sai; lần sai và lần khóa được ghi kiểm toán. Bằng chứng: `routers/auth.py::login`, `security/ratelimit.py`; `test_lockout_after_5_failures`, `test_rate_limiter_sliding_window`. Trạng thái: Một phần (bộ giới hạn nằm trong RAM; cơ chế khóa tài khoản có thể bị lợi dụng để DoS).
- V2.4.1. Lưu mật khẩu bằng hàm một chiều có muối và chậm. Đáp ứng: Argon2id 64 MiB, t = 3, p = 4 (passlib). Bằng chứng: `security/passwords.py`; `test_argon2id_hash_and_verify`. Trạng thái: Đạt.
- V2.8.1 và V2.8.4. OTP theo thời gian; mỗi mã chỉ dùng một lần. Đáp ứng: TOTP (pyotp, `valid_window=1`), bí mật mã hóa AES-GCM; chưa chặn dùng lại cùng một mã trong cửa sổ hiệu lực. Bằng chứng: `routers/auth.py::login`, `totp_enable`; `test_totp_login_flow`. Trạng thái: Một phần.

### 3.2. Quản lý phiên (V3)

- V3.2.1 và V3.2.2. Cấp mã phiên mới khi đăng nhập; mã có entropy tối thiểu 64 bit. Đáp ứng: `create_session` sinh `secrets.token_urlsafe(32)` (256 bit) cho mỗi lần đăng nhập. Bằng chứng: `security/sessions.py::create_session`. Trạng thái: Đạt.
- V3.3.1. Đăng xuất hủy phiên phía máy chủ. Đáp ứng: `revoke_session` đặt `revoked = True`; cookie cũ bị từ chối. Bằng chứng: `security/sessions.py::revoke_session`; `test_logout_revokes_server_session`. Trạng thái: Đạt.
- V3.3.2. Hạn phiên tuyệt đối và nhàn rỗi, xác thực lại. Đáp ứng: hạn tuyệt đối 12 giờ cho phụ huynh và 2 giờ cho trang của trẻ (cookie); nhập lại mật khẩu cho thao tác nhạy cảm (ghép đôi, xóa dữ liệu, xóa hồ sơ trẻ, tạm nghỉ, tắt TOTP); chưa có hạn nhàn rỗi (cột `sessions.reauth_at` không dùng đã bị loại bỏ bằng migration `0003_bo_cot_reauth_at.py`). Bằng chứng: `config.py::session_hours`, `routers/child.py::child_login`, `routers/parent.py::delete_child`. Trạng thái: Một phần.
- V3.4.1 đến V3.4.3. Cookie có `Secure`, `HttpOnly`, `SameSite`. Đáp ứng: `ogk_session` và `ogk_child_session` đều có `HttpOnly; Secure; SameSite=Lax; Path=/`. Bằng chứng: `security/sessions.py`; `test_session_cookie_flags`, `test_child_page_in_same_browser_does_not_log_parent_out`. Trạng thái: Đạt.

### 3.3. Kiểm soát truy cập (V4)

- V4.1.3 và V4.2.1. Đặc quyền tối thiểu; chống IDOR. Đáp ứng: các vai trò `parent`, `child-view`, `admin`; lọc `parent_id` ở tầng truy vấn, trả về 404 cho ID không thuộc người gọi; `child-view` chỉ đọc dữ liệu của chính trẻ; `admin` chỉ có `GET /api/v1/admin/overview` trả về số đếm, không có dữ liệu cá nhân (`require_admin`). Bằng chứng: `security/deps.py`, `routers/parent.py::admin_overview`; `test_parent_b_cannot_access_parent_a`, `test_child_view_reads_only_own_data`, `tests/integration/test_p5_and_hardening.py::test_admin_role_overview_without_personal_data`. Trạng thái: Đạt.
- V4.2.2 và V13.2.3. Chống CSRF cho thao tác ghi dùng cookie. Đáp ứng: token đồng bộ qua `X-CSRF-Token`, so sánh trong thời gian hằng, áp cho mọi POST, PUT, PATCH, DELETE; API thiết bị dùng Bearer nên được miễn. Bằng chứng: `main.py::security_middleware` (`CSRF_EXEMPT`); `test_csrf_required_for_writes`. Trạng thái: Đạt.

### 3.4. Kiểm tra đầu vào và mã hóa đầu ra (V5)

- V5.1.3 và V5.1.4. Kiểm tra đầu vào theo danh sách cho phép, kiểu dữ liệu chặt. Đáp ứng: Pydantic `extra="forbid"`, giới hạn độ dài và khoảng giá trị, regex tên miền, `type` sự kiện thuộc 9 loại, `subject` từ chối URL. Bằng chứng: `server/app/schemas/__init__.py`, `services/event_service.py::subject_is_safe`; `test_event_ingest_idempotent_and_rejects_urls`. Trạng thái: Đạt.
- V5.3.3 và V5.3.4. Mã hóa đầu ra chống XSS; truy vấn tham số hóa. Đáp ứng: React tự thoát ký tự cùng CSP `script-src 'self'`; SQLAlchemy ORM (không nối chuỗi SQL); phục vụ tệp tĩnh có kiểm path traversal (`resolve()` và `parents`). Bằng chứng: `main.py::_mount_dashboard`, `CSP`; `test_security_headers`. Trạng thái: Đạt (`style-src 'unsafe-inline'` còn mở).

### 3.5. Mật mã (V6)

- V6.2.1 và V6.2.2. Dùng thuật toán mật mã đã được phê duyệt; lỗi thì thất bại an toàn. Đáp ứng: AES-256-GCM (sai tag thì ném `InvalidTag`), Ed25519, SHA-256, Argon2id (thư viện `cryptography`, passlib). Bằng chứng: `security/crypto.py`, `security/signing.py`; `test_aes_gcm_roundtrip_and_tamper`, `test_policy_signature_detects_tamper`. Trạng thái: Đạt.
- V6.3.1. Số ngẫu nhiên từ CSPRNG. Đáp ứng: module `secrets` cho token và mã; `os.urandom(12)` cho nonce. Bằng chứng: `security/crypto.py::new_token`, `services/device_service.py::new_pairing_code`. Trạng thái: Đạt.
- V6.4.1 và V6.4.2. Quản lý bí mật, khóa không nằm trong mã. Đáp ứng: `OGK_DATA_KEY` lấy từ biến môi trường hoặc `.env` (sinh bởi `tools/gen_env.py`, nằm trong `.gitignore`); agent dùng DPAPI. Khóa ký Ed25519 là PEM không mã hóa; chưa có xoay vòng khóa. Bằng chứng: `config.py::get_settings`, `security/signing.py::PolicySigner`; `test_no_secrets_committed`. Trạng thái: Một phần.

### 3.6. Ghi log và xử lý lỗi (V7)

- V7.1.1. Không ghi mật khẩu hay token vào log. Đáp ứng: token chỉ nằm ở header hoặc thân yêu cầu; mã đăng nhập của trẻ nằm sau dấu `#`; agent không ghi token vào log. Bằng chứng: `runtime.py::child_web_url`, `sync/api_client.py`. Trạng thái: Đạt.
- V7.2.1 và V7.2.2. Ghi sự kiện xác thực và kiểm soát truy cập. Đáp ứng: ghi `login.success`, `login.failed`, `login.locked`, `consent.given`, `incident.uninstall_denied` và mọi thay đổi chính sách (giá trị cũ, giá trị mới, IP). Bằng chứng: `services/audit.py::record`, `routers/auth.py`; `test_policy_change_audited_with_old_new_and_friendly_text`. Trạng thái: Đạt.
- V7.3.3. Bảo vệ toàn vẹn nhật ký. Đáp ứng: không có API sửa hoặc xóa; "Xóa toàn bộ dữ liệu" không xóa nhật ký; tuy nhiên chưa có chuỗi băm hoặc chữ ký chống sửa trực tiếp trong SQLite, và xóa hồ sơ trẻ xóa theo nhật ký của trẻ đó. Bằng chứng: `routers/parent.py::list_audit`, `services/wipe_service.py`; `test_audit_has_no_update_or_delete_api`, `test_wipe_keeps_audit_and_clears_unsent_child_text`. Trạng thái: Một phần.

### 3.7. Bảo vệ dữ liệu (V8)

- V8.1 (phía máy khách). Bảo vệ dữ liệu lưu trên máy khách. Đáp ứng: DPAPI cho `token.bin`; ACL của `C:\ProgramData\OGK` chỉ cho SYSTEM và Administrators đọc, ghi, Users không có quyền; riêng `ipc\tray_token` cho Users quyền chỉ đọc; bộ đệm chính sách hỏng thì chuyển sang chính sách dự phòng thận trọng. Bằng chứng: `storage/secrets.py`, `install_agent_service.bat` bước 2, `ipc/local_api.py`, `core/policy.py::fallback_paired_policy`; `test_tray_token_in_separate_ipc_folder`, `test_tampered_cache_falls_back_to_conservative_policy`; thử trên máy ảo (`tests/results/m3_vuot_rao.md`). Trạng thái: Đạt.
- V8.2.1. Header chống lưu đệm cho dữ liệu nhạy cảm. Đáp ứng: `Cache-Control: no-store` cho mọi đường dẫn `/api/v1`. Bằng chứng: `main.py::security_middleware`. Trạng thái: Đạt.
- V8.3.1. Không đặt dữ liệu nhạy cảm trong URL. Đáp ứng: token nằm ở header; mã đăng nhập của trẻ nằm sau `#`; không có thông tin cá nhân trong query. Bằng chứng: `runtime.py::child_web_url`, QĐ8. Trạng thái: Đạt.
- V8.3.2 và V8.3.8. Người dùng xóa và xuất được dữ liệu; dữ liệu tự xóa theo thời hạn. Đáp ứng: xuất CSV và PDF; "Xóa toàn bộ dữ liệu của con tôi" trên máy chủ và agent; xóa hẳn hồ sơ trẻ (cascade, kể cả bản ghi đồng ý và chính sách); tự xóa sau 90 ngày. Chưa có chức năng xóa tài khoản phụ huynh. Bằng chứng: `services/wipe_service.py`, `routers/parent.py::delete_child`, `jobs/retention.py`, `services/report_export.py`; `test_6_wipe_server_and_agent`, `test_delete_child_profile_requires_name_and_password`, `test_retention_purges_older_than_90_days`, `test_reports_shared_csv_pdf`. Trạng thái: Một phần.

### 3.8. Truyền thông (V9)

- V9.1.1. Mọi kết nối dùng TLS. Đáp ứng: dashboard, API và WebSocket chỉ đi qua HTTPS hoặc WSS tại `https://localhost:8443`, kể cả khi demo. Bằng chứng: `main.py::run`, `sync/pinning.py`. Trạng thái: Đạt.
- V9.1.2 và V9.1.3. Chỉ dùng TLS 1.2 trở lên với bộ mã mạnh. Đáp ứng: agent ép tối thiểu `TLSv1_2`; máy chủ dùng mặc định của Python và Uvicorn (tối thiểu 1.2 với `PROTOCOL_TLS_SERVER`), chưa cấu hình bộ mã tường minh. Đo ngày 23/12/2026 trên cổng 8443, thử 155 bộ mã: máy chủ từ chối TLS 1.0 và 1.1, nhận TLS 1.3 và TLS 1.2 với năm bộ mã, tất cả đều dùng ECDHE (ba bộ AEAD, hai bộ CBC với SHA-2). Bằng chứng: `sync/pinning.py::make_ssl_context`, `main.py::run`. Trạng thái: Đạt.
- V9.2.1 và V9.2.4. Chứng chỉ tin cậy; kiểm chứng chỉ phía máy khách. Đáp ứng: agent ghim SPKI (kiểm trước khi gửi dữ liệu); dashboard dùng CA tự ký của phòng lab. Bằng chứng: `tools/gen_certs.py`, `sync/pinning.py`; `test_7_agent_rejects_mismatched_pin`. Trạng thái: Một phần (phía trình duyệt).

### 3.9. API (V13)

- V13.1.3 và V13.2.1. API không lộ dữ liệu nhạy cảm qua URL; giới hạn phương thức HTTP. Đáp ứng: mỗi route khai báo phương thức cụ thể; ID trên URL luôn được lọc quyền sở hữu; OpenAPI ở `/api/v1/docs`. Bằng chứng: `server/app/routers/*.py`. Trạng thái: Đạt.
- V13.1 (bổ sung). Giới hạn kích thước, tần suất, phân trang; xác thực kênh kết nối lâu dài. Đáp ứng: tối đa 1 MB (theo `Content-Length`), giới hạn tần suất theo IP, phân trang tối đa 100 dòng; WebSocket bắt buộc thông điệp `type=auth`, kiểm lại token sau mỗi 30 giây nhàn rỗi, đóng với mã 4401 khi thiết bị bị thu hồi; WebSocket chưa có giới hạn tần suất. Bằng chứng: `main.py`, `schemas/__init__.py`, `routers/device.py::device_ws`; `test_ws_requires_auth_message_type`. Trạng thái: Một phần.

### 3.10. Cấu hình (V14)

- V14.1 (bổ sung, F5.7). Cấu hình hệ điều hành an toàn: tài khoản của trẻ không phải Admin, thư mục cấu hình chỉ SYSTEM và Admin được ghi. Đáp ứng: `icacls` trong `install_agent_service.bat`; agent cảnh báo và ghi sự cố `admin_user_warning` nếu người dùng hiện tại thuộc nhóm Administrators. Bằng chứng: `runtime.py::start_services`; thử trên máy ảo (`tests/results/m3_vuot_rao.md`). Trạng thái: Đạt.
- V14.2.1. Ghim phiên bản phụ thuộc. Đáp ứng: `server/requirements.txt`, `agent/requirements.txt` dùng `==`; dashboard có `dashboard/package-lock.json`. Bằng chứng: các tệp nêu trên. Trạng thái: Đạt.
- V14.3.2. Tắt chế độ debug, không lộ thông tin thừa. Đáp ứng: không bật debug; lỗi trả về thông báo tiếng Việt chung; OpenAPI và Swagger UI công khai (đặc tả yêu cầu có OpenAPI). Bằng chứng: `main.py::create_app`. Trạng thái: Một phần.
- V14.4.3 đến V14.4.7. Header bảo mật: CSP, `nosniff`, `Referrer-Policy`, chống nhúng khung, HSTS. Đáp ứng: CSP từ `default-src 'self'` đến `frame-ancestors 'none'`; `X-Content-Type-Options: nosniff`; `Referrer-Policy: no-referrer`; `X-Frame-Options: DENY`; `Permissions-Policy`; `Strict-Transport-Security: max-age=31536000` (không có `includeSubDomains` và preload vì không áp dụng được cho `localhost` và CA tự ký). Bằng chứng: `main.py::security_middleware`; `test_security_headers`. Trạng thái: Một phần (HSTS không preload).

## 4. Tổng hợp rủi ro còn lại cần ưu tiên xử lý

Các hướng xử lý dưới đây là đề xuất, chưa được thực hiện.

1. Ưu tiên cao. Rủi ro: DPAPI phạm vi máy chỉ an toàn nhờ ACL (đã thử đúng trên máy ảo); trẻ có tài khoản Admin thì lớp này mất tác dụng. Liên quan: T07, T08. Hướng xử lý: giữ tài khoản của trẻ là tài khoản chuẩn; cân nhắc DPAPI phạm vi tài khoản SYSTEM.
2. Ưu tiên trung bình. Rủi ro: bộ đệm chính sách hỏng khi ngoại tuyến dẫn tới áp chính sách dự phòng mặc định thay vì luật riêng của phụ huynh. Liên quan: T05. Hướng xử lý: giữ thêm một bản sao hợp lệ gần nhất để khôi phục.
3. Ưu tiên trung bình. Rủi ro: giả nhịp "biểu tượng đang hiện" qua API cục bộ. Liên quan: T09, T13. Hướng xử lý: Tray ký nhịp bằng khóa chỉ Tray và dịch vụ biết, hoặc dịch vụ tự kiểm tiến trình Tray bằng PID và đường dẫn tệp.
4. Ưu tiên trung bình. Rủi ro: bộ giới hạn tần suất nằm trong RAM, giới hạn kích thước chỉ theo `Content-Length`, WebSocket không bị giới hạn. Liên quan: T17. Hướng xử lý: giới hạn ở tầng Uvicorn hoặc reverse proxy; đếm byte thực tế khi đọc thân yêu cầu.
5. Ưu tiên trung bình. Rủi ro: khóa ký Ed25519 không được mã hóa và không xoay vòng. Liên quan: T16. Hướng xử lý: lưu khóa có bảo vệ (DPAPI hoặc biến môi trường) và xây dựng quy trình xoay vòng với hai khóa công khai.
6. Ưu tiên thấp. Rủi ro: dò được email qua `/auth/register`; cơ chế khóa tài khoản bị lợi dụng. Liên quan: T11. Hướng xử lý: dùng thông báo chung; khóa theo cặp tài khoản và IP.
7. Ưu tiên thấp. Rủi ro: phiên không có hạn nhàn rỗi. Liên quan: T10. Hướng xử lý: hiện thực hạn nhàn rỗi 30 đến 60 phút.
8. Ưu tiên thấp. Rủi ro: bản băm gỡ cài đặt ngoại tuyến không cập nhật khi đổi mật khẩu; mã TOTP dùng lại được trong cửa sổ hiệu lực. Liên quan: T07, T11. Hướng xử lý: gửi bản băm mới qua lệnh; lưu bước thời gian TOTP đã dùng.

## 5. Ghi chú về các test được trích dẫn

Toàn bộ test nêu trong tài liệu này nằm trong `tests/unit/` và `tests/integration/`, chạy bằng `run_tests.bat` (hoặc `.venv\Scripts\python -m pytest`), không cần Internet và không cần quyền Admin. Tài liệu này không ghi kết quả chạy; kết quả lần chạy thật được lưu ở `tests/results/`, ảnh chụp cửa sổ kiểm thử là `tests/results/run_tests_window.png`. Các hạng mục "Cần kiểm chứng (Admin)" còn lại được thực hiện theo `docs/CHUA_KIEM_CHUNG.md` trên máy ảo, không thử trên trẻ em thật hay trên máy của người khác (C4).
