# Quyết định thiết kế

Mỗi quyết định: bối cảnh → lựa chọn → lý do → hệ quả. Các quyết định bên dưới đã được **chốt cho bản nộp** (19/12/2026) để cả nhóm thống nhất bảo vệ khi vấn đáp.

## QĐ0. Đối chiếu đề bài

Trong các phiên làm việc 16–20/11/2026, thư mục **chưa có** tệp đề, nên hiện thực bám theo `PROMPT_OGK.md` (tệp yêu cầu nội bộ của nhóm, xem trong lịch sử commit). Tệp đề `DoAn_UD_QL_SD_PC_TreEm.pdf` được thêm vào repo ngày 22/11/2026 và dùng để rà soát, đối chiếu trong tháng 12. *(Đã chốt: nhóm sử dụng `PROMPT_OGK.md` làm đặc tả chuẩn cho đồ án; điểm nào khác với đề gốc thì ghi bổ sung vào mục này khi nộp.)*

## QĐ1. Môi trường và thư viện

| Quyết định | Lý do |
|---|---|
| Python 3.14 (máy phát triển), hỗ trợ ≥ 3.11 | Đề yêu cầu 3.11+; `setup.bat` kiểm tra phiên bản |
| Node.js 26 LTS dạng **portable** ở `.tools\node` (không commit) | Máy phát triển không có Node và không có quyền cài hệ thống; người dùng đã đồng ý tải bản zip chính thức (đã kiểm SHA-256). `dashboard/dist` được commit nên máy chấm không cần Node |
| Không thêm `python-dotenv`, tự viết hàm đọc `.env` 10 dòng | Giữ danh sách phụ thuộc trong phạm vi đề cho phép |
| Agent gọi API bằng `http.client` (thư viện chuẩn) thay vì `httpx` | Ghim chứng chỉ phải kiểm **trước khi** gửi request; với `http.client` chỉ cần ghi đè `connect()` — dễ giải thích từng dòng |
| `argon2-cffi` trong `agent/requirements.txt` | Là phụ thuộc của `passlib[argon2]` (đề cho phép); agent cần để đối chiếu bản băm gỡ cài đặt khi ngoại tuyến (F4.5) |
| Phông chữ web qua gói npm `@fontsource/*` (đóng gói vào bản build) | Phông nằm trong repo/bản build, không tải từ mạng (C3). Bản TTF cho PDF và Tray lưu ở `assets/fonts` (giấy phép OFL kèm theo) |
| Recharts cho biểu đồ | Đề gợi ý; có nhãn số + bảng dữ liệu thay thế |
| Playwright chỉ trong `requirements-dev.txt`, dùng Edge có sẵn | Không nằm trong sản phẩm (mục 8.4) |

## QĐ2. Lọc web bằng DNS proxy cục bộ (thay vì WFP/proxy HTTPS)

Xem bảng so sánh M2 trong báo cáo kỹ thuật. Tóm tắt: DNS proxy đủ chính xác ở mức tên miền, không cần giải mã TLS (tôn trọng NT2), hiện thực được bằng Python thuần trong thời gian đồ án, ảnh hưởng hiệu năng nhỏ. Giới hạn đã chấp nhận: không lọc theo đường dẫn, bị vượt bởi DoH/VPN/IP thẳng (có đối phó một phần — M3).

## QĐ3. Nhóm "chưa phân loại" mặc định CHO PHÉP

Bảng phân loại chỉ có ~220 mục; Internet có hàng trăm triệu tên miền, kể cả CDN mà trang giáo dục phụ thuộc (ví dụ `kastatic.org`, `gstatic.com`). Chặn mặc định sẽ gây dương tính giả lớn trên trang học tập (vi phạm chỉ tiêu 0 dương tính giả), làm trẻ và phụ huynh mất niềm tin. Bù lại: nhóm "không phù hợp" luôn chặn, SafeSearch bắt buộc, phụ huynh tự đổi sang "Chặn" nếu muốn chế độ danh sách trắng. *(Đã chốt: giữ mặc định **CHO PHÉP**.)*

## QĐ4. Chính sách mặc định cho trẻ 6–11 tuổi

Giáo dục: cho phép · Giải trí phù hợp: cho phép (trong quota chung) · Mạng xã hội: chặn (đa số mạng xã hội yêu cầu ≥ 13 tuổi) · Trò chơi: theo ngân sách nhóm 45 phút/ngày · Không phù hợp: chặn (cố định) · Chưa phân loại: cho phép (QĐ3). Quota mặc định 90 phút ngày thường / 150 phút cuối tuần.

**Lịch tuần mặc định không giới hạn khung giờ** — chỉ giới hạn tổng thời lượng. Lý do: tránh máy bị khóa ngay khi vừa ghép đôi (đặc biệt khi demo buổi tối); phụ huynh chọn mẫu "Ngày đi học + Cuối tuần" bằng một nút. *(Đã chốt: giữ mặc định không giới hạn khung giờ.)*

## QĐ5. Chính sách hết hạn khi mất kết nối (P5) *(Đã chốt)*

Mặc định **N = 7 ngày, fail-closed có giới hạn**: vẫn áp quota, lịch, bộ lọc của chính sách cache; danh sách NT6 và nhóm giáo dục luôn mở; trẻ và phụ huynh được báo. Cấu hình được (`offline.expiry_days`, `offline.mode` trên trang Thời gian).

| | Fail-closed có giới hạn (chọn) | Fail-open |
|---|---|---|
| Ưu | Trẻ không thể "vượt rào" chỉ bằng cách rút dây mạng 7 ngày; an toàn nội dung giữ nguyên | Không bao giờ chặn nhầm khi phụ huynh quên gia hạn; không làm gián đoạn học tập |
| Nhược | Nếu server hỏng lâu, luật cũ có thể không còn phù hợp | Rút mạng là vượt rào được — biến OGK thành vô dụng với trẻ hiểu biết |
| Giảm thiểu | Giáo dục + NT6 luôn mở; phụ huynh gỡ hợp pháp được bằng mật khẩu ngoại tuyến (F4.5) | — |

## QĐ6. Chữ ký số Ed25519 thay cho HMAC (F4.3)

HMAC dùng cùng một khóa để tạo và kiểm tra → khóa phải nằm trên máy trẻ → trẻ rành máy tính có thể lấy khóa và tự tạo chính sách. Ed25519: agent chỉ giữ **khóa công khai**. Chống phát lại: agent từ chối `version` nhỏ hơn phiên bản đang dùng.

## QĐ7. Thời gian và khóa

| Quyết định | Lý do |
|---|---|
| Giờ tin cậy = mốc + `time.monotonic()`, mốc chỉ cập nhật theo giờ máy chủ; ngưỡng 120 giây | Xem M6. 120 giây ≫ sai lệch đồng hồ/độ trễ mạng bình thường, ≪ lợi ích gian lận |
| Ngoại tuyến + đồng hồ nhảy **tới** quá ngưỡng → chấp nhận (vẫn ghi sự cố) | Đồng hồ đơn điệu có thể không đếm lúc máy ngủ; nếu không chấp nhận, sáng hôm sau máy ngoại tuyến không sang ngày mới → khóa nhầm. Nhảy **lùi** không bao giờ được chấp nhận. Rủi ro: trẻ ngoại tuyến đặt giờ tới ngày mai để có quota mới — chỉ khả thi khi tài khoản trẻ có quyền đổi giờ (tài khoản chuẩn mặc định không có). *(Đã chốt: chấp nhận và ghi rõ trong mô hình đe dọa.)* |
| Hết quota → cảnh báo 10/5/1 phút → ân hạn 60 giây → khóa. Hết khung giờ (lịch) → khóa ngay tại ranh giới (có cảnh báo trước) | Đề yêu cầu "ngoài khung giờ khóa trong 5 giây"; ân hạn dành cho hết quota |
| 60 giây ân hạn **không tính** vào giờ đã dùng (cả thời lượng ứng dụng) | Đây là phần OGK cho thêm để lưu bài. Bản cũ vẫn trừ, nên bố mẹ cho 15 phút thì máy phải bù phút đó và dashboard ghi "đã cho thêm 16 phút" |
| "Khóa máy" trên dashboard hỏi phụ huynh: **khóa sau 60 giây** (con thấy đếm ngược, kịp lưu bài) hay **khóa ngay**. Bấm thêm lần nữa không kéo dài 60 giây; máy đang khóa sẵn thì khóa luôn; mở khóa hoặc cho thêm giờ thì hủy; tắt máy giữa chừng thì bật lại vẫn khóa | Khóa liền làm con giật mình giữa lúc làm bài. Vẫn giữ Khóa ngay vì đề yêu cầu lệnh khẩn có hiệu lực dưới 5 giây |
| "Mở khóa" trên dashboard hỏi phụ huynh: cho thêm 15/30/60 phút, chỉ mở khóa và **giữ giới hạn**, hay mở đến **hết hôm nay**. "+15 phút" cũng mở được khi đang ngoài khung giờ | Bản đầu bấm Mở khóa là bỏ giới hạn cả ngày mà không nói rõ; dùng thử ngày 24/12/2026 thì chính nhóm cũng hiểu nhầm. Hết giờ mà chọn giữ giới hạn thì máy con hiện màn hình hết giờ |
| Giờ cho thêm (nút +15, duyệt yêu cầu, thưởng nhiệm vụ) cộng vào **hạn mức của riêng hôm đó**; hạn mức đã đặt cho các ngày không đổi. Phụ huynh đổi hạn mức của hôm nay thì phần cho thêm hết hiệu lực, máy tính đúng theo số mới | Trước đây hai bên hiện "đã dùng 76 trên 45 phút", khó hiểu. Cộng dồn thì đặt 75 phút mà máy lại cho 105 phút. Server tính từ số đã dùng và số còn lại máy con báo về, theo đúng bản luật máy đang giữ (`report_service.today_quota`) |
| Nhóm ngân sách đếm khi có ứng dụng của nhóm đang **chạy** (không theo dõi cửa sổ đang được chọn) | Không cần đọc thông tin cửa sổ (tối thiểu dữ liệu). Hệ quả: game chạy nền vẫn bị trừ ngân sách |

## QĐ8. Kết nối agent ↔ server

| Quyết định | Lý do |
|---|---|
| Token thiết bị dạng chuỗi ngẫu nhiên, server chỉ lưu SHA-256 (không dùng JWT) | Thu hồi tức thì bằng cách xóa bản ghi; đơn giản để giải thích |
| WebSocket gửi token ở **thông điệp đầu tiên**, sau khi đã kiểm pin | Không lộ token cho server giả |
| Agent kết nối IPv4 trước | Trên Windows, `localhost` phân giải `::1` trước; server nghe IPv4 → mỗi lần thử ::1 tốn ~2 giây, làm lệnh khẩn trễ |
| Mã đăng nhập trang của trẻ đặt sau dấu `#` trong URL | Phần sau `#` không gửi lên server/không vào log |

## QĐ9. Dữ liệu và quyền riêng tư

| Quyết định | Lý do |
|---|---|
| Thêm bảng `daily_usage` (tổng giây/ngày/thiết bị từ heartbeat) ngoài bảng `events` 7 cột | Tổng thời gian dùng máy không suy ra đúng được từ các `app_stop` chồng nhau; bảng này không chứa tên ứng dụng/miền. Đã giải trình trong PRIVACY.md |
| `domain_query` gộp: ≤ 1 sự kiện / tên miền cấp hai / 5 phút, `duration_sec = 300` | Không ghi từng truy vấn (NT2); "phút ước lượng" = số khoảng 5 phút |
| Nhật ký kiểm toán cũng giữ 90 ngày | Thống nhất thời hạn lưu; tác vụ dọn của hệ thống không phải "API sửa/xóa" |
| Xóa toàn bộ dữ liệu của trẻ **giữ lại** thiết bị và chính sách | Để máy vẫn được bảo vệ sau khi xóa lịch sử |
| Mã ghép đôi yêu cầu nhập lại mật khẩu; server lưu Argon2id của mật khẩu làm "bản băm gỡ cài đặt" gửi xuống agent | F4.5 cần xác minh ngoại tuyến; dùng Argon2id (64 MiB) để dò ngược rất tốn kém |

## QĐ10. Trang chặn HTTPS

DNS trả 127.0.0.1; HTTP thấy trang giải thích; HTTPS thì trình duyệt chỉ báo lỗi kết nối vì OGK **không** cài CA để giải mã (MITM trái NT2). Bù lại, Tray bật thông báo có lý do và nút "Em nghĩ trang này bị chặn nhầm" ngay khi DNS chặn. Trình duyệt nhớ địa chỉ nên lần mở sau không hỏi DNS nữa; `dns/tls_notice.py` nghe `127.0.0.1:443`, chỉ đọc tên trang trong lời chào TLS (trường SNI) rồi từ chối, để lần nào mở lại trẻ cũng thấy lý do.

## QĐ11. Bộ dữ liệu kiểm thử

50 tên miền (20 giáo dục, 10 giải trí, 8 mạng xã hội, 7 trò chơi, 5 DoH) + tệp riêng 10 tên miền mô phỏng trung tính (`*.example`, `*.test`, `*.invalid`). Tỉ lệ chặn tính trên tập "cần chặn" (30 miền trong kịch bản hết ngân sách trò chơi). Chi tiết `tests/data/README.md`. *(Đã chốt cách đếm.)*

## QĐ12. Phân loại một số tên miền gây tranh luận

- Báo điện tử (VnExpress, Tuổi Trẻ…) → "giải trí phù hợp lứa tuổi".
- Zalo → "mạng xã hội" (bị chặn mặc định) dù nhiều lớp học dùng Zalo: phụ huynh thêm vào "Luôn cho phép" nếu cần.
- YouTube → "giải trí" kèm Restricted Mode qua DNS.

## QĐ13. Dịch vụ Windows chạy bằng `pythonservice.exe` của môi trường ảo

Dự định ban đầu là `python.exe -m ogk_agent.service` vì lo `pythonservice.exe` không tìm được DLL/`sys.path` trong môi trường ảo. Khi đo trên máy ảo ngày 23/12/2026 thì thấy pywin32 thực tế đăng ký `.venv\pythonservice.exe`, và dịch vụ chạy ổn định dưới LocalSystem, nên giữ cách này và sửa lại mã, tài liệu cho khớp. Mã được chép vào `%ProgramFiles%\OGK` để tài khoản trẻ không sửa được. Đã cài và chạy trên máy ảo từ 21/12/2026 (danh sách mục đã thấy chạy: đầu `docs/CHUA_KIEM_CHUNG.md`).

## QĐ14. Cổng DNS ở chế độ dev: 5353, dự phòng 15353

Đề quy định DNS proxy chế độ dev ở `127.0.0.1:5353`. Thực tế trên máy phát triển (Windows 11), UDP 5353 đã bị **dịch vụ mDNS của Windows** giữ (`WinError 10013`), cổng 5354 cũng bị Bonjour dùng. Agent thử 5353 trước, nếu bận thì dùng **15353** và ghi cảnh báo; Tray/trạng thái hiện cổng đang dùng (`dns_port`). Kiểm tra: `.venv\Scripts\python tools\dns_dev_check.py` (dùng `dnslib.client`). **Phát hiện khi kiểm thử:** trên máy phát triển, `nslookup -port=15353 … 127.0.0.1` của Windows không gửi gói nào tới cổng đó (đã nghe thử bằng socket UDP/TCP, 0 gói) nên không dùng được để kiểm tra chế độ dev; kết quả thật với DNS thượng nguồn Internet ở `tests/results/dns_dev_check.txt`. Chế độ service dùng cổng 53 nên `nslookup` dùng bình thường (CHUA_KIEM_CHUNG mục 2).

## QĐ16. Sửa đổi sau khi rà giao thức và mô hình mối đe dọa (2026-11-17)

Hai lượt rà soát tài liệu (giao thức; quyền riêng tư + STRIDE) đối chiếu mã với đặc tả và tìm ra các điểm sau — đã sửa và có test (`tests/integration/test_p5_and_hardening.py`, `test_privacy_hardening.py`):

| Phát hiện | Sửa |
|---|---|
| ACL cho Users đọc cả `%ProgramData%\OGK` → trẻ đọc được `token.bin` (DPAPI phạm vi máy giải mã được bởi mọi người dùng cục bộ) và bản băm gỡ cài đặt | Users không có quyền trên `OGK`; chỉ thư mục con `OGK\ipc` (chứa duy nhất `tray_token`) cho Users đọc |
| Chính sách cache bị sửa khi khởi động → agent rơi về chính sách "không giới hạn" (fail-open ngầm) | `fallback_paired_policy()`: hạn mức mặc định, chặn mạng xã hội/không phù hợp, dùng bảng phân loại đóng gói kèm agent; tải lại chính sách thật khi có mạng |
| Refresh token 90 ngày nhưng không kiểm hạn | Cột `devices.refresh_expires_at` (migration 0002) |
| P5: agent không báo hết hạn; fail-open chỉ bỏ khóa thời gian | Sự cố `policy_expired` + thông báo cho trẻ; fail-open tắt cả lọc web và chặn ứng dụng, chữ hiển thị đúng |
| WebSocket không kiểm loại thông điệp đầu; thiết bị bị gỡ vẫn giữ kết nối | Bắt buộc `type=auth`; kiểm lại token mỗi 30 giây không có tin, đóng 4401 |
| Xóa dữ liệu trẻ xóa luôn nhật ký kiểm toán (mâu thuẫn F4.4) | Giữ nhật ký (hành động của phụ huynh, tự hết hạn 90 ngày); dòng `data.wipe` gắn với trẻ để trẻ thấy |
| Xóa dữ liệu trên agent bỏ sót lý do trẻ viết chưa gửi | Xóa thêm `pending_requests` |
| Cột `sessions.reauth_at` không dùng (F3.5) | Bỏ cột (migration 0003) |
| `devices.fingerprint` không có công dụng | Ghép lại cùng máy → thu hồi bản ghi cũ (`device.replaced`) |
| Vai trò `admin` không có chức năng | `GET /admin/overview` (chỉ số đếm, không dữ liệu cá nhân) |
| Không xóa được hồ sơ trẻ | `POST /children/{id}/delete` (mật khẩu + gõ tên) — xóa hẳn kèm bản ghi đồng ý, chính sách |
| `agent.log` lớn dần | Xoay vòng 1 MB × 3 tệp |
| Lệnh khẩn chờ nhịp 1 giây kế tiếp mới có hiệu lực (~1 s) | Lệnh đánh thức nhịp chính ngay → p50 ≈ 30 ms (`tests/results/m4/policy_latency_summary.md`) |

**Còn lại, chấp nhận và ghi vào hạn chế:** bản băm gỡ cài đặt ngoại tuyến không cập nhật khi phụ huynh đổi mật khẩu; mọi tiến trình chạy dưới quyền trẻ đọc được `tray_token` và có thể giả nhịp tim của Tray (làm yếu F5.9 nếu kẻ lạm dụng cố ý viết công cụ giả); bộ đếm rate limit nằm trong bộ nhớ một tiến trình; giới hạn kích thước chỉ dựa trên `Content-Length`; `/auth/register` trả 409 làm lộ email đã đăng ký; mã TOTP dùng lại được trong cửa sổ hiệu lực; khóa ký chính sách lưu PEM không mã hóa, chưa có xoay vòng khóa; chưa xóa được tài khoản phụ huynh từ giao diện; chưa có bước ghi nhận ý kiến của trẻ từ 7 tuổi *(đã chốt giữ phạm vi đồ án, ghi là hướng phát triển)*.

## QĐ15. Phát hiện khóa phiên ở chế độ dev

Ở chế độ dev, Tray chạy cùng phiên người dùng và báo "phiên có đang khóa không" mỗi 5 giây; agent tin báo cáo của Tray khi Tray còn sống. Ở chế độ service, agent kết hợp báo cáo của Tray, thông báo `SERVICE_CONTROL_SESSIONCHANGE` và truy vấn `WTSQuerySessionInformation`. Ghi chú kiểm chứng (đã đính chính): lần chạy `tools/e2e_demo_check.py` đầu tiên (01:58) không đếm giờ nên quota 3 phút không hết sau 5,5 phút (`tests/results/e2e_demo_lan1_phien_khoa.txt`). Khi đó đã kết luận do phiên Windows đang khóa; ngày 20/11 phát hiện `query_session_locked` **luôn** báo "đã khóa" do đọc sai bố cục `WTSINFOEXW` (QĐ19), nên kết quả lần đầu **không** chứng minh được F1.3 — nhiều khả năng do chính lỗi này. Lần e2e ĐẠT dùng nhịp tim Tray giả lập nên cũng chưa thử đường phát hiện thật; phần "đang dùng thì có đếm" đã kiểm chứng thật ở chế độ dev ngày 20/11, phần Win+L → không đếm còn ở CHUA_KIEM_CHUNG 5.5.

## QĐ17. Màn hình khóa ở chế độ dev là cửa sổ "giả lập máy của trẻ"

Phát hiện khi người dùng chạy thử `run_demo.bat`: ở chế độ dev, phụ huynh và "máy của trẻ" là **cùng một máy**, nên bấm "Khóa ngay" làm lớp phủ toàn màn hình che luôn dashboard — người demo không mở khóa được (phải dừng tiến trình). Quyết định: chế độ dev hiện màn hình khóa thành cửa sổ lớn có nhãn "giả lập máy của trẻ", di chuyển/thu nhỏ/đóng được (đóng thì không bật lại cho tới khi trạng thái khóa thay đổi). Chế độ service (máy thật của trẻ) giữ lớp phủ toàn màn hình, luôn trên cùng, tự mở lại và dự phòng `WTSDisconnectSession`. Biến môi trường `OGK_TRAY_FULLSCREEN=1` buộc toàn màn hình ở chế độ dev để quay video. Mã: `tray/windows/lock.py::LockOverlay(demo=…)`, `tray/tray_app.py::_apply_status`.

Cùng lúc sửa: chỉ cho một Tray chạy mỗi phiên (mutex `Local\OGK_Tray`), `stop_demo.bat` dọn mọi tiến trình OGK còn sót của thư mục, thêm `trust_lab_ca.bat` để bỏ cảnh báo chứng chỉ.

## QĐ18. Thiết bị bị bố mẹ gỡ → agent quay về "chưa ghép đôi"

Phát hiện khi người dùng chạy thử: gỡ "Máy tính của con" trên dashboard trong lúc agent đang chạy thì server thu hồi đúng, nhưng agent cứ thử refresh/heartbeat/WebSocket mãi (401 lặp lại) và không hiện lại cửa sổ ghép đôi. Quyết định: refresh token bị 401 (server đã kiểm pin khẳng định thiết bị bị gỡ, thu hồi hoặc quá 90 ngày) → `DeviceRevoked`; `runtime.on_revoked` xóa token, khóa công khai chính sách, chính sách cache, trạng thái khóa và hàng đợi sự kiện chưa gửi (không còn nơi nhận — tối thiểu hóa dữ liệu), về chính sách "chưa ghép đôi", báo cho trẻ, Tray tự hiện cửa sổ nhập mã. Bộ đếm giờ cũng xóa về 0, giờ dùng máy chỉ tính từ lúc ghép đôi (sửa ngày 25/12/2026: bản trước giữ bộ đếm, nên hồ sơ mới ghép đã bị tính 12 phút của hồ sơ cũ; trẻ không lợi dụng được vì chỉ bố mẹ gỡ máy và tạo mã được). Không thể bị máy chủ giả gây ra vì chỉ tin phản hồi qua kết nối đã ghim chứng chỉ. Rủi ro còn lại *(đã chốt chấp nhận)*: nếu phản hồi refresh (token mới đã xoay vòng) bị mất giữa đường, lần refresh sau dùng token cũ sẽ bị 401 và máy về "chưa ghép đôi" — bố mẹ thấy thiết bị mất kết nối trên dashboard và ghép lại. Test: I:`test_removed_device_returns_to_unpaired_and_can_repair`.

Cùng lúc: server ẩn traceback `ConnectionResetError [WinError 10054]` của vòng lặp Proactor trên Windows (máy khách đóng TLS đột ngột — không phải lỗi server) để cửa sổ demo không trông như hỏng (`main.py::_ProactorResetFilter`).

## QĐ19. "Màn hình của em", logic nút của trẻ và sửa phát hiện khóa phiên

Phát hiện khi người dùng chạy thử để demo (cần thấy cả "màn hình của trẻ" lẫn dashboard của bố mẹ):

1. **Màn hình của em** (`tray/windows/home.py`): trang chính của trẻ — thời gian còn lại + thanh tiến độ, trạng thái và lý do (đang dùng / sắp hết giờ / tạm nghỉ / bố mẹ tạm tắt / chưa ghép đôi), ai đặt luật, có kết nối với bố mẹ không, yêu cầu đã gửi và câu trả lời. Chế độ dev tự mở ở mép phải màn hình với nhãn "giả lập máy của trẻ" để đặt cạnh dashboard; máy thật mở bằng nhấp biểu tượng khay hoặc mục "Mở màn hình của em". Chỉ hiển thị dữ liệu agent vốn có (C1).
2. **Logic nút:** mỗi loại cửa sổ chỉ mở một bản; gửi yêu cầu ở luồng nền (`common.run_async`), nút khóa lại "Đang gửi…" (không gửi trùng); gửi được → màn hình "Đã gửi cho bố mẹ!" và **tự đóng sau 2,5 giây**; bị từ chối → báo lỗi, giữ cửa sổ; agent không chạy → báo thật (trước đây giả "đã xếp hàng"). Ẩn mục chưa dùng được: chưa ghép đôi → chỉ còn "Nhập mã ghép đôi"; bố mẹ tạm tắt → ẩn "Xin thêm giờ"; đang có yêu cầu thêm giờ chờ → nút đổi thành "Đã xin thêm N phút — chờ bố mẹ trả lời" và cửa sổ xin giờ chỉ báo đang chờ (tránh xin dồn dập). Chọn 15/30 phút bằng nút lớn thay nút tròn; ô viết thêm chỉ hiện khi chọn "Lý do khác". Agent: yêu cầu bị server từ chối nội dung (4xx) báo lại cho trẻ, không xếp hàng gửi lại mãi.
3. **Lỗi phát hiện khóa phiên** (`platform/base.py::query_session_locked`): bản cũ đọc bộ đệm `WTSINFOEXW` như mảng int, bỏ qua 4 byte đệm (phần `Data` căn lề 8 byte) nên đọc nhầm `SessionState` (0 = đang hoạt động) thành `SessionFlags` (0 = đã khóa) → luôn báo "đã khóa", **OGK không đếm giờ khi trẻ đang dùng máy** (Tray thật báo cờ này mỗi 5 giây; chế độ service cũng dùng hàm này). Sửa bằng `ctypes.Structure` đúng bố cục (232 byte, khớp Windows 11), chỉ đọc `SessionFlags`. Test: U:`test_session_lock.py` (4 test). Đã kiểm chứng thật ngày 20/11 ở chế độ dev: đang dùng máy → `used_sec` tăng đúng 12 giây mỗi 12 giây. Đính chính QĐ15 về lần e2e đầu.

## QĐ20. Rà UI/UX trước demo (vòng ảnh 6)

Lần đầu chụp được và xem bằng mắt toàn bộ cửa sổ của trẻ trong Tray (`tools/screenshot_tray.py`: mở các cửa sổ mẫu của `--demo-windows`, chụp đúng vùng cửa sổ bằng Pillow — Playwright không chụp được customtkinter). Sửa các lỗi người xem nhận ra ngay khi demo:

1. **Tổng quan tự mâu thuẫn:** thẻ trẻ lấy trạng thái lần cuối máy báo nên vừa ghi "Đang dùng được" vừa ghi "Ngoại tuyến 3 giờ trước". Nay chỉ khẳng định trạng thái khi có máy trực tuyến; ngược lại ghi "Máy đang tắt hoặc mất mạng" + "Lần cuối (3 giờ trước): đang dùng được". Thẻ dùng hết bề rộng (lưới `auto-fill`), nút nhanh không ngắt chữ giữa nhãn.
2. **Trang của trẻ thiếu điều trẻ cần nhất:** thêm "Hôm nay em còn …" ở đầu trang. API `/child/me` trả thêm `time` = hạn mức hôm nay + thời gian còn lại; ưu tiên số máy của trẻ vừa báo trong 15 phút (đã gồm giờ bố mẹ cho thêm — cùng con số trên "Màn hình của em"), không có thì ước lượng hạn mức − số phút đã ghi nhận. Ứng dụng hiện tên dễ đọc (`chrome.exe` → Google Chrome; tên gốc khi rê chuột) — chỉ đổi cách hiển thị, không thu thêm dữ liệu. Hàng tab thẳng cột với nội dung. Test: I:`test_child_view_reads_only_own_data`.
3. **Cửa sổ Tray:** chiều cao cố định để thừa khoảng trống ở đáy → `common.fit_height` co theo nội dung (chia hệ số DPI của customtkinter). Lời nhắn của bố mẹ bị cắt hai đầu vì `wraplength` (420) lớn hơn bề rộng hộp (384) → nhãn nhận `wrap` theo khung chứa. Chấm "Đã kết nối" có màu (xanh / san hô). Cửa sổ 5 phút bỏ câu lặp; ô ghép đôi bỏ chữ mờ "ABCD2345" (trông như mã đã điền), thay bằng dòng "Ví dụ" bên dưới.
4. **Màn hình khóa nói giờ mở lại:** agent tính `unlock_text` từ lịch 7×48 (`Policy.next_schedule_open`): ngoài giờ cho phép → "Máy mở lại lúc 15:00 / 6:00 ngày mai / 8:00 thứ Bảy"; hết hạn mức mà lịch ngày mai mở muộn → "Máy mở lại lúc 6:00 ngày mai"; bố mẹ khóa → "khi bố mẹ mở khóa". Chữ căn giữa, bỏ câu lặp "Em dùng lại được vào ngày mai". Test: U:`test_next_schedule_open_for_lock_screen`.
5. `--demo-windows` bật chế độ sáng như Tray thật (trước đó ô nhập hiện màu tối nếu Windows để giao diện tối — chỉ ảnh hưởng công cụ kiểm tra).

## QĐ21. Đổi bảng màu sang tông xanh dương, làm lại hệ thống nút (vòng ảnh 7)

Theo góp ý của nhóm trước demo: bảng màu nền kem + xanh mòng két (mục 8.1 của đặc tả) trông chưa ổn, nhóm muốn tông quen mắt kiểu mạng xã hội phổ biến (nền xám nhạt, thẻ trắng, xanh dương). Mockup tương tác được duyệt trước khi sửa mã. **Lệch so với đặc tả mục 8.1 (bảng màu) — chủ ý, theo yêu cầu của nhóm**; các yêu cầu khác của 8.1 (token, tương phản AA, chế độ tối, chạm ≥ 44 px) giữ nguyên.

1. **Token** (`dashboard/src/styles/tokens.css`): sáng — nền `#F0F2F5`, thẻ `#FFFFFF`, chủ đạo `#0866FF`; tối — nền `#18191A`, thẻ `#242526`, chủ đạo `#1A6FE0`. Thêm `--color-primary-ink` cho CHỮ màu xanh (xanh nút `#0866FF` trên nền nhạt chỉ đạt ~4,3 : 1) và `--color-neutral-btn` cho nút phụ. Bo góc nhỏ lại (6/8/12 px). Tương phản đo lại ở `docs/screenshots/DANH_GIA.md`.
2. **Nút** (`app.css`, `components/ui.tsx`): bốn loại rõ vai trò — *chính* (xanh đặc, mỗi vùng một nút: Lưu, +15 phút), *phụ* (xám trung tính thay cho viền xanh), *nhẹ* (`light`: xanh nhạt — Ghép đôi máy tính, Tạo mã ghép đôi, Bật 2FA), *nguy hiểm* (đỏ nhạt, chữ đỏ — Khóa ngay, Xóa). Thanh trên cùng nền trắng có bóng nhẹ.
3. **Cửa sổ Tray** (`tray/theme.py`, `windows/*`): cùng bảng màu (chỉ giao diện sáng); đổi tên hằng `TEAL/CREAM` → `PRIMARY/BG`, bỏ mã màu cứng còn sót.
4. **Sửa lỗi thấy khi rà demo:** thanh “Top 10 ứng dụng” lấy SỐ LƯỢT làm độ dài khi số phút bằng 0 → `bash.exe` 0 phút có thanh dài gần bằng ứng dụng dùng 7 phút. Nay độ dài theo đúng đơn vị hiển thị và ẩn mục dưới 1 phút (`components/Charts.tsx::TopList`).

## QĐ22. Luật tường lửa không chặn DNS thượng nguồn của chính OGK

Phát hiện khi rà lại F2.7 (chưa chạy thật, suy ra từ mã): `tools/dns_config.ps1 -Set` chặn cổng 53 tới 14 DNS công cộng cho **mọi chương trình**. Luật chặn của tường lửa Windows luôn thắng luật cho phép nên không thể “cho phép riêng dịch vụ OGK”. Nếu DNS gốc của máy trẻ là 8.8.8.8/1.1.1.1 — hoặc không lưu được DNS gốc, khi đó agent mặc định dùng 1.1.1.1 — thì thượng nguồn của DNS proxy nằm đúng trong danh sách bị chặn: mọi tên miền được phép cũng không phân giải được, máy mất mạng sau khi cài.

Sửa: script dùng chung một hàm `Get-UpstreamServers` cho cả việc chọn thượng nguồn (`-Upstream`, truyền cho agent qua `--upstream`) và việc dựng luật chặn; địa chỉ thượng nguồn được **loại khỏi** danh sách chặn và in ra lúc cài (“Khong chan … vi day la DNS thuong nguon cua OGK”). Thêm chế độ chỉ in `-ShowBlockList` / `-BackupFile` (không cần Admin) để kiểm thử: `tests/unit/test_dns_config_script.py` (router → chặn đủ 14; thượng nguồn 8.8.8.8 → không chặn 8.8.8.8 nhưng vẫn chặn phần còn lại; không có bản lưu → thượng nguồn 1.1.1.1 được miễn).

Đánh đổi: nếu thượng nguồn là một DNS công cộng, trẻ có thể dùng chính DNS đó khi đổi được DNS card mạng — việc này cần quyền Admin (CHUA_KIEM_CHUNG 3.1). Hạn chế còn lại (chưa xử lý): thượng nguồn cố định lúc cài; mang laptop sang mạng khác mà DNS router cũ không truy cập được thì cần cài lại hoặc dùng DNS công cộng.

## QĐ23. Ngắt trang đang mở khi trang đó vừa bị chặn

Phát hiện khi tập demo trong máy ảo ngày 23/12/2026: con đang xem YouTube, bố mẹ bấm chặn, OGK hiện thông báo nhưng video vẫn chạy. Lọc DNS chỉ chặn được lần hỏi địa chỉ, còn kết nối đã mở thì vẫn dùng tiếp.

- Agent nhớ trong RAM các địa chỉ vừa trả lời cho từng tên miền. Tên miền chuyển sang bị chặn thì đóng kết nối TCP tới các địa chỉ đó (`SetTcpEntry`, cần quyền SYSTEM). Địa chỉ dùng chung với trang được phép thì đóng mỗi giây một lần trong 63 giây đầu, tới khi trình duyệt đã quên địa chỉ, rồi thôi. Bản đầu chỉ đóng hai lần (lúc vừa chặn và sau 63 giây); ngày 24/12/2026 thử thật thì trang YouTube mở sẵn vẫn bấm được trong khoảng giữa, vì YouTube và Google Tìm kiếm ở chế độ an toàn cùng dùng địa chỉ `216.239.38.120`. Đánh đổi: trong khoảng một phút sau khi chặn YouTube, Google Tìm kiếm có thể phải tải lại. Địa chỉ của trang trong danh sách miễn chặn (NT6) không bao giờ bị đóng.
- Cửa sổ thông báo và báo cáo chỉ ghi tên trang chính (`youtube.com`), không ghi riêng máy chủ hình, video của nó (`ytimg.com`, `googlevideo.com`).
- Trang được phép có thể gắn kèm nhiều trang bị chặn (trang đặt vé gọi Facebook, Reddit, LINE… trong khoảng một giây). DNS không cho biết trang nào do em mở, nên không thể bỏ qua thông báo; các trang bị chặn theo nhóm trong cùng 5 giây được gộp vào một cửa sổ (`tray/windows/block.py`). Trang do chính bố mẹ đặt chặn luôn hiện riêng, vì đó có thể là trang em đang mở.
- Tường lửa chặn UDP 443 vì kết nối QUIC không đóng được bằng cách này; trình duyệt tự quay về TCP.
- Chặn `youtube.com`, `facebook.com`, `instagram.com`, `tiktok.com` thì chặn luôn các máy chủ video, hình ảnh của chính dịch vụ đó (`SAME_SERVICE` trong `dns/matcher.py`).
- Giới hạn: Windows không có hàm tương ứng cho IPv6; nội dung đã tải sẵn vẫn còn trên trang; chế độ dev không có quyền nên không ngắt.

Không chọn đóng trình duyệt hay cài tiện ích vào trình duyệt: cách đầu làm mất bài con đang làm, cách sau đọc được nội dung trang (trái NT2).

## QĐ24. Thời lượng ứng dụng tính theo lúc trẻ thật sự dùng máy

Bản cũ lấy giờ tắt trừ giờ mở, nên Edge mở qua đêm thành hơn 10 tiếng, và ứng dụng mở quá 24 giờ sinh sự kiện bị máy chủ từ chối làm kẹt cả hàng đợi. Nay chỉ cộng khi bộ đếm giờ (F1.3) cũng đang đếm. Ứng dụng đang mở được chốt một sự kiện `app_stop` sau mỗi 10 phút dùng, để báo cáo có số liệu mà không phải đợi tắt; "số lần" đếm theo `app_start`.

## QĐ25. Biểu tượng OGK theo đúng người đang ngồi trước máy

Phát hiện khi chuẩn bị quay demo trên máy ảo ngày 24/12/2026: chuyển từ tài khoản bố mẹ sang tài khoản con thì khay của con không có OGK. Rà mã thấy hai chỗ sai:

- Agent chưa ghép đôi không canh biểu tượng, nên Tray mất là không mở lại.
- Windows cho nhiều tài khoản đăng nhập cùng lúc. Tray ở tài khoản nền vẫn gửi nhịp tim, agent tưởng người đang ngồi trước máy cũng thấy biểu tượng và vẫn thu thập (trái F5.9).

Sửa: nhịp tim kèm mã phiên Windows (`session_id`), agent chỉ tính nhịp của phiên đang ở trước màn hình. Đăng nhập hoặc chuyển người dùng thì mở Tray ngay cho phiên đó. Chưa ghép đôi vẫn mở lại Tray sau 15 giây nhưng không tự dừng, vì lúc đó chưa thu gì. Ở màn hình đăng nhập, agent không tự dừng, không thu và không tính giờ (F1.3), vì chưa có ai dùng máy.

Cùng ngày phát hiện lỗi thứ ba: bố mẹ bấm Khóa ngay thì dịch vụ ngắt phiên Windows liền, con bị đẩy ra màn hình đăng nhập và lớp phủ bị vẽ dở. Lý do là Tray báo "lớp phủ đã hiện" theo nhịp 5 giây, còn dịch vụ kiểm ngay giây đầu. Nay Tray báo ngay khi mở lớp phủ, dịch vụ chờ 12 giây kể từ lúc khóa rồi mới dùng tới cách ngắt phiên.

Đánh đổi: khi máy đang khóa, người vừa đăng nhập có tối đa 15 giây trước khi dịch vụ ngắt phiên, để Tray kịp mở lớp phủ khóa.

## QĐ26. DNS thượng nguồn chập chờn

Phát hiện khi diễn thử kịch bản demo ngày 25/12/2026: `example.com` chưa bị chặn mà vẫn không mở được. Đo trực tiếp trên mạng nhà: mọi câu hỏi UDP về `example.com` tới 1.1.1.1, 8.8.8.8, 9.9.9.9 và DNS của nhà mạng đều mất, còn hỏi bằng TCP thì có trả lời; cùng lúc 1.1.1.1 có lúc im lặng với mọi tên miền. Bản cũ hỏi UDP lần lượt, mỗi máy chờ 2 giây, nên trang được phép bị chậm hoặc báo lỗi và con dễ tưởng là bị chặn.

Sửa trong `dns/proxy.py`:

- Máy đầu im lặng 0,4 giây thì hỏi thêm máy kế tiếp, ai trả lời trước thì dùng.
- Sau 1,2 giây không có câu trả lời UDP nào thì hỏi lại bằng TCP (RFC 7766), để kịp trước mốc 2 giây của `nslookup`.
- Máy vừa trả lời được hỏi đầu tiên ở lần sau.

Đánh đổi: khi máy đầu chậm, một tên miền có thể được gửi tới cả hai DNS thượng nguồn. Cả hai đều nằm trong cấu hình và đã nêu trong `PRIVACY.md`.
