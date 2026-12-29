<<<<<<< Updated upstream
# Mô hình mối đe dọa của OGK
=======
# Mô hình mối đe dọa OGK và bảng kiểm OWASP ASVS (F5.8)
>>>>>>> Stashed changes

Tài liệu phân tích các mối đe dọa đối với OGK theo mô hình STRIDE và đánh giá mức độ đáp ứng OWASP ASVS 4.0, theo yêu cầu F5. Phạm vi gồm máy chủ, agent trên máy của trẻ, dashboard và kênh truyền giữa các thành phần.

<<<<<<< Updated upstream
Hai kịch bản bắt buộc của đề được trình bày riêng: "chính trẻ là người tấn công" tại mục 3 và "sản phẩm bị lạm dụng để theo dõi người lớn" tại mục 4.

## 1. Bối cảnh

### 1.1. Luồng dữ liệu và ranh giới tin cậy

| Luồng | Kênh truyền | Xác thực |
=======
<<<<<<< Updated upstream
Đề yêu cầu hai kịch bản bắt buộc. "Chính trẻ là người tấn công" nằm ở mục 2.1, "sản phẩm bị lạm dụng để theo dõi người lớn" nằm ở mục 2.2.

Để phần chính dễ đọc, tên file code và tên test được gom vào bảng tra cứu ở mục 5.

## 1. Bối cảnh

### 1.1. Các phần của hệ thống nói chuyện với nhau thế nào
=======
### 1.1. Mục đích

Tài liệu này phân tích các mối đe dọa bảo mật của hệ thống OGK theo mô hình STRIDE (21 mối đe dọa, bao gồm hai kịch bản bắt buộc là "chính trẻ là người tấn công" và "sản phẩm bị lạm dụng làm stalkerware theo dõi người lớn"), đồng thời đối chiếu mã nguồn và kiểm thử với bảng kiểm OWASP ASVS 4.0 rút gọn (F5.8).

Mọi tên bài kiểm thử được dẫn chiếu đều tồn tại trong thư mục `tests/`. Các phần rủi ro còn lại ghi nhận những giới hạn thực tế mà cơ chế hiện tại chưa chặn được.
>>>>>>> Stashed changes

Bố mẹ mở dashboard bằng trình duyệt, kết nối HTTPS tới máy chủ ở cổng 8443, đăng nhập bằng cookie phiên và có token CSRF. Trang của trẻ cũng đi qua HTTPS nhưng dùng một phiên riêng tên `child-view`, hết hạn sau 2 giờ.

<<<<<<< Updated upstream
Trên máy của trẻ, agent chạy dưới tài khoản LocalSystem. Nó nối về máy chủ qua HTTPS và WSS, kiểm tra khóa công khai của máy chủ (ghim SPKI) rồi mới gửi Bearer token. Biểu tượng OGK dưới khay (gọi tắt là Tray) là một tiến trình khác, chạy bằng quyền của trẻ. Tray hỏi agent qua `127.0.0.1:47913` với một token được sinh lại mỗi lần agent khởi động.

Máy chủ lưu `ogk.db`, file `.env` chứa `OGK_DATA_KEY` và khóa ký `policy_signing_key.pem`. Máy của trẻ lưu `agent.db` và `token.bin`, trong đó `token.bin` được mã hóa bằng DPAPI.

### 1.2. Những thứ cần bảo vệ

| Mã | Tài sản | Nếu mất thì sao |
>>>>>>> Stashed changes
| --- | --- | --- |
| Dashboard của phụ huynh đến máy chủ | HTTPS, cổng 8443 | Cookie phiên 12 giờ và token CSRF |
| Trang của trẻ đến máy chủ | HTTPS, cổng 8443 | Phiên `child-view` riêng, 2 giờ, chỉ đọc |
| Agent đến máy chủ | HTTPS và WebSocket (WSS) | Ghim khóa công khai của máy chủ (SPKI), sau đó gửi Bearer token |
| Giao diện khay (Tray) đến agent | HTTP tại `127.0.0.1:47913` | Token cục bộ, sinh lại mỗi lần agent khởi động |

<<<<<<< Updated upstream
Ranh giới quan trọng nhất nằm trên máy của trẻ: agent chạy bằng tài khoản LocalSystem, còn Tray chạy bằng quyền của trẻ. Vì vậy agent không tin dữ liệu do Tray gửi lên ngoài các quyền mà trẻ được phép có.
=======
### 1.3. Ai có thể tấn công
=======
- Trình duyệt của phụ huynh kết nối tới OGK-Server (cổng 8443) qua HTTPS, xác thực bằng cookie phiên và mã CSRF.
- Trình duyệt của trẻ kết nối tới OGK-Server qua HTTPS với phiên `child-view` có thời hạn 2 giờ.
- OGK-Agent (chạy dưới tài khoản LocalSystem) kết nối tới OGK-Server qua HTTPS và WSS, ghim SPKI của chứng chỉ máy chủ và xác thực bằng Bearer token.
- Phía máy chủ lưu cơ sở dữ liệu SQLite `ogk.db`, tệp `.env` (chứa `OGK_DATA_KEY`) và khóa ký `policy_signing_key.pem`.
- Phía máy của trẻ lưu `agent.db` và `token.bin` (mã hóa DPAPI). Agent giao tiếp với Tray UI (chạy dưới tài khoản chuẩn của trẻ) qua API cục bộ `127.0.0.1:47913` bằng token sinh mới mỗi lần khởi động.

### 1.3. Tài sản cần bảo vệ

| Mã | Tài sản | Lý do cần bảo vệ |
| --- | --- | --- |
| A1 | Dữ liệu sử dụng của trẻ (`events`, `daily_usage`, `child_requests`, `tasks`) | Bảo vệ quyền riêng tư của trẻ theo nguyên tắc NT2 |
| A2 | Tài khoản và phiên phụ huynh (`parents`, `sessions`) | Chiếm được sẽ thay đổi luật và xem toàn bộ báo cáo |
| A3 | Tính toàn vẹn chính sách (`policies`, `kv.policy_envelope`) | Sửa được chính sách sẽ vô hiệu hóa việc kiểm soát |
| A4 | Bộ đếm thời gian và trạng thái khóa (`usage`, `kv.enforcer`, `kv.last_trusted_ts`) | Bảo đảm áp dụng đúng hạn mức và lịch sử dụng (F1) |
| A5 | Bí mật thiết bị (access token, refresh token, `token.bin`) | Lộ token cho phép mạo danh thiết bị của trẻ |
| A6 | Khóa mật mã máy chủ (`OGK_DATA_KEY`, `policy_signing_key.pem`, khóa TLS) | Lộ khóa làm mất bảo vệ AES-GCM hoặc cho phép ký luật giả |
| A7 | Tính minh bạch (biểu tượng khay, thông báo, nhật ký kiểm toán) | Ngăn chặn việc lạm dụng làm phần mềm theo dõi kín (F5.9, NT1) |
| A8 | Tính sẵn sàng của máy chủ và kênh lệnh khẩn | Bảo đảm lệnh khẩn tới máy trẻ trong vòng 5 giây (P3) |

### 1.4. Các nhóm tác nhân đe dọa

- Trẻ em sử dụng tài khoản Windows chuẩn, có hiểu biết kỹ thuật khá.
- Người lớn lạm dụng có quyền Administrator trên máy tính của một người lớn khác.
- Kẻ tấn công nằm cùng mạng LAN hoặc Wi-Fi.
- Phụ huynh khác có tài khoản hợp lệ trên cùng máy chủ OGK.
- Kẻ đánh cắp tệp cơ sở dữ liệu hoặc bản sao lưu.
- Tiến trình cục bộ khác chạy trên máy tính của trẻ.
>>>>>>> Stashed changes
>>>>>>> Stashed changes

### 1.2. Tài sản cần bảo vệ

<<<<<<< Updated upstream
| Mã | Tài sản | Hậu quả khi bị xâm phạm |
| --- | --- | --- |
| A1 | Dữ liệu sử dụng của trẻ | Lộ đời sống riêng tư của trẻ |
| A2 | Tài khoản và phiên của phụ huynh | Người khác thay đổi luật hoặc xem báo cáo |
| A3 | Chính sách (luật) | Luật bị sửa, việc kiểm soát mất tác dụng |
| A4 | Bộ đếm thời gian và trạng thái khóa | Hạn mức và lịch không còn chính xác |
| A5 | Token của thiết bị | Kẻ tấn công giả làm máy của trẻ |
| A6 | Khóa mật mã trên máy chủ | Giải mã được dữ liệu, ký được chính sách giả |
| A7 | Tính minh bạch: biểu tượng, thông báo, nhật ký | OGK trở thành phần mềm theo dõi lén |
| A8 | Tính sẵn sàng của máy chủ và kênh lệnh khẩn | Lệnh khóa không đến máy trong 5 giây |
=======
<<<<<<< Updated upstream
## 2. Các mối đe dọa
>>>>>>> Stashed changes

### 1.3. Tác nhân đe dọa

- Trẻ sử dụng tài khoản Windows chuẩn, có hiểu biết khá về máy tính. Đây là đối tượng chính.
- Người lớn có quyền Admin, muốn theo dõi một người lớn khác.
- Người trong cùng mạng LAN hoặc Wi-Fi.
- Phụ huynh khác có tài khoản trên cùng máy chủ.
- Người lấy được tệp cơ sở dữ liệu hoặc bản sao lưu.
- Chương trình khác chạy trên máy của trẻ.

## 2. Bảng STRIDE

Ký hiệu: S (giả mạo), T (sửa đổi), R (chối bỏ), I (lộ thông tin), D (từ chối dịch vụ), E (nâng quyền).

| Mã | STRIDE | Mối đe dọa | Tác nhân | Tài sản | Biện pháp | Rủi ro còn lại |
| --- | --- | --- | --- | --- | --- | --- |
| T01 | T | Chỉnh đồng hồ Windows | Trẻ | A4 | Giờ tin cậy lấy từ máy chủ và đồng hồ đơn điệu | Khi mất mạng, bước nhảy giờ tới vẫn được chấp nhận |
| T02 | S | Đổi tên tệp trò chơi | Trẻ | A3, A4 | Nhận diện bằng mã SHA-256 | Luật chỉ ghi tên vẫn bị vượt |
| T03 | T, E | Vượt bộ lọc web | Trẻ | A3 | Tường lửa, chặn DoH và DoT, SafeSearch | VPN, IP trực tiếp, mạng Wi-Fi khác |
| T04 | D | Tắt agent hoặc Tray | Trẻ | A4, A7 | Dịch vụ LocalSystem, tự khởi động lại | Khoảng trống 1 phút khi agent tự dừng |
| T05 | T | Sửa chính sách lưu trên máy | Trẻ | A3 | ACL và chữ ký Ed25519 | Luật dự phòng khác luật của gia đình |
| T06 | T | Phát lại chính sách cũ | Trẻ | A3 | Từ chối phiên bản cũ hơn | Xóa được `agent.db` thì mất mốc so sánh |
| T07 | S, E | Dò mật khẩu gỡ cài đặt | Trẻ | A2, A7 | Yêu cầu quyền Admin, giới hạn số lần thử | Bộ đếm mất khi máy chủ khởi động lại |
| T08 | I, S | Đọc token của thiết bị | Trẻ | A1, A5 | ACL và DPAPI | Mất tác dụng nếu ACL sai |
| T09 | S, E | Gọi API cục bộ thay Tray | Trẻ, chương trình khác | A4, A7 | Token cục bộ, giới hạn ở quyền của trẻ | Chương trình của trẻ đọc được token |
| T10 | S | Cướp phiên phụ huynh, CSRF | Kẻ tấn công web | A2 | Cookie an toàn, token CSRF, CSP | Chưa có thời hạn khi không hoạt động |
| T11 | S, D | Dò mật khẩu đăng nhập | Người trong mạng | A2, A8 | Argon2id, khóa tạm, TOTP | Có thể cố ý làm tài khoản bị khóa tạm |
| T12 | I, E | Xem dữ liệu của gia đình khác (IDOR) | Phụ huynh khác, trẻ | A1, A3 | Lọc chủ sở hữu trong truy vấn | API mới phải tuân theo cùng quy tắc |
| T13 | I, E | Cài OGK để theo dõi người lớn | Người lớn | A1, A7 | Không có chế độ ẩn, tối thiểu dữ liệu | Người có quyền Admin sửa được mã nguồn |
| T14 | T, I | Chen giữa agent và máy chủ | Người trong mạng, trẻ | A3, A5 | TLS 1.2 trở lên, ghim khóa công khai | Đổi chứng chỉ phải cấu hình lại agent |
| T15 | I | Lộ cơ sở dữ liệu | Người lấy được tệp | A1, A2, A5 | AES-256-GCM, khóa đặt ngoài mã nguồn | Tên ứng dụng, tên miền, nhật ký không mã hóa |
| T16 | T, S | Làm giả chính sách | Trẻ, người trong mạng | A3 | Chữ ký Ed25519 | Chiếm được máy chủ thì ký được |
| T17 | D | Làm quá tải API | Người trong mạng | A8 | Giới hạn tần suất và kích thước | Bộ đếm chỉ nằm trong RAM |
| T18 | R | Chối bỏ hành động đã thực hiện | Phụ huynh, trẻ | A7 | Nhật ký chỉ ghi thêm | Người vận hành máy chủ sửa được tệp |
| T19 | I | Lộ trang của trẻ | Người dùng chung máy | A1 | Mã 2 phút, dùng một lần | Phiên còn trong trình duyệt dùng chung |
| T20 | T, D | Ngắt mạng dài ngày | Trẻ | A3, A4 | Tiếp tục áp dụng luật đã lưu | Chế độ `fail_open` làm mất kiểm soát |
| T21 | I, E | Lợi dụng proxy HTTP để đọc nội dung | Phụ huynh, chương trình khác | A1 | Tắt mặc định, không giải mã TLS | Proxy thấy đường dẫn của trang HTTP |

<<<<<<< Updated upstream
## 3. Kịch bản 1: chính trẻ là người tấn công
=======
### 2.1. Khi chính trẻ là người tấn công
=======
Ký hiệu STRIDE gồm: S (Spoofing, giả mạo), T (Tampering, sửa đổi), R (Repudiation, chối bỏ), I (Information disclosure, lộ thông tin), D (Denial of service, từ chối dịch vụ) và E (Elevation of privilege, nâng quyền).

Bảng tổng hợp 21 mối đe dọa bên dưới được phân tích chi tiết ở các mục 2.1 đến 2.3. Hai kịch bản trọng tâm gồm "chính trẻ là người tấn công" (T01–T09, T20) và "sản phẩm bị lạm dụng để theo dõi người lớn" (T13).

| Mã | STRIDE | Mối đe dọa | Tác nhân | Biện pháp chính | Rủi ro còn lại |
| --- | --- | --- | --- | --- | --- |
| T01 | T | Chỉnh đồng hồ hệ thống | Trẻ | Giờ tin cậy từ máy chủ và đồng hồ đơn điệu; ghi sự cố | Ngoại tuyến thì bước nhảy tới vẫn được chấp nhận |
| T02 | S | Đổi tên tệp trò chơi | Trẻ | Nhận diện bằng SHA-256 nội dung tệp | Luật chỉ ghi tên vẫn bị vượt khi đổi tên |
| T03 | T, E | Vượt bộ lọc web | Trẻ | Tường lửa chặn DNS ngoài, DoT, QUIC; NXDOMAIN cho DoH | VPN, IP trực tiếp, mạng Wi-Fi khác |
| T04 | D | Tắt agent hoặc Tray | Trẻ | Dịch vụ LocalSystem, SCM khởi động lại, mở lại Tray | Khoảng trống khoảng 1 phút khi agent tự dừng |
| T05 | T | Sửa tệp chính sách lưu đệm | Trẻ | ACL thư mục, chữ ký Ed25519, chính sách dự phòng thận trọng | Chính sách dự phòng dùng mức mặc định, không phải luật riêng |
| T06 | T | Phát lại chính sách cũ | Trẻ | Từ chối phiên bản nhỏ hơn phiên bản đang dùng | Nếu xóa được `agent.db` thì phiên bản về 0 |
| T07 | S, E | Dò mật khẩu gỡ cài đặt | Trẻ | Cần quyền Admin; Argon2id; giới hạn 5 lần/5 phút | Bộ đếm giới hạn nằm trong RAM máy chủ |
| T08 | I, S | Trẻ đọc `token.bin` | Trẻ | ACL thư mục, DPAPI, token có thời hạn | Phụ thuộc vào việc áp đúng ACL |
| T09 | S, E | Tiến trình khác lạm dụng API cục bộ | Trẻ, tiến trình cục bộ | Chỉ nghe `127.0.0.1`, token ngẫu nhiên, chỉ có quyền trẻ | Tiến trình của trẻ đọc được `tray_token` |
| T10 | S | Đánh cắp phiên phụ huynh, CSRF | Kẻ tấn công web | Cookie HttpOnly/Secure/SameSite; CSRF; CSP | Chưa có thời hạn nhàn rỗi cho phiên |
| T11 | S, D | Dò mật khẩu, nhồi thông tin đăng nhập | Kẻ tấn công mạng | Argon2id, khóa 15 phút sau 5 lần sai, giới hạn tần suất, TOTP | Có thể cố ý làm khóa tạm tài khoản |
| T12 | I, E | IDOR giữa các phụ huynh | Phụ huynh khác, trẻ | Lọc quyền sở hữu ngay trong truy vấn, trả 404 | Endpoint mới phải tuân thủ thủ công |
| T13 | I, E | Cài OGK lên máy người lớn để theo dõi | Người lớn lạm dụng | Biểu tượng luôn hiện, không chế độ ẩn, tự dừng khi mất biểu tượng, dữ liệu tối thiểu | Người có quyền Admin có thể sửa mã nguồn |
| T14 | T, I | MITM giữa agent và máy chủ | Kẻ tấn công mạng, trẻ | TLS từ 1.2 trở lên, ghim SPKI, chính sách có chữ ký | Đổi chứng chỉ phải cấu hình lại pin |
| T15 | I | Lộ cơ sở dữ liệu | Kẻ đánh cắp CSDL | AES-256-GCM, SHA-256, Argon2id; khóa lưu ngoài CSDL | Tên ứng dụng, tên miền, nhật ký lưu bản rõ |
| T16 | T, S | Giả mạo chính sách | Trẻ, kẻ tấn công mạng | Chữ ký Ed25519, agent chỉ giữ khóa công khai | Chiếm được máy chủ sẽ ký được luật giả |
| T17 | D | Làm ngập API | Kẻ tấn công mạng, máy bị chiếm | Giới hạn tần suất, kích thước thân yêu cầu và cỡ lô | Bộ đếm giới hạn nằm trong RAM từng tiến trình |
| T18 | R | Chối bỏ hành động | Phụ huynh, trẻ | Nhật ký chỉ ghi thêm, lưu IP cùng giá trị cũ và mới | Người vận hành có thể sửa trực tiếp tệp SQLite |
| T19 | I | Lộ trang của trẻ | Người dùng chung máy, tiến trình cục bộ | Mã 2 phút dùng một lần, phiên 2 giờ chỉ đọc | Phiên vẫn tồn tại trên trình duyệt dùng chung |
| T20 | T, D | Ngắt mạng lâu ngày | Trẻ | Tiếp tục áp luật lưu đệm; sau 7 ngày giữ fail-closed có giới hạn | Nếu phụ huynh chọn `fail_open`, rút mạng đủ ngày sẽ vượt được |
| T21 | I, E | Lạm dụng proxy HTTP tùy chọn để chặn bắt | Phụ huynh lạm dụng, tiến trình cục bộ | Mặc định tắt, chỉ nghe `127.0.0.1`, không giải mã TLS, không ghi URL | Với HTTP thường, proxy thấy đường dẫn để so khớp luật |

### 2.1. Chính trẻ là người tấn công (F5.8)
>>>>>>> Stashed changes
>>>>>>> Stashed changes

Giả định trẻ dùng tài khoản Windows chuẩn. Các phép thử dưới đây thực hiện trên máy ảo ngày 23/12/2026, riêng T02 ngày 25/12/2026; không thử nghiệm trên trẻ em. Kết quả gốc nằm trong `tests/results/m3_vuot_rao.md` và `tests/results/m5_m6_may_ao.md`.

<<<<<<< Updated upstream
### T01. Chỉnh đồng hồ
=======
<<<<<<< Updated upstream
Trẻ có thể lùi giờ Windows để được tính lại hạn mức, hoặc chỉnh sang khung giờ được phép chơi.
>>>>>>> Stashed changes

- Biện pháp: agent tính giờ theo mốc của máy chủ cộng với đồng hồ đơn điệu, không dựa vào giờ Windows. Khi giờ Windows lệch quá 120 giây, agent ghi sự cố `clock_tamper`.
- Kết quả thử: tài khoản của trẻ không đổi được giờ. Khi dùng quyền Admin lùi 3 giờ, thời gian còn lại không tăng và nhật ký ghi nhận sự cố.
- Rủi ro còn lại: khi mất mạng, agent chấp nhận giờ nhảy tới vì không phân biệt được với trường hợp máy vừa thức dậy sau chế độ ngủ.

### T02. Đổi tên tệp trò chơi

- Biện pháp: agent nhận diện ứng dụng bằng mã SHA-256 của tệp. Tên tiến trình hệ thống chỉ được bỏ qua khi tệp nằm đúng thư mục của Windows.
- Kết quả thử: Notepad được chép thành `game.exe` vẫn bị chặn theo mã SHA-256.
- Rủi ro còn lại: luật chỉ ghi tên bị vượt khi đổi tên; sửa vài byte trong tệp làm mã băm thay đổi.

### T03. Vượt bộ lọc web

- Biện pháp: tài khoản chuẩn không đổi được DNS. Tường lửa chặn cổng 53 đến các DNS công cộng phổ biến, cổng 853 (DoT) và UDP 443 (QUIC). OGK trả NXDOMAIN cho 16 máy chủ DoH phổ biến và đặt chính sách tắt DoH trong trình duyệt.
- Kết quả thử: trẻ không đổi được DNS; DoH trong Edge và DoT đều bị chặn. Các cách vượt được gồm hỏi trực tiếp một DNS ít gặp, đi qua proxy bên ngoài và ép đúng địa chỉ IP bằng công cụ dòng lệnh. Chưa thử trên Chrome và Firefox.
- Rủi ro còn lại: VPN, máy chủ DoH ít phổ biến và mạng Wi-Fi khác nằm ngoài khả năng của lọc DNS. Mục M3 của báo cáo kỹ thuật mạng phân tích từng kỹ thuật.

### T04. Tắt agent hoặc Tray

- Biện pháp: agent là dịch vụ LocalSystem nên tài khoản chuẩn không dừng được; Windows khởi động lại dịch vụ sau 60 giây nếu dịch vụ dừng. Tray bị tắt sẽ được mở lại. OGK không chặn Task Manager vì đây là hành vi thuộc danh mục cấm.
- Kết quả thử: trẻ không dừng được dịch vụ; Tray mở lại sau 11 đến 14 giây. Khi Tray bị tắt liên tục, agent tự dừng sau 63 giây và hoạt động lại sau 61 giây.
- Rủi ro còn lại: trong khoảng 1 phút agent tự dừng, ứng dụng không bị chặn. Đây là đánh đổi có chủ đích, vì OGK không được phép chạy khi không hiển thị được biểu tượng.

### T05 và T06. Sửa hoặc phát lại chính sách

- Biện pháp: thư mục dữ liệu chỉ cho SYSTEM và Administrators truy cập. Agent kiểm tra chữ ký mỗi lần khởi động, từ chối phiên bản cũ hơn và chính sách của trẻ khác. Khi chữ ký sai, agent dùng luật dự phòng: 90 phút ngày thường, 150 phút cuối tuần, chặn mạng xã hội và nội dung không phù hợp.
- Kết quả thử: trẻ bị từ chối khi mở `agent.db`.
- Rủi ro còn lại: luật dự phòng theo mức chung cho trẻ 6 đến 11 tuổi, có thể khác luật của gia đình cho đến khi có mạng.

### T07. Dò mật khẩu gỡ cài đặt

- Biện pháp: gỡ cài đặt yêu cầu quyền Admin và mật khẩu phụ huynh. Khi có mạng, máy chủ cho thử 5 lần trong 5 phút trên mỗi địa chỉ IP và ghi nhật ký mỗi lần sai. Khi mất mạng, agent đối chiếu với bản băm Argon2id mà trẻ không đọc được.
- Rủi ro còn lại: bộ đếm nằm trong RAM; bản băm trên máy không cập nhật khi phụ huynh đổi mật khẩu.

### T08 và T09. Lấy token và gọi API cục bộ

- Biện pháp: `token.bin` được bảo vệ bằng ACL và DPAPI. Token không cho phép nới luật, vì chính sách phải có chữ ký và việc đếm giờ diễn ra trên máy. API cục bộ chỉ cho xem trạng thái, gửi yêu cầu, báo biểu tượng, mở trang của trẻ và ghép đôi; các thao tác gửi yêu cầu và ghép đôi giới hạn 10 lần trong 60 giây.
- Kết quả thử: trẻ bị từ chối khi đọc `token.bin`.
- Rủi ro còn lại: chương trình chạy bằng quyền của trẻ đọc được token của Tray nên có thể giả tín hiệu biểu tượng. DPAPI dùng phạm vi toàn máy nên lớp bảo vệ chính là ACL.

### T20. Ngắt mạng dài ngày

- Biện pháp: sau 7 ngày mất kết nối, OGK áp dụng chế độ fail-closed có giới hạn: giữ hạn mức, lịch và bộ lọc đã lưu, đồng thời luôn mở nhóm giáo dục và danh sách an toàn NT6. Nếu mở toàn bộ, ngắt mạng sẽ trở thành cách vượt rào; nếu khóa toàn bộ, trẻ không học được khi gia đình mất mạng lâu.
- Rủi ro còn lại: phụ huynh có thể chọn `fail_open`; khi đó mọi kiểm soát dừng lại sau thời hạn.

## 4. Kịch bản 2: sản phẩm bị lạm dụng để theo dõi người lớn (T13)

<<<<<<< Updated upstream
Người có quyền Admin cài OGK lên máy của vợ hoặc chồng, người yêu hay nhân viên mà không có sự đồng ý.
=======
Agent là dịch vụ chạy dưới LocalSystem nên tài khoản chuẩn không tắt được. Nếu nó chết vì lý do khác, Windows chạy lại sau 60 giây. Tray thì chạy bằng quyền của trẻ nên tắt được, nhưng agent sẽ mở lại sau 15 giây; đổi sang tài khoản khác thì Tray mở ngay cho tài khoản đó. Đang khóa máy mà màn khóa không hiện thì agent ngắt phiên Windows, lặp lại mỗi 5 giây, sau khi đã chờ 12 giây đầu cho Tray kịp mở. Bộ đếm giờ được lưu mỗi 10 giây. Mọi lần như vậy đều vào nhật ký của bố mẹ (`tray_missing`, `agent_self_stop`).
=======
Phân loại: STRIDE T | Tác nhân: Trẻ | Tài sản: A4

Trẻ có thể lùi giờ Windows để đặt lại hạn mức ngày hoặc chỉnh sang khung giờ được phép. Agent tính "giờ tin cậy" bằng mốc thời gian cộng `time.monotonic()`, trong đó mốc chỉ cập nhật từ giờ máy chủ qua heartbeat và không bao giờ nhỏ hơn `kv.last_trusted_ts` đã lưu. Khi đồng hồ Windows lệch quá 120 giây, agent ghi sự cố `clock_tamper` lên nhật ký kiểm toán và tiếp tục dùng giờ tin cậy; bước nhảy lùi không bao giờ được chấp nhận. Tài khoản Windows chuẩn mặc định cũng không có quyền đổi giờ hệ thống.

Rủi ro còn lại là khi ngoại tuyến, bước nhảy tới vẫn được chấp nhận để tránh khóa nhầm sau khi máy ngủ qua đêm; nếu trẻ có quyền đổi giờ và rút mạng, trẻ có thể chỉnh sang ngày hôm sau để lấy hạn mức mới (sự cố vẫn được ghi). Thử nghiệm trên máy ảo ngày 23/12/2026 xác nhận tài khoản trẻ bị từ chối khi đổi giờ; khi dùng quyền Admin lùi đồng hồ 3 giờ, thời gian còn lại không tăng và nhật ký ghi nhận `incident.clock_tamper` (`tests/results/m5_m6_may_ao.md`).

Mã và kiểm thử: `agent/ogk_agent/core/clock_guard.py`; `tests/unit/test_time_rules.py::test_clock_rollback_3h_does_not_increase_quota`, `test_clock_rollback_same_day_quota_unchanged`, `test_clock_rollback_across_restart_detected`, `test_server_time_corrects_wall_drift`.

#### T02. Đổi tên tệp trò chơi

Phân loại: STRIDE S | Tác nhân: Trẻ | Tài sản: A3, A4

Trẻ đổi tên tệp thực thi (ví dụ `game.exe` thành `notepad.exe` hoặc tên tiến trình được bảo vệ như `python.exe`) nhằm vượt qua luật chặn hoặc lọt vào danh sách cho phép. OGK tính mã băm SHA-256 nội dung tệp (`apps/hashing.py::HashCache`); luật cho phép có gắn mã băm bắt buộc khớp đúng mã băm. Các tên trong danh sách `PROTECTED` chỉ được bỏ qua khi tệp nằm đúng trong `System32`, `SysWOW64` hoặc `SystemApps`, nếu nằm ngoài vẫn bị chặn khi khớp SHA-256.

Rủi ro còn lại là luật chặn chỉ khai báo tên (không có `sha256`) vẫn bị vượt khi đổi tên, trò chơi mới ngoài danh sách chỉ bị tính vào hạn mức chung và chỉnh sửa vài byte của tệp thực thi sẽ làm thay đổi mã băm. Kiểm thử trên máy ảo ngày 25/12/2026 cho thấy bản sao `notepad.exe` đổi thành `game.exe` bị chặn đúng bằng SHA-256 và cửa sổ giải thích hiện đúng tên `notepad.exe`.

Mã và kiểm thử: `agent/ogk_agent/apps/app_controller.py::AppRules._match`, `AppController.scan_once`; `tests/unit/test_filtering.py::test_renamed_notepad_detected_by_sha256`, `test_allow_rule_requires_hash_and_protected_processes`.

#### T03. Vượt bộ lọc web

Phân loại: STRIDE T, E | Tác nhân: Trẻ | Tài sản: A3

Trẻ cố gắng đổi DNS của card mạng, bật DoH/DoT, cài VPN, dùng proxy web, truy cập trực tiếp bằng địa chỉ IP hoặc kết nối điểm phát Wi-Fi khác. Hệ thống kết hợp nhiều lớp: tài khoản chuẩn không đổi được DNS; tường lửa chặn cổng 53 tới DNS công cộng phổ biến, cổng 853 (DoT) và UDP 443 (QUIC) qua `tools/dns_config.ps1 -Set`; trả NXDOMAIN cho miền canary `use-application-dns.net` cùng 16 điểm cuối DoH; áp chính sách registry tắt DoH cho trình duyệt (`tools/browser_policy.bat`); bắt buộc SafeSearch qua DNS; đồng thời `dns/connection_guard.py` ngắt kết nối TCP đang mở tới trang vừa bị chặn.

Rủi ro còn lại gồm kết nối IPv6 đang mở chưa ngắt được (thiếu API tương ứng trên Windows), VPN, truy cập bằng IP trực tiếp, máy chủ DoH ít phổ biến, DNS của router và mạng Wi-Fi khác (chi tiết ở M3). Kết quả trên máy ảo ngày 23/12/2026 (`tests/results/m3_vuot_rao.md`) xác nhận chặn được đổi DNS, DoH trên Edge và DoT cổng 853, nhưng DNS ít gặp (4.2.2.2), proxy ngoài và `curl --resolve` vẫn vượt qua được; Chrome và Firefox thật chưa được thử trực tiếp.

Mã và kiểm thử: `agent/ogk_agent/dns/doh.py`, `dns/matcher.py::DomainMatcher.decide`; `tests/unit/test_filtering.py::test_doh_canary_and_endpoints_nxdomain`, `test_safesearch_mapping`; `tests/integration/test_08_domains.py::test_tcp_and_safesearch_and_aaaa`.

#### T04. Tắt agent hoặc Tray

Phân loại: STRIDE D | Tác nhân: Trẻ | Tài sản: A4, A7

Trẻ mở Task Manager hoặc dùng `taskkill` để dừng agent hoặc Tray. Dịch vụ OGK chạy dưới quyền LocalSystem nên tài khoản chuẩn không thể kết thúc được; SCM Recovery tự khởi động lại dịch vụ sau 60 giây nếu bị dừng. Khi Tray bị tắt, dịch vụ mở lại sau 15 giây (hoặc mở ngay trong phiên mới nếu chuyển tài khoản). Trong trạng thái khóa, nếu lớp phủ không hiển thị sau 12 giây, dịch vụ ngắt phiên Windows mỗi 5 giây (`_lock_fallback`). Bộ đếm lưu đĩa mỗi 10 giây và mọi sự cố (`tray_missing`, `agent_self_stop`) đều báo về nhật ký kiểm toán. OGK không chặn Task Manager vì thuộc danh mục cấm.

Rủi ro còn lại là nếu trẻ liên tục đóng Tray đủ 60 giây, agent tự dừng theo cơ chế chống chạy ẩn F5.9, tạo khoảng trống khoảng 1 phút cho đến khi SCM chạy lại (trong khoảng đó web không truy cập được do DNS trỏ về `127.0.0.1`, còn ứng dụng không bị chặn). Chế độ dev không có lớp bảo vệ này. Trên máy ảo ngày 23/12/2026 (`tests/results/m5_m6_may_ao.md`), tài khoản trẻ không dừng được dịch vụ; đóng Tray thì mở lại sau 11 đến 14 giây; đóng liên tục khiến agent tự dừng sau 63 giây và chạy lại sau 61 giây.

Mã và kiểm thử: `agent/ogk_agent/runtime.py::_watch_tray`, `_lock_fallback`, `core/timekeeper.py`; `tests/unit/test_agent_policy_tokens.py::test_tray_watchdog_relaunch_then_self_stop`; `tests/unit/test_time_rules.py::test_persist_every_10s_loses_at_most_10s`.
>>>>>>> Stashed changes
>>>>>>> Stashed changes

Biện pháp hạn chế:

<<<<<<< Updated upstream
- Không có chế độ ẩn: biểu tượng luôn hiển thị và có thông báo mỗi lần khởi động. Không hiển thị được biểu tượng thì agent ngừng thu thập và tự dừng sau 60 giây (kết quả thử: 63 giây).
- Công khai: dịch vụ có tên và mô tả rõ ràng, tiến trình không bị giấu, Task Manager không bị chặn.
- Tối thiểu dữ liệu: không thu tin nhắn, URL, tiêu đề cửa sổ, phím gõ và ảnh màn hình.
- Ghi nhận trách nhiệm: người cài phải xác nhận là cha mẹ hoặc người giám hộ; hệ thống lưu người đồng ý, thời điểm, địa chỉ IP và phiên bản văn bản.
- Phạm vi sử dụng hợp pháp được nêu trong văn bản đồng ý và `PRIVACY.md`.

Rủi ro còn lại: người có quyền Admin có thể sửa mã nguồn để bỏ bước kiểm tra biểu tượng, giả tín hiệu biểu tượng hoặc khai sai khi đồng ý, vì OGK không xác minh được quan hệ gia đình. Windows 11 có thể đưa biểu tượng vào phần ẩn của khay. Trong trường hợp xấu nhất, dữ liệu bị lộ gồm tên ứng dụng, tên miền và thời lượng.
=======
<<<<<<< Updated upstream
Trên máy ảo, tài khoản của trẻ không dừng được dịch vụ, còn Tray mở lại sau 11 đến 14 giây. Nếu trẻ cứ tắt Tray liên tục thì agent tự dừng sau 63 giây rồi chạy lại sau 61 giây. Tự dừng là cố ý: không hiện được biểu tượng thì OGK không được phép chạy. Cái giá là khoảng 1 phút trống. Trong lúc đó web không vào được vì DNS vẫn trỏ về `127.0.0.1` mà không có ai trả lời, nhưng ứng dụng thì không bị chặn. Chế độ dev không có lớp bảo vệ này.

#### T05. Sửa chính sách lưu trên máy
=======
Phân loại: STRIDE T | Tác nhân: Trẻ | Tài sản: A3

Trẻ tìm cách chỉnh sửa `kv.policy_envelope` trong `agent.db` để nới lỏng giới hạn. Thư mục `C:\ProgramData\OGK` được thiết lập ACL chỉ cho SYSTEM và Administrators đọc và ghi (`install_agent_service.bat` bước 2). Mỗi khi khởi động, agent kiểm tra lại chữ ký Ed25519; nếu sai chữ ký, agent không chuyển sang không giới hạn mà áp chính sách dự phòng thận trọng `fallback_paired_policy()` (hạn mức 90/150 phút, trò chơi 45 phút, chặn mạng xã hội và nội dung không phù hợp, bật SafeSearch, mở NT6 cùng bảng phân loại đóng gói sẵn `agent/ogk_agent/data/categories.csv`), ghi sự cố `policy_rejected` và tải lại bản chính thức ở lần đồng bộ tiếp theo.

Rủi ro còn lại là trong lúc ngoại tuyến, chính sách dự phòng chỉ phản ánh cấu hình mặc định cho trẻ 6 đến 11 tuổi thay vì luật riêng của phụ huynh; chế độ dev cũng không có ACL. Trên máy ảo (`tests/results/m3_vuot_rao.md`), tài khoản trẻ bị từ chối khi đọc `agent.db` và `token.bin`.

Mã và kiểm thử: `agent/ogk_agent/runtime.py::_load_cached_policy`, `core/policy.py::verify_envelope`, `fallback_paired_policy`; `tests/unit/test_agent_policy_tokens.py::test_agent_rejects_tampered_and_older_policy`; `tests/integration/test_privacy_hardening.py::test_tampered_cache_falls_back_to_conservative_policy`; `tests/unit/test_filtering.py::test_agent_bundled_categories_identical_to_server`.
>>>>>>> Stashed changes
>>>>>>> Stashed changes

## 5. Các mối đe dọa khác

<<<<<<< Updated upstream
- T10. Phiên của phụ huynh: cookie có `HttpOnly`, `Secure`, `SameSite=Lax`; mọi thao tác ghi yêu cầu token CSRF. Đăng xuất hủy phiên trên máy chủ. Thao tác nhạy cảm phải nhập lại mật khẩu.
- T11. Dò mật khẩu: mật khẩu tối thiểu 10 ký tự, khóa 15 phút sau 5 lần sai, 20 yêu cầu mỗi phút trên mỗi địa chỉ IP. Trang đăng ký vẫn cho biết một email đã tồn tại hay chưa.
- T12. IDOR: mọi truy vấn lọc theo chủ sở hữu; mã không thuộc tài khoản trả về 404. Trang của trẻ lấy mã trẻ từ phiên, không lấy từ URL.
- T14. Tấn công xen giữa: agent so khóa công khai của máy chủ với giá trị đã ghim trước khi gửi dữ liệu. Dashboard dùng chứng chỉ tự ký, nên người dùng bỏ qua cảnh báo của trình duyệt có thể gặp rủi ro.
- T15. Lộ cơ sở dữ liệu: tên trẻ, ảnh đại diện, bí mật TOTP và định danh máy được mã hóa AES-256-GCM; token và mã chỉ lưu bản băm. Email, tên ứng dụng, tên miền và nhật ký lưu dạng đọc được.
- T16. Làm giả chính sách: agent chỉ giữ khóa công khai nên không thể ký từ máy của trẻ. Khóa ký trên máy chủ chưa được mã hóa và chưa có cơ chế thay khóa.
- T17. Quá tải API: 600 yêu cầu mỗi phút trên mỗi địa chỉ IP, nội dung tối đa 1 MB, mỗi lô tối đa 500 sự kiện. Kết nối WebSocket phải xác thực trong 10 giây nhưng chưa bị giới hạn tần suất.
- T18. Chối bỏ: nhật ký ghi người thực hiện, thời điểm, địa chỉ IP, giá trị cũ và mới; không có API sửa hoặc xóa. Nhật ký chưa có chuỗi băm để phát hiện việc sửa trực tiếp trong tệp.
- T19. Trang của trẻ: mã mở trang dùng một lần, đặt sau dấu `#` nên không vào nhật ký máy chủ. Phiên 2 giờ còn lại trong trình duyệt nếu nhiều trẻ dùng chung một tài khoản Windows.
- T21. Proxy HTTP: chức năng tắt mặc định, chỉ nghe tại `127.0.0.1`, không giải mã HTTPS và không ghi URL.
=======
<<<<<<< Updated upstream
Thư mục `C:\ProgramData\OGK` chỉ cho SYSTEM và Administrators đọc, ghi. Kể cả khi sửa được, chữ ký Ed25519 sẽ không còn khớp, và agent kiểm lại chữ ký mỗi lần khởi động. Gặp chữ ký sai, agent không thả lỏng mà chuyển sang luật dự phòng: 90 phút ngày thường, 150 phút cuối tuần, trò chơi 45 phút, chặn mạng xã hội và nhóm không phù hợp, bật SafeSearch, danh sách an toàn (NT6) luôn mở. Nó ghi sự cố `policy_rejected` và tải lại luật thật ở lần đồng bộ sau.
>>>>>>> Stashed changes

## 6. Checklist OWASP ASVS 4.0

Nhóm chọn các mục mức 1 và 2 liên quan đến OGK. Kết quả: 20 mục đạt, 11 mục đạt một phần, 1 mục chưa thực hiện.

<<<<<<< Updated upstream
| Mục | Yêu cầu | Hiện trạng | Kết quả |
=======
Không cần làm giả, trẻ chỉ cần giữ một bản chính sách cũ có chữ ký thật nhưng ít luật hơn, rồi chép đè lên.

Agent từ chối bản có số phiên bản nhỏ hơn bản đang dùng (`old_version`), và từ chối luôn chính sách của trẻ khác (`wrong_child`). Heartbeat mỗi 60 giây cũng kéo bản mới nhất về. Chỉ khi xóa được cả `agent.db`, tức là đã có quyền ghi, thì số phiên bản mới về 0 và bản cũ mới được nhận, cho tới khi máy có mạng lại.

#### T07. Dò mật khẩu gỡ cài đặt

Muốn gỡ OGK phải có quyền Admin và mật khẩu của bố mẹ. Khi có mạng, máy chủ kiểm mật khẩu bằng Argon2id, cho thử 5 lần trong 5 phút trên mỗi IP, và mỗi lần sai đều ghi `incident.uninstall_denied`. Khi mất mạng, agent so với bản băm Argon2id (64 MiB, 3 vòng) trong `agent.db`, file mà tài khoản của trẻ không đọc được. Nhóm đã thử quyền đọc này trên máy ảo.

Còn ba điểm chưa ổn. Bộ đếm số lần thử nằm trong RAM nên máy chủ khởi động lại là mất. Bản băm trên máy không đổi theo khi bố mẹ đổi mật khẩu. Và nếu ACL bị chỉnh sai thì trẻ lấy được bản băm về dò từ từ.
=======
Phân loại: STRIDE T | Tác nhân: Trẻ | Tài sản: A3

Trẻ thay thế tệp lưu đệm bằng một phiên bản chính sách cũ hơn nhưng có chữ ký hợp lệ và ít ràng buộc hơn. Hàm `verify_envelope` từ chối mọi gói có `version` nhỏ hơn phiên bản đang áp dụng (`old_version`) hoặc thuộc trẻ khác (`wrong_child`), trong khi heartbeat mỗi 60 giây luôn kéo phiên bản mới nhất từ máy chủ.

Rủi ro còn lại là nếu kẻ tấn công có quyền xóa toàn bộ tệp `agent.db`, bộ đếm phiên bản trở về 0 và một gói cũ hợp lệ có thể tạm thời được chấp nhận cho đến khi có mạng.

Mã và kiểm thử: `agent/ogk_agent/core/policy.py::verify_envelope`, `runtime.py::apply_envelope`; `tests/unit/test_agent_policy_tokens.py::test_agent_rejects_tampered_and_older_policy`; `tests/integration/test_01_03_sync.py::test_policy_with_tampered_signature_rejected`.

#### T07. Dò mật khẩu gỡ cài đặt

Phân loại: STRIDE S, E | Tác nhân: Trẻ | Tài sản: A2, A7

Trẻ thử dò mật khẩu phụ huynh để gỡ agent theo cách trực tuyến qua máy chủ hoặc ngoại tuyến với bản băm cục bộ. Quy trình `uninstall_agent.bat` yêu cầu cả quyền Administrator lẫn mật khẩu phụ huynh. Ở chế độ trực tuyến, máy chủ kiểm tra Argon2id, giới hạn 5 lần thử trong 5 phút mỗi IP và ghi `incident.uninstall_denied` mỗi lần sai. Ở chế độ ngoại tuyến, bản băm Argon2id (64 MiB, 3 vòng) nằm trong `agent.db` vốn bị chặn đọc bởi ACL đối với Users.

Rủi ro còn lại là bộ đếm giới hạn tần suất nằm trong RAM máy chủ (đặt lại khi khởi động lại), bản băm ngoại tuyến không tự cập nhật khi phụ huynh đổi mật khẩu và lớp bảo vệ ngoại tuyến phụ thuộc hoàn toàn vào ACL (đã kiểm tra chặn đọc đúng trên máy ảo).

Mã và kiểm thử: `server/app/routers/device.py::uninstall`, `ctxless_limiter_allow`; `agent/ogk_agent/__main__.py::cmd_uninstall`; `install_agent_service.bat`; `tests/integration/test_uninstall_pause.py::test_uninstall_requires_parent_password_online`, `test_uninstall_offline_uses_local_argon2_verifier`.
>>>>>>> Stashed changes

#### T08. Đọc `token.bin`

<<<<<<< Updated upstream
Có token của thiết bị, trẻ có thể gửi heartbeat và sự kiện giả để dashboard hiện ít giờ hơn, hoặc đổi refresh token làm agent thật mất kết nối.

Tài khoản của trẻ không vào được `C:\ProgramData\OGK`, trừ thư mục con `ipc` chứa `tray_token`. Token được mã hóa DPAPI, refresh token hết hạn sau 90 ngày. Máy chủ lấy `device_id` và `child_id` từ token chứ không nghe agent tự khai, chỉ nhận 9 loại sự kiện và từ chối URL. Quan trọng hơn, có token cũng không nới được luật: chính sách phải có chữ ký, còn khóa máy và đếm giờ chạy ngay trên máy.
=======
Phân loại: STRIDE I, S | Tác nhân: Trẻ | Tài sản: A5, A1

Nếu đọc được `token.bin`, trẻ có thể dùng token thiết bị để gửi heartbeat hoặc sự kiện giả nhằm làm sai lệch báo cáo, hoặc xoay vòng refresh token khiến agent mất đồng bộ. Để ngăn chặn, ACL thư mục `C:\ProgramData\OGK` chặn hoàn toàn tài khoản Users (chỉ mở quyền đọc cho thư mục con `ipc`), token được mã hóa bằng DPAPI và refresh token hết hạn sau 90 ngày (`devices.refresh_expires_at`). Máy chủ suy ra `device_id` và `child_id` từ token, chỉ chấp nhận 9 loại sự kiện không chứa URL và không cho phép API thiết bị nới lỏng chính sách.

Rủi ro còn lại là ở chế độ service, DPAPI dùng phạm vi máy với entropy cố định trong mã nguồn nên ACL là lớp bảo vệ thực chất; nếu trẻ có quyền Admin hoặc ACL sai lệch, rủi ro sẽ quay lại (trên máy ảo tài khoản trẻ bị từ chối đọc `token.bin`).

Mã và kiểm thử: `agent/ogk_agent/storage/secrets.py`, `core/events.py::_to_wire`, `server/app/services/device_service.py::refresh`, `services/event_service.py`; `tests/unit/test_agent_policy_tokens.py::test_device_token_expiry_refresh_and_revocation`; `tests/integration/test_p5_and_hardening.py::test_refresh_token_expires_after_90_days`; `tests/integration/test_privacy_hardening.py::test_tray_token_in_separate_ipc_folder`.
>>>>>>> Stashed changes

Lớp chặn thật sự ở đây là ACL. DPAPI đang dùng phạm vi cả máy với một chuỗi entropy cố định trong code, nên nếu ACL sai hoặc trẻ có quyền Admin thì DPAPI không giúp được gì. Trên máy ảo, trẻ đọc `token.bin` bị từ chối.

<<<<<<< Updated upstream
#### T09. Gọi API cục bộ thay cho Tray

API giữa agent và Tray nghe ở `127.0.0.1:47913`, nên chương trình khác trên máy cũng thử gọi được.

Muốn gọi phải có token. Token sinh lại mỗi lần agent khởi động, đặt trong `ipc/tray_token` và được so sánh theo kiểu thời gian không đổi. Nội dung gửi lên tối đa 16 KiB. API cũng chỉ làm được những gì trẻ được làm: xem trạng thái, xin thêm 15 hoặc 30 phút (bố mẹ vẫn phải duyệt), báo chặn nhầm, báo biểu tượng đang hiện, mở trang của em, và ghép đôi khi máy chưa ghép. Không có lệnh nào để cộng giờ, mở khóa hay tắt lọc. Xin giờ, báo chặn nhầm và ghép đôi bị giới hạn 10 lần trong 60 giây cho mỗi loại, quá thì trả 429. Thiếu hoặc sai token thì trả 401.
=======
Phân loại: STRIDE S, E | Tác nhân: Trẻ hoặc tiến trình cục bộ | Tài sản: A4, A7

Một tiến trình khác chạy trên máy trẻ có thể gọi trực tiếp API cục bộ giữa agent và Tray (`127.0.0.1:47913`). API này chỉ lắng nghe trên `127.0.0.1`, yêu cầu token ngẫu nhiên sinh mới mỗi lần khởi động lưu riêng tại `<data_dir>/ipc/tray_token` (so sánh thời gian hằng), giới hạn kích thước thân yêu cầu 16 KiB và giới hạn tần suất 10 lần trong 60 giây đối với gửi yêu cầu và ghép đôi (vượt mức trả 429). Các endpoint chỉ nằm trong phạm vi quyền của trẻ (xem trạng thái, xin thêm giờ, báo chặn nhầm, báo nhịp biểu tượng, mở trang của em và ghép đôi khi chưa ghép), hoàn toàn không có chức năng mở khóa, cộng giờ hay tắt lọc.

Rủi ro còn lại là do Tray chạy dưới quyền trẻ nên mọi tiến trình cùng tài khoản đều đọc được `tray_token`, cho phép gửi yêu cầu trong hạn mức 10 lần/60 giây hoặc giả nhịp báo biểu tượng đang hiện (xem T13); các đường dẫn đọc trạng thái và báo nhịp cũng chưa giới hạn tần suất.

Mã và kiểm thử: `agent/ogk_agent/ipc/local_api.py::LocalApiServer`; `tests/integration/test_privacy_hardening.py::test_tray_token_in_separate_ipc_folder`; `tests/unit/test_minh_realtime_ipc.py::test_local_api_rejects_bad_token_and_rate_limits_requests`.

### 2.2. Sản phẩm bị lạm dụng làm stalkerware theo dõi người lớn (F5.8, F5.9)
>>>>>>> Stashed changes

Vì Tray chạy bằng quyền của trẻ, mọi chương trình của trẻ đều đọc được token này. Chương trình đó có thể gửi yêu cầu thay trẻ trong giới hạn trên, hoặc giả báo "biểu tượng đang hiện" (liên quan tới T13). Xem trạng thái, báo biểu tượng và mở trang của em thì chưa bị giới hạn tần suất.

<<<<<<< Updated upstream
### 2.2. Khi OGK bị dùng để theo dõi người lớn

#### T13. Cài OGK lên máy của vợ, chồng, người yêu hay nhân viên

Kịch bản này nghiêm trọng về mặt đạo đức, vì người cài có quyền Admin và người bị theo dõi có thể không biết.

OGK cố ý làm cho việc theo dõi lén trở nên khó và không đáng. Biểu tượng luôn hiện, lần nào khởi động cũng có thông báo "OGK đang chạy…". Không hiện được biểu tượng thì agent ngừng ghi dữ liệu và tự dừng sau 60 giây; thử trên máy ảo thì mất 63 giây. Phần mềm không có chế độ ẩn: dịch vụ có tên và mô tả rõ ràng, tiến trình không giấu, Task Manager không bị chặn, và có test tự rà code để không ai lỡ thêm vào.

Dữ liệu thu được cũng rất ít: không tin nhắn, không URL, không tiêu đề cửa sổ, không phím gõ, không ảnh màn hình. Khi ghép đôi, người cài phải xác nhận mình là cha mẹ hoặc người giám hộ, và hệ thống lưu lại ai đồng ý, lúc nào, từ IP nào, theo phiên bản văn bản nào. Phạm vi sử dụng hợp pháp được ghi trong văn bản đồng ý và ở mục 2 của `docs/PRIVACY.md`. Muốn gỡ thì có quy trình gỡ rõ ràng.

Nhóm không chặn được hết. Người có quyền Admin có thể sửa code Python để bỏ phần kiểm tra biểu tượng, viết chương trình giả báo `icon_visible=true` (T09), hoặc khai gian lúc đồng ý, vì OGK không có cách nào xác minh tuổi hay quan hệ. Windows 11 còn hay giấu biểu tượng mới vào phần tràn của khay, nên biểu tượng có đó mà người dùng chưa chắc thấy. Trong trường hợp xấu nhất, thứ lộ ra vẫn chỉ là tên ứng dụng, tên miền và thời lượng.

### 2.3. Các mối đe dọa khác

#### T10. Cướp phiên của bố mẹ, CSRF

Kẻ tấn công có thể dùng XSS để lấy cookie, dựng trang độc để gửi POST thay bố mẹ, hoặc dùng lại cookie cũ sau khi bố mẹ đã đăng xuất.

Cookie của bố mẹ (`ogk_session`, 12 giờ) và của trẻ (`ogk_child_session`, 2 giờ) tách riêng, đều có `HttpOnly`, `Secure`, `SameSite=Lax`. Cookie chỉ chứa một mã ngẫu nhiên 256 bit, máy chủ chỉ lưu SHA-256 của mã đó. Đăng xuất là phiên bị hủy ở máy chủ, đổi mật khẩu thì các phiên khác bị hủy theo. Mọi POST, PUT, PATCH, DELETE đều phải có `X-CSRF-Token`. CSP chỉ cho chạy script của chính trang (`script-src 'self'`) và không cho nhúng khung (`frame-ancestors 'none'`), React thì tự thoát ký tự. Các thao tác nhạy cảm như ghép đôi, xóa dữ liệu, tạm nghỉ, tắt TOTP phải nhập lại mật khẩu.

Hiện phiên chưa tự hết hạn khi để không và chưa gắn với IP hay thiết bị. CSP còn mở `style-src 'unsafe-inline'`. `/child/login` không kiểm CSRF, nhưng có bị lợi dụng thì cũng chỉ dẫn vào trang chỉ đọc của trẻ.

#### T11. Dò mật khẩu đăng nhập

Mật khẩu tối thiểu 10 ký tự, băm bằng Argon2id (64 MiB, t = 3, p = 4). Sai 5 lần thì khóa 15 phút. Mỗi IP được gọi `/auth` 20 lần một phút và cả hệ thống 600 lần một phút. Bố mẹ có thể bật thêm TOTP. Email không tồn tại thì máy chủ vẫn so với một bản băm giả, để thời gian trả lời không khác nhau.

Mặt trái là ai đó có thể cố ý nhập sai để khóa bố mẹ 15 phút, vì khóa tính theo tài khoản. `/auth/register` trả 409 "Email này đã được đăng ký" nên dò được email nào đã có tài khoản. OGK chưa kiểm mật khẩu có nằm trong danh sách đã lộ không, và bộ giới hạn tần suất nằm trong RAM, tính riêng cho từng tiến trình.
=======
Phân loại: STRIDE I, E | Tác nhân: Người lớn lạm dụng có quyền Admin | Tài sản: A1, A7

Kịch bản xét trường hợp người trưởng thành có quyền Admin cài OGK lên máy tính của vợ hoặc chồng, người yêu hay nhân viên nhằm theo dõi lén. Hệ thống áp dụng bảy biện pháp hạn chế lạm dụng:

1. Biểu tượng khay luôn hiển thị kèm thông báo "OGK đang chạy..." mỗi lần khởi động.
2. Khi không hiển thị được biểu tượng, agent ngừng thu thập (`EventRecorder.record` trả `None` nếu `collecting()` sai) và tự dừng sau 60 giây.
3. Không có chế độ ẩn: dịch vụ mang tên và mô tả rõ ràng, không ẩn tiến trình và không chặn Task Manager (kiểm tra tự động bằng test).
4. Bước ghép đôi yêu cầu người cài xác nhận là cha mẹ hoặc người giám hộ hợp pháp của trẻ và lưu người đồng ý, thời điểm, IP cùng phiên bản văn bản.
5. Dữ liệu thu thập tối thiểu (không có tin nhắn, URL, tiêu đề cửa sổ, phím gõ hay ảnh chụp màn hình) nên ít giá trị cho mục đích do thám.
6. Quy trình gỡ cài đặt hợp pháp được công bố rõ ràng.
7. Tuyên bố phạm vi sử dụng hợp pháp ghi rõ trong `docs/PRIVACY.md` mục 2 và văn bản đồng ý.

Rủi ro còn lại là các biện pháp kỹ thuật không thể ngăn chặn tuyệt đối nếu kẻ lạm dụng có quyền Admin: họ có thể sửa mã nguồn Python để bỏ kiểm tra biểu tượng, chạy tiến trình giả nhịp `icon_visible=true` qua API cục bộ (T09) hoặc khai báo gian dối ở bước đồng ý vì phần mềm không xác minh được tuổi hay quan hệ pháp lý. Ngoài ra Windows 11 có thể thu gọn biểu tượng mới vào vùng tràn của khay hệ thống. Mức dữ liệu lộ tối đa vẫn chỉ giới hạn ở tên ứng dụng, tên miền và thời lượng. Trên máy ảo (`tests/results/m5_m6_may_ao.md`), khi không có biểu tượng, agent đã tự dừng sau 63 giây.

Mã và kiểm thử: `agent/ogk_agent/runtime.py::_watch_tray`, `collecting`, `run`; `core/events.py::EventRecorder.record`; `server/app/services/device_service.py::CONSENT_TEXT`, `create_pairing`; `tests/unit/test_filtering.py::test_no_collection_without_tray_icon`; `tests/unit/test_agent_policy_tokens.py::test_tray_watchdog_relaunch_then_self_stop`; `tests/unit/test_forbidden.py::test_agent_and_server_have_no_surveillance_apis`; `tests/unit/test_server_security.py::test_pairing_requires_consent`.

### 2.3. Các mối đe dọa khác

Mã T13 đã phân tích ở mục 2.2; các mối đe dọa còn lại được trình bày lần lượt dưới đây.

#### T10. Đánh cắp phiên phụ huynh và CSRF

Phân loại: STRIDE S | Tác nhân: Kẻ tấn công web | Tài sản: A2

Kẻ tấn công có thể tìm cách đánh cắp cookie qua XSS, gửi yêu cầu giả mạo liên trang hoặc tái sử dụng cookie sau khi phụ huynh đăng xuất. OGK tách riêng cookie `ogk_session` (12 giờ) và `ogk_child_session` (2 giờ), gắn đủ cờ `HttpOnly`, `Secure`, `SameSite=Lax`. Phiên lưu phía máy chủ (`sessions`) với mã ngẫu nhiên 256 bit lưu dạng SHA-256; đăng xuất hủy phiên ngay trên máy chủ và đổi mật khẩu hủy mọi phiên phụ huynh khác. Mọi yêu cầu ghi kiểm tra mã đồng bộ qua header `X-CSRF-Token`, kết hợp CSP (`script-src 'self'`, `frame-ancestors 'none'`), tự động thoát chuỗi của React và yêu cầu nhập lại mật khẩu cho thao tác nhạy cảm.

Rủi ro còn lại gồm chưa có thời hạn nhàn rỗi của phiên, phiên không ràng buộc IP hay thiết bị, `style-src 'unsafe-inline'` còn mở và `/child/login` miễn CSRF (login CSRF chỉ đưa vào phiên `child-view` chỉ đọc).

Mã và kiểm thử: `server/app/security/sessions.py`, `security/deps.py::load_session`, `main.py::security_middleware`; `tests/unit/test_server_security.py::test_session_cookie_flags`, `test_logout_revokes_server_session`, `test_csrf_required_for_writes`, `test_security_headers`.

#### T11. Dò mật khẩu và nhồi thông tin đăng nhập

Phân loại: STRIDE S, D | Tác nhân: Kẻ tấn công mạng | Tài sản: A2, A8

Kẻ tấn công thử dò mật khẩu phụ huynh hoặc cố tình kích hoạt cơ chế khóa tạm để ngăn phụ huynh đăng nhập. Hệ thống băm mật khẩu bằng Argon2id (64 MiB, t = 3, p = 4), bắt buộc độ dài tối thiểu 10 ký tự, khóa tạm 15 phút sau 5 lần sai, giới hạn 20 yêu cầu/phút/IP cho `/auth` (600 yêu cầu/phút/IP toàn cục), hỗ trợ TOTP và so sánh với bản băm giả khi email không tồn tại để cân bằng thời gian phản hồi.

Rủi ro còn lại là cơ chế khóa theo tài khoản có thể bị lợi dụng để gây DoS 15 phút, `/auth/register` trả 409 làm lộ email đã đăng ký, chưa kiểm tra danh sách mật khẩu bị lộ và bộ giới hạn tần suất nằm trong RAM từng tiến trình.

Mã và kiểm thử: `server/app/security/passwords.py`, `routers/auth.py::login`, `security/ratelimit.py`; `tests/unit/test_server_security.py::test_argon2id_hash_and_verify`, `test_lockout_after_5_failures`; `tests/unit/test_retention_audit.py::test_rate_limiter_sliding_window`, `test_totp_login_flow`.
>>>>>>> Stashed changes

#### T12. Xem dữ liệu của nhà khác (IDOR)

<<<<<<< Updated upstream
Một phụ huynh sửa `child_id`, `device_id` hoặc `request_id` trên URL để xem hay đổi dữ liệu nhà khác, hoặc trẻ xem dữ liệu của anh chị em.

Mọi truy vấn đều lọc `parent_id` ngay trong câu truy vấn. ID không phải của mình thì nhận 404, nên cũng không biết nó có tồn tại hay không. Trang của trẻ lấy `child_id` từ phiên chứ không lấy từ URL. Điểm cần nhớ là API viết sau này phải tự làm theo mẫu đó, vì chưa có gì tự động kiểm cho mọi route.
=======
Phân loại: STRIDE I, E | Tác nhân: Phụ huynh khác hoặc trẻ | Tài sản: A1, A3

Phụ huynh khác có thể sửa `child_id`, `device_id` hay `request_id` trên URL để đọc hoặc thay đổi dữ liệu gia đình khác, hoặc trẻ tìm cách xem dữ liệu anh chị em. Toàn bộ truy vấn đều lọc quyền sở hữu theo `parent_id` ngay trong câu truy vấn (`owned_child`, `owned_device`, nối theo `Child.parent_id`) và trả mã 404 khi ID không thuộc người gọi; vai trò `child-view` lấy `child_id` từ phiên thay vì URL.

Rủi ro còn lại là các endpoint phát triển thêm về sau phải tự tuân thủ cùng quy ước vì chưa có kiểm tra tự động bao phủ mọi route mới.

Mã và kiểm thử: `server/app/security/deps.py::owned_child`, `owned_device`, `require_child_view`; `server/app/routers/parent.py`, `routers/child.py`; `tests/integration/test_05_idor.py::test_parent_b_cannot_access_parent_a`, `test_child_view_reads_only_own_data`.
>>>>>>> Stashed changes

#### T14. Chen giữa agent và máy chủ

<<<<<<< Updated upstream
Ví dụ dựng Wi-Fi giả, cài CA giả vào máy để đọc HTTPS, hoặc giả làm máy chủ để đẩy lệnh và lấy token.

Agent chỉ dùng TLS 1.2 trở lên. Ngay sau khi bắt tay, nó so SHA-256 khóa công khai của máy chủ với giá trị đã ghim, đúng mới gửi byte HTTP đầu tiên. WebSocket cũng kiểm như vậy rồi mới gửi token. Sai pin thì từ chối, và mã ghép đôi không bị mất. Giả sử kênh truyền vẫn bị chiếm thì chính sách giả cũng không có chữ ký đúng.

Khi không có `ca_file`, agent bỏ qua bước kiểm chuỗi chứng chỉ và tên máy, chỉ dựa vào pin; pin đúng thì vẫn an toàn tương đương. Đổi chứng chỉ máy chủ thì phải cấu hình lại pin trên từng máy. Phía dashboard yếu hơn: chứng chỉ do nhóm tự ký, và nếu bố mẹ quen tay bấm bỏ qua cảnh báo thì có thể bị chen giữa thật.

#### T15. Lộ cơ sở dữ liệu

Nếu ai đó lấy được `ogk.db` hoặc bản sao lưu, tên trẻ, ảnh đại diện, bí mật TOTP và fingerprint của thiết bị đã được mã hóa AES-256-GCM với nonce ngẫu nhiên 96 bit. Mã phiên, các token, mã ghép đôi và mã đăng nhập của trẻ chỉ lưu SHA-256. Mật khẩu và bản băm gỡ cài đặt dùng Argon2id. `OGK_DATA_KEY` lấy từ biến môi trường hoặc `.env`, không nằm trong code và đã có trong `.gitignore`.
=======
Phân loại: STRIDE T, I | Tác nhân: Kẻ tấn công mạng hoặc trẻ | Tài sản: A3, A5

Kẻ tấn công dựng Wi-Fi giả hoặc cài CA giả nhằm chặn bắt HTTPS, giả mạo máy chủ để gửi lệnh hoặc lấy token. Kênh truyền ép tối thiểu TLS 1.2 (`ssl.TLSVersion.TLSv1_2`); agent ghim mã SHA-256 của SPKI máy chủ và kiểm tra ngay sau bắt tay TLS trước khi gửi bất kỳ byte HTTP hay khung xác thực WebSocket nào. Ngoài ra gói chính sách vẫn buộc phải hợp lệ chữ ký Ed25519.

Rủi ro còn lại là nếu bỏ trống `ca_file`, agent chỉ kiểm tra dựa vào pin SPKI (tương đương nếu pin đúng); khi đổi chứng chỉ máy chủ phải cập nhật lại pin trên các máy con; phía trình duyệt của phụ huynh dùng CA tự ký nên thói quen bỏ qua cảnh báo chứng chỉ vẫn tiềm ẩn nguy cơ MITM.

Mã và kiểm thử: `agent/ogk_agent/sync/pinning.py::open_pinned_socket`, `check_pin`, `PinnedHTTPSConnection`; `tests/integration/test_04_07_offline_pin.py::test_7_agent_rejects_mismatched_pin`.

#### T15. Lộ cơ sở dữ liệu

Phân loại: STRIDE I | Tác nhân: Kẻ đánh cắp CSDL | Tài sản: A1, A2, A5

Tệp `ogk.db` hoặc bản sao lưu có thể bị lấy cắp. Các trường nhạy cảm (`children.display_name`, `children.avatar_image`, `parents.totp_secret`, `devices.fingerprint`) được mã hóa AES-256-GCM với nonce 96 bit ngẫu nhiên; mọi token và mã dùng một lần lưu dạng SHA-256; mật khẩu và bản băm gỡ cài đặt dùng Argon2id; khóa `OGK_DATA_KEY` đọc từ `.env` hoặc biến môi trường (nằm trong `.gitignore`).

Rủi ro còn lại là email phụ huynh, tên ứng dụng, tên miền, lý do yêu cầu và nhật ký kiểm toán lưu bản rõ; nếu chiếm quyền toàn máy chủ thì tệp `.env` nằm cùng máy cũng bị lộ; chưa có quy trình xoay vòng khóa.

Mã và kiểm thử: `server/app/security/crypto.py::EncryptedText`, `sha256_hex`; `server/app/config.py::get_settings`; `tests/unit/test_server_security.py::test_encrypted_columns_not_plaintext_in_db`, `test_aes_gcm_roundtrip_and_tamper`; `tests/unit/test_forbidden.py::test_no_secrets_committed`.
>>>>>>> Stashed changes

Email của bố mẹ, tên ứng dụng, tên miền, lý do trong yêu cầu và nhật ký thì lưu dạng đọc được. Nếu cả máy chủ bị chiếm thì `.env` ở ngay đó, khóa cũng lộ. Nhóm chưa làm phần đổi khóa định kỳ.

<<<<<<< Updated upstream
#### T16. Làm giả chính sách

Kẻ tấn công tự viết một chính sách "không giới hạn" rồi tìm cách cho agent nhận.

Chính sách được ký Ed25519 trên JSON đã chuẩn hóa (khóa sắp thứ tự, không khoảng trắng). Agent chỉ giữ khóa công khai, nên lấy được khóa trên máy trẻ cũng không ký được. HMAC thì không được như vậy, vì hai bên giữ chung một khóa. Chữ ký sai thì agent giữ luật cũ và ghi sự cố.

Khóa riêng đang nằm ở `server/instance/policy_signing_key.pem` dưới dạng PEM không mã hóa. Ai chiếm được máy chủ là ký được, và nhóm chưa có cách đổi khóa ký.

#### T17. Làm ngập API

Kẻ tấn công gửi đăng nhập liên tục, gửi lô sự kiện khổng lồ hoặc mở thật nhiều WebSocket.

Mỗi IP được 600 yêu cầu một phút trên toàn hệ thống. `/auth`, `/enroll` và `/child/login` được 20 yêu cầu một phút, đếm riêng. Nội dung gửi lên tối đa 1 MB, mỗi lô tối đa 500 sự kiện và 50 sự cố, danh sách phân trang tối đa 100 dòng. ID lệnh xác nhận sai kiểu thì trả 422. Với WebSocket, tin đầu tiên phải là `type=auth` kèm token hợp lệ trong 10 giây. Sau đó cứ 30 giây im lặng là máy chủ kiểm lại token và thiết bị, hỏng thì đóng với mã 4401.
=======
Phân loại: STRIDE T, S | Tác nhân: Trẻ hoặc kẻ tấn công mạng | Tài sản: A3

Kẻ tấn công tìm cách tự tạo gói chính sách không giới hạn có chữ ký hợp lệ. OGK ký gói JSON chuẩn hóa bằng Ed25519; agent chỉ giữ khóa công khai nên lấy được khóa trên máy trẻ cũng không ký giả được (khắc phục nhược điểm dùng chung khóa của HMAC). Sai chữ ký khiến agent giữ chính sách cũ và báo sự cố.

Rủi ro còn lại là khóa riêng lưu dạng PEM không mã hóa tại `server/instance/policy_signing_key.pem` (chiếm được máy chủ sẽ ký được luật giả) và chưa có cơ chế xoay vòng khóa ký.

Mã và kiểm thử: `server/app/security/signing.py::PolicySigner`, `canonical_json`; `agent/ogk_agent/core/policy.py::verify_envelope`; `tests/unit/test_server_security.py::test_policy_signature_detects_tamper`; `tests/unit/test_agent_policy_tokens.py::test_agent_rejects_tampered_and_older_policy`; `tests/integration/test_01_03_sync.py::test_policy_with_tampered_signature_rejected`.

#### T17. Làm ngập API

Phân loại: STRIDE D | Tác nhân: Kẻ tấn công mạng hoặc máy bị chiếm | Tài sản: A8

Kẻ tấn công gửi lượng lớn yêu cầu đăng nhập, lô sự kiện lớn hoặc mở nhiều kết nối WebSocket. Máy chủ áp giới hạn tần suất theo cửa sổ trượt theo IP (600 yêu cầu/phút toàn cục; 20 yêu cầu/phút cho `/auth`, `/enroll` và `/child/login`), giới hạn thân yêu cầu 1 MB, giới hạn mỗi lô tối đa 500 sự kiện và 50 sự cố, kiểm kiểu danh sách mã lệnh xác nhận và phân trang tối đa 100 dòng. Với WebSocket, kết nối phải gửi `type=auth` hợp lệ trong 10 giây đầu, sau đó cứ 30 giây nhàn rỗi máy chủ kiểm lại token và đóng với mã 4401 nếu thiết bị đã bị thu hồi hoặc hết hạn.

Rủi ro còn lại là bộ đếm nằm trong RAM từng tiến trình (không chia sẻ giữa nhiều worker và mất khi khởi động lại), giới hạn kích thước dựa trên header `Content-Length` (chưa chặn sớm lưu lượng chunked), WebSocket chưa đi qua middleware giới hạn tần suất và nhiều người dùng sau cùng NAT dùng chung một hạn mức IP.

Mã và kiểm thử: `server/app/main.py::security_middleware`, `security/ratelimit.py::SlidingWindowLimiter`, `server/app/schemas/__init__.py`, `routers/device.py::device_ws`; `tests/unit/test_retention_audit.py::test_rate_limiter_sliding_window`; `tests/integration/test_p5_and_hardening.py::test_ws_requires_auth_message_type`.
>>>>>>> Stashed changes

Các bộ đếm nằm trong RAM của từng tiến trình, khởi động lại là mất và không dùng chung được nếu chạy nhiều worker. Giới hạn 1 MB dựa vào `Content-Length` nên yêu cầu kiểu chunked không bị chặn sớm. WebSocket không đi qua bộ giới hạn, kết nối chưa đăng nhập vẫn giữ chỗ được tối đa 10 giây. Nhiều người sau cùng một NAT thì dùng chung hạn mức của một IP.

<<<<<<< Updated upstream
#### T18. Chối việc mình đã làm

"Tôi có đổi luật đâu", "con có xin thêm giờ đâu", "tôi chưa từng đồng ý".

Nhật ký chỉ thêm vào, không có API nào để sửa hay xóa. Mỗi dòng có người làm, thời điểm, IP, giá trị cũ và mới. Sự cố từ máy của trẻ được ghi với tên `device`. Việc đồng ý có bản ghi riêng trong `consents` và dòng `consent.given`. Yêu cầu của trẻ được lưu kèm câu trả lời của bố mẹ. Bấm "Xóa toàn bộ dữ liệu" cũng không xóa nhật ký mà chỉ thêm dòng `data.wipe`.

Người quản lý máy chủ mở file SQLite ra thì vẫn sửa được, vì nhật ký chưa có chuỗi băm. Nhật ký chỉ giữ 90 ngày. Xóa hẳn hồ sơ một trẻ thì nhật ký và bản ghi đồng ý của trẻ đó cũng mất, chỉ còn dòng `child.deleted` không kèm tên.

#### T19. Lộ trang của trẻ

Mã đăng nhập vào trang của trẻ chỉ sống 2 phút, dùng một lần, máy chủ chỉ lưu SHA-256. Mã đặt sau dấu `#` trong URL nên không rơi vào log. Phiên mở ra chỉ đọc được dữ liệu của chính trẻ đó và hết hạn sau 2 giờ.

Trong 2 giờ đó cookie vẫn nằm trong trình duyệt, nên anh chị em dùng chung một tài khoản Windows có thể xem báo cáo của nhau.

#### T20. Rút mạng thật lâu

Trẻ rút mạng hoặc chặn máy chủ OGK, chờ chính sách hết hạn để thoát.

Mặc định sau 7 ngày không liên lạc được, OGK vẫn giữ hạn mức, lịch và bộ lọc đã lưu, chỉ luôn mở nhóm giáo dục và danh sách an toàn NT6. Nhóm chọn cách này (fail-closed có giới hạn) vì nếu mở hết thì rút mạng thành mẹo ai cũng biết, còn khóa hết thì trẻ không học được khi nhà mất mạng lâu. Lúc hết hạn agent ghi sự cố `policy_expired` một lần, gửi khi có mạng, và báo cho trẻ biết.

Bố mẹ có thể đổi sang `fail_open`. Khi đó hết hạn là tắt cả khóa giờ, lọc web lẫn chặn ứng dụng, có thông báo cho trẻ. Chọn cách này thì chấp nhận là rút mạng đủ ngày sẽ vượt được.

#### T21. Lợi dụng proxy HTTP để đọc nội dung

Proxy HTTP (F2.8) là phần thêm, có người sẽ hỏi nó có đọc được trẻ xem gì không.

Proxy mặc định tắt và chỉ nghe ở `127.0.0.1`. Với HTTPS, nó chỉ thấy tên máy trong lệnh `CONNECT` rồi chuyển nguyên byte. Trong code không có phần giải mã TLS, cũng không cài CA. Proxy không ghi URL hay đường dẫn, chặn trang nào thì chỉ báo tên miền cấp hai.

Với HTTP không mã hóa, proxy có nhìn thấy đường dẫn để so luật, dù không lưu lại. Ai sửa code thì thêm được phần ghi log, đây là điều khó tránh với phần mềm mở mã nguồn.
=======
Phân loại: STRIDE R | Tác nhân: Phụ huynh hoặc trẻ | Tài sản: A7

Một bên có thể phủ nhận thao tác đã thực hiện như thay đổi luật, gửi yêu cầu hay xác nhận đồng ý. Nhật ký kiểm toán chỉ hỗ trợ ghi thêm (không có API sửa hoặc xóa), lưu tác nhân, thời điểm, IP cùng giá trị cũ và mới; thao tác "Xóa toàn bộ dữ liệu" giữ nguyên nhật ký và ghi thêm dòng `data.wipe`; các sự cố từ agent ghi với tác nhân `device`; đồng ý ghép đôi lưu riêng trong `consents` kèm dòng `consent.given`.

Rủi ro còn lại là người vận hành có quyền ghi tệp SQLite vẫn sửa trực tiếp được bảng nhật ký do chưa có chuỗi băm chống sửa, nhật ký tự xóa sau 90 ngày và xóa hẳn hồ sơ trẻ sẽ xóa cascade các dòng gắn với trẻ đó (chỉ còn dòng `child.deleted` không tên).

Mã và kiểm thử: `server/app/services/audit.py::record`, `routers/parent.py::list_audit`, `services/wipe_service.py`, `services/device_service.py::create_pairing`; `tests/unit/test_retention_audit.py::test_audit_has_no_update_or_delete_api`, `test_policy_change_audited_with_old_new_and_friendly_text`; `tests/integration/test_privacy_hardening.py::test_wipe_keeps_audit_and_clears_unsent_child_text`.

#### T19. Lộ trang của trẻ

Phân loại: STRIDE I | Tác nhân: Người dùng chung máy hoặc tiến trình cục bộ | Tài sản: A1

Mã mở trang `child-view` có thể bị lộ hoặc phiên còn tồn tại trên trình duyệt dùng chung. Mã đăng nhập có hạn 2 phút, dùng một lần, chỉ lưu SHA-256 và nằm sau dấu `#` trong URL để không lọt vào log máy chủ; phiên `child-view` chỉ đọc dữ liệu của đúng trẻ trong 2 giờ.

Rủi ro còn lại là trong thời hạn 2 giờ của cookie, người khác dùng chung tài khoản Windows và trình duyệt vẫn xem được báo cáo trên trang này.

Mã và kiểm thử: `server/app/routers/device.py::child_login_code`, `routers/child.py::child_login`; `agent/ogk_agent/runtime.py::child_web_url`; `tests/integration/test_05_idor.py::test_child_view_reads_only_own_data`.

#### T20. Ngắt mạng lâu ngày

Phân loại: STRIDE T, D | Tác nhân: Trẻ | Tài sản: A3, A4

Trẻ rút mạng hoặc chặn truy cập máy chủ OGK để chờ chính sách hết hạn rồi thoát kiểm soát (P5). Mặc định sau N = 7 ngày mất kết nối, agent áp chế độ fail-closed có giới hạn: giữ nguyên hạn mức, lịch và bộ lọc lưu đệm, chỉ mở rộng nhóm giáo dục cùng danh sách NT6, đồng thời ghi sự cố `policy_expired` một lần và báo cho trẻ. Chế độ `fail_open` chỉ kích hoạt khi phụ huynh chủ động chọn, khi đó mới tắt đồng thời khóa thời gian, lọc DNS và chặn ứng dụng.

Rủi ro còn lại là nếu phụ huynh chọn `fail_open`, trẻ có thể vượt giới hạn bằng cách ngắt mạng đủ N ngày.

Mã và kiểm thử: `agent/ogk_agent/runtime.py::expired`, `expired_limited`, `expired_fail_open`, `_check_expiry`; `dns/matcher.py::DomainMatcher.decide`; `tests/integration/test_p5_and_hardening.py::test_p5_fail_closed_limited_keeps_rules_but_opens_education`, `test_p5_fail_open_disables_all_enforcement`.

#### T21. Lạm dụng proxy HTTP tùy chọn để chặn bắt nội dung

Phân loại: STRIDE I, E | Tác nhân: Phụ huynh lạm dụng hoặc kẻ tấn công cục bộ | Tài sản: A1

Proxy HTTP tùy chọn (F2.8) có nguy cơ bị hiểu nhầm hoặc biến thành công cụ MITM. Trong OGK, proxy này mặc định tắt và chỉ lắng nghe trên `127.0.0.1`; với lưu lượng HTTPS, proxy chỉ đọc tên máy chủ trong lệnh `CONNECT` rồi chuyển nguyên vẹn dòng byte mà không cài CA và không có mã giải mã TLS; hệ thống không ghi URL hay đường dẫn, khi chặn chỉ ghi tên miền cấp hai.

Rủi ro còn lại là với HTTP không mã hóa, proxy về kỹ thuật đọc được đường dẫn để so luật dù mã nguồn không lưu lại; người sửa mã nguồn mở vẫn có thể tự thêm mã ghi log.

Mã và kiểm thử: `agent/ogk_agent/dns/http_proxy.py::HttpFilterProxy._tunnel`, `path_blocked`; `tests/integration/test_http_proxy.py::test_connect_blocks_by_host_and_tunnels_without_decrypting`, `test_http_path_filter_and_forward`, `test_default_off`.

## 3. Bảng kiểm OWASP ASVS 4.0 (mức 1 và 2, rút gọn)
>>>>>>> Stashed changes

## 3. Checklist OWASP ASVS 4.0

<<<<<<< Updated upstream
Nhóm chọn các mục mức 1 và 2 có liên quan tới OGK. "Một phần" nghĩa là đã làm nhưng còn thiếu, lý do ghi ngay trong ô. File code và test của từng mục ở mục 5.
=======
| Mã | Yêu cầu | Hiện thực trong OGK | Bằng chứng | Trạng thái |
| --- | --- | --- | --- | --- |
| V2.1.1 | Độ dài mật khẩu tối thiểu (ASVS yêu cầu 12 ký tự) | Tối thiểu 10 ký tự theo F5.1, tối đa 256 ký tự | `security/passwords.py::validate_password_policy` | Một phần |
| V2.1.7 | Kiểm tra mật khẩu đã bị rò rỉ | Chưa cài đặt (cần chạy ngoại tuyến để giữ C3) | Chưa có | Chưa |
| V2.2.1 | Giới hạn tần suất và khóa tài khoản chống dò tự động | 20 yêu cầu/phút/IP cho `/auth`; khóa 15 phút sau 5 lần sai; ghi nhật ký kiểm toán | `routers/auth.py::login`, `security/ratelimit.py`; `test_lockout_after_5_failures`, `test_rate_limiter_sliding_window` | Một phần (bộ đếm trong RAM; khóa tài khoản có thể bị DoS) |
| V2.4.1 | Băm mật khẩu bằng hàm chậm có muối | Argon2id (64 MiB, t = 3, p = 4) qua passlib | `security/passwords.py`; `test_argon2id_hash_and_verify` | Đạt |
| V2.8.1, V2.8.4 | OTP theo thời gian; chống dùng lại mã | TOTP (pyotp, `valid_window=1`), bí mật mã hóa AES-GCM; chưa chặn dùng lại trong cùng cửa sổ | `routers/auth.py::login`, `totp_enable`; `test_totp_login_flow` | Một phần |
>>>>>>> Stashed changes

| Mục | Yêu cầu | OGK đang làm | Kết quả |
>>>>>>> Stashed changes
| --- | --- | --- | --- |
| V2.1.1 | Độ dài mật khẩu | 10 đến 256 ký tự theo đề; ASVS yêu cầu tối thiểu 12 | Một phần |
| V2.1.7 | Kiểm tra mật khẩu đã lộ | Chưa thực hiện | Chưa |
| V2.2.1 | Chống dò tự động | Giới hạn tần suất, khóa tạm 15 phút; bộ đếm nằm trong RAM | Một phần |
| V2.4.1 | Băm mật khẩu | Argon2id (64 MiB, t = 3, p = 4) | Đạt |
| V2.8.1, V2.8.4 | OTP theo thời gian, dùng một lần | Có TOTP; chưa chặn dùng lại mã còn hiệu lực | Một phần |
| V3.2.1, V3.2.2 | Phiên mới và đủ ngẫu nhiên | Mã 256 bit mới cho mỗi lần đăng nhập | Đạt |
| V3.3.1 | Đăng xuất hủy phiên | Hủy phía máy chủ | Đạt |
| V3.3.2 | Thời hạn phiên | 12 giờ (phụ huynh), 2 giờ (trẻ); chưa có thời hạn khi không hoạt động | Một phần |
| V3.4.1 đến V3.4.3 | Cookie an toàn | `HttpOnly`, `Secure`, `SameSite=Lax` | Đạt |
| V4.1.3, V4.2.1 | Quyền tối thiểu, chống IDOR | Ba vai trò; lọc chủ sở hữu trong truy vấn | Đạt |
| V4.2.2, V13.2.3 | Chống CSRF | `X-CSRF-Token` cho mọi thao tác ghi | Đạt |
| V5.1.3, V5.1.4 | Kiểm tra dữ liệu vào | Pydantic từ chối trường lạ, giới hạn độ dài và khoảng giá trị | Đạt |
| V5.3.3, V5.3.4 | Chống XSS và SQL injection | React, CSP, SQLAlchemy ORM | Đạt |
| V6.2.1, V6.2.2 | Thuật toán mật mã chuẩn | AES-256-GCM, Ed25519, SHA-256, Argon2id | Đạt |
| V6.3.1 | Số ngẫu nhiên an toàn | `secrets` và `os.urandom` | Đạt |
| V6.4.1, V6.4.2 | Quản lý khóa | Khóa đặt ngoài mã nguồn; khóa ký chưa mã hóa, chưa thay định kỳ | Một phần |
| V7.1.1 | Không ghi bí mật vào nhật ký | Không ghi mật khẩu và token | Đạt |
| V7.2.1, V7.2.2 | Ghi sự kiện đăng nhập và phân quyền | Có ghi đăng nhập, đồng ý, gỡ cài đặt và thay đổi chính sách | Đạt |
| V7.3.3 | Chống sửa nhật ký | Không có API sửa, xóa; chưa có chuỗi băm | Một phần |
| V8.1 | Bảo vệ dữ liệu trên máy của trẻ | DPAPI và ACL, đã thử trên máy ảo | Đạt |
| V8.2.1 | Không lưu cache dữ liệu nhạy cảm | `Cache-Control: no-store` cho API | Đạt |
| V8.3.1 | Không đặt dữ liệu nhạy cảm trong URL | Không có thông tin cá nhân trong query | Đạt |
| V8.3.2, V8.3.8 | Xuất, xóa và tự hết hạn | Có xuất, xóa và lưu 90 ngày; chưa xóa được tài khoản phụ huynh | Một phần |
| V9.1.1 | Luôn dùng TLS | Dashboard, API và WebSocket đều qua TLS | Đạt |
| V9.1.2, V9.1.3 | TLS 1.2 trở lên, bộ mã mạnh | Đo ngày 23/12/2026: từ chối TLS 1.0 và 1.1, mọi bộ mã TLS 1.2 được nhận đều dùng ECDHE | Đạt |
| V9.2.1, V9.2.4 | Chứng chỉ tin cậy | Agent ghim khóa; dashboard dùng CA tự ký | Một phần |
| V13.1.3, V13.2.1 | URL và phương thức hợp lệ | Khai báo phương thức cho từng route, kiểm tra chủ sở hữu | Đạt |
| V13.1 (bổ sung) | Giới hạn kích thước và tần suất | 1 MB, giới hạn theo IP; WebSocket chưa giới hạn tần suất | Một phần |
| V14.1 (bổ sung) | Quyền tài khoản và thư mục | Đặt ACL khi cài; cảnh báo nếu trẻ là Admin | Đạt |
| V14.2.1 | Ghim phiên bản thư viện | Có trong `requirements.txt` và `package-lock.json` | Đạt |
| V14.3.2 | Không lộ thông tin thừa | Không bật debug; trang tài liệu API còn mở | Một phần |
| V14.4.3 đến V14.4.7 | Header bảo mật | CSP, HSTS, `nosniff`, `X-Frame-Options`; HSTS chưa có `includeSubDomains` | Một phần |

<<<<<<< Updated upstream
## 7. Hướng khắc phục
=======
<<<<<<< Updated upstream
## 4. Việc nên làm tiếp
=======
| Mã | Yêu cầu | Hiện thực trong OGK | Bằng chứng | Trạng thái |
| --- | --- | --- | --- | --- |
| V3.2.1, V3.2.2 | Cấp mã phiên mới khi đăng nhập, entropy từ 64 bit | `create_session` sinh `secrets.token_urlsafe(32)` (256 bit) mỗi lần đăng nhập | `security/sessions.py::create_session` | Đạt |
| V3.3.1 | Đăng xuất hủy phiên phía máy chủ | `revoke_session` đặt `revoked = True`, cookie cũ bị từ chối | `security/sessions.py::revoke_session`; `test_logout_revokes_server_session` | Đạt |
| V3.3.2 | Hạn tuyệt đối, hạn nhàn rỗi và xác thực lại | Hạn tuyệt đối 12 giờ (phụ huynh) và 2 giờ (trẻ); yêu cầu nhập lại mật khẩu cho thao tác nhạy cảm; chưa có hạn nhàn rỗi | `config.py::session_hours`, `routers/child.py::child_login`, `routers/parent.py::delete_child` | Một phần |
| V3.4.1–V3.4.3 | Cờ `Secure`, `HttpOnly`, `SameSite` cho cookie | `ogk_session` và `ogk_child_session` đều gắn `HttpOnly; Secure; SameSite=Lax; Path=/` | `security/sessions.py`; `test_session_cookie_flags`, `test_child_page_in_same_browser_does_not_log_parent_out` | Đạt |
>>>>>>> Stashed changes
>>>>>>> Stashed changes

Các hạng mục dưới đây chưa được thực hiện.

<<<<<<< Updated upstream
| Ưu tiên | Vấn đề | Hướng khắc phục | Liên quan |
=======
<<<<<<< Updated upstream
| Ưu tiên | Vấn đề | Hướng làm | Mối đe dọa |
>>>>>>> Stashed changes
| --- | --- | --- | --- |
| Cao | Bảo vệ token phụ thuộc vào ACL | Duy trì tài khoản chuẩn cho trẻ; chuyển DPAPI sang tài khoản SYSTEM | T07, T08 |
| Trung bình | Luật dự phòng khác luật của gia đình | Lưu thêm một bản chính sách hợp lệ gần nhất | T05 |
| Trung bình | Có thể giả tín hiệu biểu tượng | Agent tự kiểm tra tiến trình Tray hoặc yêu cầu tín hiệu có chữ ký | T09, T13 |
| Trung bình | Bộ đếm tần suất nằm trong RAM | Giới hạn tại reverse proxy, bổ sung giới hạn cho WebSocket | T17 |
| Trung bình | Khóa ký chưa mã hóa, chưa thay được | Mã hóa khóa, cho agent nhận hai khóa công khai để chuyển đổi | T16 |
| Thấp | Dò được email, cố ý khóa được tài khoản | Trả thông báo chung, khóa theo cặp tài khoản và IP | T11 |
<<<<<<< Updated upstream
| Thấp | Phiên không hết hạn khi không hoạt động | Thêm thời hạn 30 đến 60 phút | T10 |
| Thấp | Bản băm gỡ cài đặt không cập nhật, mã TOTP dùng lại được | Gửi bản băm mới xuống agent, ghi nhớ mã đã dùng | T07, T11 |
=======
| Thấp | Phiên không hết hạn khi để không | Thêm hạn 30 đến 60 phút | T10 |
| Thấp | Bản băm gỡ cài đặt không đổi theo mật khẩu, mã TOTP dùng lại được | Gửi bản băm mới qua lệnh, nhớ mã TOTP vừa dùng | T07, T11 |
=======
| Mã | Yêu cầu | Hiện thực trong OGK | Bằng chứng | Trạng thái |
| --- | --- | --- | --- | --- |
| V4.1.3, V4.2.1 | Đặc quyền tối thiểu và chống IDOR | Ba vai trò `parent`, `child-view`, `admin`; lọc `parent_id` trong truy vấn và trả 404; `child-view` chỉ đọc dữ liệu của mình; `admin` chỉ xem số đếm tổng qua `/api/v1/admin/overview` | `security/deps.py`, `routers/parent.py::admin_overview`; `test_parent_b_cannot_access_parent_a`, `test_child_view_reads_only_own_data`, `test_admin_role_overview_without_personal_data` | Đạt |
| V4.2.2, V13.2.3 | Chống CSRF cho thao tác ghi dùng cookie | Token đồng bộ qua `X-CSRF-Token`, so sánh thời gian hằng cho mọi POST/PUT/PATCH/DELETE; API thiết bị dùng Bearer được miễn | `main.py::security_middleware` (`CSRF_EXEMPT`); `test_csrf_required_for_writes` | Đạt |
>>>>>>> Stashed changes
>>>>>>> Stashed changes

## 8. Mã nguồn và bài kiểm thử tiêu biểu

<<<<<<< Updated upstream
Mã nguồn của agent nằm trong `agent/ogk_agent/`, của máy chủ trong `server/app/`. Bài kiểm thử chạy bằng `run_tests.bat`.

| Mối đe dọa | Mã nguồn chính | Bài kiểm thử tiêu biểu |
| --- | --- | --- |
| T01 | `core/clock_guard.py` | `test_clock_rollback_3h_does_not_increase_quota` |
| T02 | `apps/app_controller.py` | `test_renamed_notepad_detected_by_sha256` |
| T03 | `dns/doh.py`, `dns/matcher.py` | `test_doh_canary_and_endpoints_nxdomain` |
| T04, T13 | `runtime.py` | `test_tray_watchdog_relaunch_then_self_stop`, `test_no_collection_without_tray_icon` |
| T05, T06, T16 | `core/policy.py`, `security/signing.py` | `test_agent_rejects_tampered_and_older_policy` |
| T07 | `routers/device.py` | `test_uninstall_requires_parent_password_online` |
| T08, T09 | `storage/secrets.py`, `ipc/local_api.py` | `test_local_api_rejects_bad_token_and_rate_limits_requests` |
| T10, T11 | `security/sessions.py`, `security/passwords.py` | `test_csrf_required_for_writes`, `test_lockout_after_5_failures` |
| T12, T19 | `security/deps.py` | `test_parent_b_cannot_access_parent_a`, `test_child_view_reads_only_own_data` |
| T14 | `sync/pinning.py` | `test_7_agent_rejects_mismatched_pin` |
| T15 | `security/crypto.py` | `test_encrypted_columns_not_plaintext_in_db` |
| T17 | `security/ratelimit.py` | `test_rate_limiter_sliding_window` |
| T18 | `services/audit.py` | `test_audit_has_no_update_or_delete_api` |
| T20 | `runtime.py` | `test_p5_fail_closed_limited_keeps_rules_but_opens_education` |
| T21 | `dns/http_proxy.py` | `test_connect_blocks_by_host_and_tunnels_without_decrypting` |
=======
<<<<<<< Updated upstream
Code của agent nằm trong `agent/ogk_agent/`, của máy chủ trong `server/app/`. Test nằm trong `tests/unit/` và `tests/integration/`, chạy hết bằng `run_tests.bat`, không cần Internet hay quyền Admin. Kết quả lần chạy thật ở `tests/results/run_tests_window.png`.
=======
| Mã | Yêu cầu | Hiện thực trong OGK | Bằng chứng | Trạng thái |
| --- | --- | --- | --- | --- |
| V5.1.3, V5.1.4 | Kiểm tra đầu vào chặt theo danh sách cho phép | Pydantic `extra="forbid"`, kiểm độ dài và khoảng giá trị, regex tên miền, 9 loại sự kiện, từ chối URL trong `subject` | `server/app/schemas/__init__.py`, `services/event_service.py::subject_is_safe`; `test_event_ingest_idempotent_and_rejects_urls` | Đạt |
| V5.3.3, V5.3.4 | Chống XSS và SQL injection | React tự thoát chuỗi kết hợp CSP `script-src 'self'`; dùng SQLAlchemy ORM; kiểm tra path traversal (`resolve()` và `parents`) khi phục vụ tệp tĩnh | `main.py::_mount_dashboard`, `CSP`; `test_security_headers` | Đạt (`style-src 'unsafe-inline'` còn mở) |
>>>>>>> Stashed changes

Các phép thử cần quyền Admin chỉ làm trên máy ảo, không thử trên trẻ em thật hay máy của người khác. Kết quả gốc ở `tests/results/m3_vuot_rao.md` (T03, T05, T07, T08) và `tests/results/m5_m6_may_ao.md` (T01, T04, T13).

<<<<<<< Updated upstream
| Mã | Code | Test |
| --- | --- | --- |
| T01 | `core/clock_guard.py` | `test_clock_rollback_3h_does_not_increase_quota`, `test_clock_rollback_same_day_quota_unchanged`, `test_clock_rollback_across_restart_detected`, `test_server_time_corrects_wall_drift` |
| T02 | `apps/hashing.py`, `apps/app_controller.py` | `test_renamed_notepad_detected_by_sha256`, `test_allow_rule_requires_hash_and_protected_processes` |
| T03 | `dns/doh.py`, `dns/matcher.py`, `dns/connection_guard.py`, `tools/dns_config.ps1`, `tools/browser_policy.bat` | `test_doh_canary_and_endpoints_nxdomain`, `test_safesearch_mapping`, `test_tcp_and_safesearch_and_aaaa` |
| T04 | `runtime.py` (`_watch_tray`, `_lock_fallback`), `core/timekeeper.py` | `test_tray_watchdog_relaunch_then_self_stop`, `test_persist_every_10s_loses_at_most_10s` |
| T05 | `runtime.py` (`_load_cached_policy`), `core/policy.py` (`verify_envelope`, `fallback_paired_policy`), `data/categories.csv`, `install_agent_service.bat` | `test_agent_rejects_tampered_and_older_policy`, `test_tampered_cache_falls_back_to_conservative_policy`, `test_agent_bundled_categories_identical_to_server` |
| T06 | `core/policy.py` (`verify_envelope`), `runtime.py` (`apply_envelope`) | `test_agent_rejects_tampered_and_older_policy`, `test_policy_with_tampered_signature_rejected` |
| T07 | `routers/device.py` (`uninstall`), `__main__.py` (`cmd_uninstall`), `uninstall_agent.bat` | `test_uninstall_requires_parent_password_online`, `test_uninstall_offline_uses_local_argon2_verifier` |
| T08 | `storage/secrets.py`, `core/events.py`, `services/device_service.py`, `services/event_service.py` | `test_device_token_expiry_refresh_and_revocation`, `test_refresh_token_expires_after_90_days`, `test_tray_token_in_separate_ipc_folder` |
| T09 | `ipc/local_api.py` | `test_tray_token_in_separate_ipc_folder`, `test_local_api_rejects_bad_token_and_rate_limits_requests` |
| T10 | `security/sessions.py`, `security/deps.py`, `main.py` (`security_middleware`) | `test_session_cookie_flags`, `test_logout_revokes_server_session`, `test_csrf_required_for_writes`, `test_security_headers`, `test_child_page_in_same_browser_does_not_log_parent_out` |
| T11 | `security/passwords.py`, `security/ratelimit.py`, `routers/auth.py` | `test_argon2id_hash_and_verify`, `test_lockout_after_5_failures`, `test_rate_limiter_sliding_window`, `test_totp_login_flow` |
| T12 | `security/deps.py` (`owned_child`, `owned_device`, `require_child_view`), `routers/parent.py`, `routers/child.py` | `test_parent_b_cannot_access_parent_a`, `test_child_view_reads_only_own_data`, `test_admin_role_overview_without_personal_data` |
| T13 | `runtime.py` (`_watch_tray`, `collecting`), `core/events.py`, `services/device_service.py` (`CONSENT_TEXT`, `create_pairing`) | `test_no_collection_without_tray_icon`, `test_tray_watchdog_relaunch_then_self_stop`, `test_agent_and_server_have_no_surveillance_apis`, `test_pairing_requires_consent` |
| T14 | `sync/pinning.py`, `tools/gen_certs.py` | `test_7_agent_rejects_mismatched_pin` |
| T15 | `security/crypto.py`, `config.py`, `tools/gen_env.py` | `test_encrypted_columns_not_plaintext_in_db`, `test_aes_gcm_roundtrip_and_tamper`, `test_no_secrets_committed` |
| T16 | `security/signing.py`, `core/policy.py` | `test_policy_signature_detects_tamper`, `test_agent_rejects_tampered_and_older_policy`, `test_policy_with_tampered_signature_rejected` |
| T17 | `main.py`, `security/ratelimit.py`, `schemas/__init__.py`, `routers/device.py` (`device_ws`) | `test_rate_limiter_sliding_window`, `test_ws_requires_auth_message_type` |
| T18 | `services/audit.py`, `services/wipe_service.py`, `routers/parent.py` (`list_audit`) | `test_audit_has_no_update_or_delete_api`, `test_policy_change_audited_with_old_new_and_friendly_text`, `test_wipe_keeps_audit_and_clears_unsent_child_text` |
| T19 | `routers/device.py` (`child_login_code`), `routers/child.py` (`child_login`), `runtime.py` (`child_web_url`) | `test_child_view_reads_only_own_data` |
| T20 | `runtime.py` (`expired_limited`, `expired_fail_open`, `_check_expiry`), `dns/matcher.py` | `test_p5_fail_closed_limited_keeps_rules_but_opens_education`, `test_p5_fail_open_disables_all_enforcement` |
| T21 | `dns/http_proxy.py` | `test_connect_blocks_by_host_and_tunnels_without_decrypting`, `test_http_path_filter_and_forward`, `test_default_off` |
=======
| Mã | Yêu cầu | Hiện thực trong OGK | Bằng chứng | Trạng thái |
| --- | --- | --- | --- | --- |
| V6.2.1, V6.2.2 | Dùng thuật toán chuẩn và thất bại an toàn | AES-256-GCM (sai tag ném `InvalidTag`), Ed25519, SHA-256, Argon2id từ thư viện `cryptography` và `passlib` | `security/crypto.py`, `security/signing.py`; `test_aes_gcm_roundtrip_and_tamper`, `test_policy_signature_detects_tamper` | Đạt |
| V6.3.1 | Dùng bộ sinh số ngẫu nhiên mật mã (CSPRNG) | Module `secrets` cho token và mã; `os.urandom(12)` cho nonce | `security/crypto.py::new_token`, `services/device_service.py::new_pairing_code` | Đạt |
| V6.4.1, V6.4.2 | Quản lý bí mật, không ghi cứng khóa trong mã | `OGK_DATA_KEY` đọc từ môi trường hoặc `.env` (trong `.gitignore`); agent dùng DPAPI; khóa ký Ed25519 lưu PEM chưa mã hóa và chưa xoay vòng | `config.py::get_settings`, `security/signing.py::PolicySigner`; `test_no_secrets_committed` | Một phần |
>>>>>>> Stashed changes

Bằng chứng cho checklist ASVS ở mục 3:

<<<<<<< Updated upstream
| Mục | Code | Test |
| --- | --- | --- |
| V2.1.1 | `security/passwords.py` (`validate_password_policy`) | |
| V2.1.7 | chưa làm nên không có | |
| V2.2.1 | `routers/auth.py` (`login`), `security/ratelimit.py` | `test_lockout_after_5_failures`, `test_rate_limiter_sliding_window` |
| V2.4.1 | `security/passwords.py` | `test_argon2id_hash_and_verify` |
| V2.8.1, V2.8.4 | `routers/auth.py` (`login`, `totp_enable`) | `test_totp_login_flow` |
| V3.2.1, V3.2.2 | `security/sessions.py` (`create_session`) | |
| V3.3.1 | `security/sessions.py` (`revoke_session`) | `test_logout_revokes_server_session` |
| V3.3.2 | `config.py` (`session_hours`), `routers/child.py` (`child_login`), `routers/parent.py` (`delete_child`) | |
| V3.4.1 đến V3.4.3 | `security/sessions.py` | `test_session_cookie_flags`, `test_child_page_in_same_browser_does_not_log_parent_out` |
| V4.1.3, V4.2.1 | `security/deps.py`, `routers/parent.py` (`admin_overview`) | `test_parent_b_cannot_access_parent_a`, `test_child_view_reads_only_own_data`, `test_admin_role_overview_without_personal_data` |
| V4.2.2, V13.2.3 | `main.py` (`security_middleware`, `CSRF_EXEMPT`) | `test_csrf_required_for_writes` |
| V5.1.3, V5.1.4 | `schemas/__init__.py`, `services/event_service.py` (`subject_is_safe`) | `test_event_ingest_idempotent_and_rejects_urls` |
| V5.3.3, V5.3.4 | `main.py` (`_mount_dashboard`, `CSP`) | `test_security_headers` |
| V6.2.1, V6.2.2 | `security/crypto.py`, `security/signing.py` | `test_aes_gcm_roundtrip_and_tamper`, `test_policy_signature_detects_tamper` |
| V6.3.1 | `security/crypto.py` (`new_token`), `services/device_service.py` (`new_pairing_code`) | |
| V6.4.1, V6.4.2 | `config.py` (`get_settings`), `security/signing.py`, `tools/gen_env.py` | `test_no_secrets_committed` |
| V7.1.1 | `runtime.py` (`child_web_url`), `sync/api_client.py` | |
| V7.2.1, V7.2.2 | `services/audit.py`, `routers/auth.py` | `test_policy_change_audited_with_old_new_and_friendly_text` |
| V7.3.3 | `routers/parent.py` (`list_audit`), `services/wipe_service.py` | `test_audit_has_no_update_or_delete_api`, `test_wipe_keeps_audit_and_clears_unsent_child_text` |
| V8.1 | `storage/secrets.py`, `install_agent_service.bat`, `ipc/local_api.py`, `core/policy.py` (`fallback_paired_policy`) | `test_tray_token_in_separate_ipc_folder`, `test_tampered_cache_falls_back_to_conservative_policy` |
| V8.2.1 | `main.py` (`security_middleware`) | |
| V8.3.1 | `runtime.py` (`child_web_url`) | |
| V8.3.2, V8.3.8 | `services/wipe_service.py`, `routers/parent.py` (`delete_child`), `jobs/retention.py`, `services/report_export.py` | `test_6_wipe_server_and_agent`, `test_delete_child_profile_requires_name_and_password`, `test_retention_purges_older_than_90_days`, `test_reports_shared_csv_pdf` |
| V9.1.1 | `main.py` (`run`), `sync/pinning.py` | |
| V9.1.2, V9.1.3 | `sync/pinning.py` (`make_ssl_context`), `main.py` (`run`) | |
| V9.2.1, V9.2.4 | `tools/gen_certs.py`, `sync/pinning.py` | `test_7_agent_rejects_mismatched_pin` |
| V13.1.3, V13.2.1 | `server/app/routers/` | |
| V13.1 | `main.py`, `schemas/__init__.py`, `routers/device.py` (`device_ws`) | `test_ws_requires_auth_message_type` |
| V14.1 | `install_agent_service.bat`, `runtime.py` (`start_services`) | |
| V14.2.1 | `server/requirements.txt`, `agent/requirements.txt`, `dashboard/package-lock.json` | |
| V14.3.2 | `main.py` (`create_app`) | |
| V14.4.3 đến V14.4.7 | `main.py` (`security_middleware`) | `test_security_headers` |
=======
| Mã | Yêu cầu | Hiện thực trong OGK | Bằng chứng | Trạng thái |
| --- | --- | --- | --- | --- |
| V7.1.1 | Không ghi mật khẩu hay token vào log | Token truyền qua header hoặc thân yêu cầu; mã mở trang của trẻ đặt sau dấu `#`; agent không ghi token ra log | `runtime.py::child_web_url`, `sync/api_client.py` | Đạt |
| V7.2.1, V7.2.2 | Ghi nhật ký sự kiện xác thực và thay đổi quyền/luật | Ghi `login.success`, `login.failed`, `login.locked`, `consent.given`, `incident.uninstall_denied` cùng mọi thay đổi chính sách (giá trị cũ, mới, IP) | `services/audit.py::record`, `routers/auth.py`; `test_policy_change_audited_with_old_new_and_friendly_text` | Đạt |
| V7.3.3 | Bảo vệ toàn vẹn nhật ký | Chỉ hỗ trợ ghi thêm, không xóa khi chạy `wipe`; chưa có chuỗi băm chống sửa tệp SQLite, xóa hồ sơ trẻ xóa cascade nhật ký của trẻ đó | `routers/parent.py::list_audit`, `services/wipe_service.py`; `test_audit_has_no_update_or_delete_api`, `test_wipe_keeps_audit_and_clears_unsent_child_text` | Một phần |

### 3.7. Bảo vệ dữ liệu (V8)

| Mã | Yêu cầu | Hiện thực trong OGK | Bằng chứng | Trạng thái |
| --- | --- | --- | --- | --- |
| V8.1 (máy khách) | Bảo vệ dữ liệu lưu trên máy khách | DPAPI cho `token.bin`; ACL `C:\ProgramData\OGK` chỉ cấp SYSTEM và Administrators (riêng `ipc\tray_token` cho Users đọc); cache chính sách hỏng áp luật dự phòng thận trọng | `storage/secrets.py`, `install_agent_service.bat`, `ipc/local_api.py`, `core/policy.py::fallback_paired_policy`; `test_tray_token_in_separate_ipc_folder`, `test_tampered_cache_falls_back_to_conservative_policy`, `m3_vuot_rao.md` | Đạt |
| V8.2.1 | Chống lưu đệm dữ liệu nhạy cảm | Gửi header `Cache-Control: no-store` cho mọi đường dẫn `/api/v1` | `main.py::security_middleware` | Đạt |
| V8.3.1 | Không đặt dữ liệu nhạy cảm trong URL | Token nằm ở header; mã đăng nhập trẻ nằm sau `#`; không đưa thông tin cá nhân vào query | `runtime.py::child_web_url` | Đạt |
| V8.3.2, V8.3.8 | Cho phép xuất, xóa dữ liệu và tự xóa theo hạn | Xuất CSV/PDF, xóa toàn bộ hai phía, xóa hẳn hồ sơ trẻ, tự xóa sau 90 ngày; chưa có chức năng xóa tài khoản phụ huynh | `services/wipe_service.py`, `routers/parent.py::delete_child`, `jobs/retention.py`, `services/report_export.py`; `test_6_wipe_server_and_agent`, `test_delete_child_profile_requires_name_and_password`, `test_retention_purges_older_than_90_days`, `test_reports_shared_csv_pdf` | Một phần |

### 3.8. Truyền thông (V9)

| Mã | Yêu cầu | Hiện thực trong OGK | Bằng chứng | Trạng thái |
| --- | --- | --- | --- | --- |
| V9.1.1 | Mã hóa toàn bộ kết nối bằng TLS | Dashboard, API và WebSocket chỉ chạy HTTPS/WSS tại `https://localhost:8443` | `main.py::run`, `sync/pinning.py` | Đạt |
| V9.1.2, V9.1.3 | Chỉ dùng TLS 1.2 trở lên với bộ mã mạnh | Agent ép `TLSv1_2` trở lên; kiểm tra ngày 23/12/2026 trên cổng 8443 với 155 bộ mã cho thấy máy chủ từ chối TLS 1.0/1.1, hỗ trợ TLS 1.3 và 5 bộ mã ECDHE ở TLS 1.2 (3 AEAD, 2 CBC SHA-2) | `sync/pinning.py::make_ssl_context`, `main.py::run` | Đạt |
| V9.2.1, V9.2.4 | Chứng chỉ tin cậy và xác minh phía máy khách | Agent ghim SPKI trước khi gửi dữ liệu; dashboard dùng CA tự ký phòng lab | `tools/gen_certs.py`, `sync/pinning.py`; `test_7_agent_rejects_mismatched_pin` | Một phần (phía trình duyệt) |

### 3.9. API (V13)

| Mã | Yêu cầu | Hiện thực trong OGK | Bằng chứng | Trạng thái |
| --- | --- | --- | --- | --- |
| V13.1.3, V13.2.1 | Không lộ dữ liệu nhạy cảm trên URL, giới hạn phương thức HTTP | Khai báo phương thức cụ thể cho từng route, lọc quyền sở hữu ID, xuất OpenAPI tại `/api/v1/docs` | `server/app/routers/*.py` | Đạt |
| V13.1 (bổ sung) | Giới hạn kích thước, tần suất, phân trang và xác thực kênh dài hạn | Thân yêu cầu tối đa 1 MB (theo `Content-Length`), giới hạn tần suất theo IP, phân trang 100 dòng; WebSocket bắt buộc `type=auth`, kiểm lại mỗi 30 giây nhàn rỗi và đóng 4401 khi bị thu hồi; WebSocket chưa giới hạn tần suất | `main.py`, `schemas/__init__.py`, `routers/device.py::device_ws`; `test_ws_requires_auth_message_type` | Một phần |

### 3.10. Cấu hình (V14)

| Mã | Yêu cầu | Hiện thực trong OGK | Bằng chứng | Trạng thái |
| --- | --- | --- | --- | --- |
| V14.1 (F5.7) | Cấu hình đặc quyền cục bộ an toàn | Thiết lập `icacls` trong `install_agent_service.bat`; agent cảnh báo và ghi `admin_user_warning` nếu tài khoản chạy thuộc nhóm Administrators | `runtime.py::start_services`, `m3_vuot_rao.md` | Đạt |
| V14.2.1 | Ghim phiên bản thư viện phụ thuộc | `server/requirements.txt` và `agent/requirements.txt` dùng `==`; dashboard có `package-lock.json` | Các tệp phụ thuộc nêu trên | Đạt |
| V14.3.2 | Tắt debug và hạn chế thông tin lỗi thừa | Không bật debug, lỗi trả thông báo tiếng Việt chung; OpenAPI/Swagger UI mở sẵn để tra cứu khi kiểm thử | `main.py::create_app` | Một phần |
| V14.4.3–V14.4.7 | Các header bảo mật HTTP | Đủ CSP (`default-src 'self'`, `frame-ancestors 'none'`), `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `Permissions-Policy` và `HSTS max-age=31536000` (không preload do dùng localhost và CA tự ký) | `main.py::security_middleware`; `test_security_headers` | Một phần (HSTS không preload) |

## 4. Tổng hợp rủi ro còn lại cần ưu tiên xử lý

Các đề xuất dưới đây là hướng cải tiến cho các phiên bản tiếp theo và chưa được triển khai trong mã hiện tại.

| Mức ưu tiên | Rủi ro còn lại | Liên quan | Hướng xử lý đề xuất |
| --- | --- | --- | --- |
| Cao | DPAPI phạm vi máy chủ yếu phụ thuộc vào ACL thư mục; nếu trẻ có quyền Admin thì lớp bảo vệ mất tác dụng | T07, T08 | Duy trì tài khoản chuẩn cho trẻ; chuyển DPAPI sang phạm vi tài khoản SYSTEM |
| Trung bình | Bộ đệm chính sách hỏng khi ngoại tuyến khiến agent áp mức mặc định thay vì luật riêng của phụ huynh | T05 | Lưu thêm một bản sao chính sách hợp lệ gần nhất để khôi phục |
| Trung bình | Tiến trình của trẻ có thể giả nhịp "biểu tượng đang hiện" qua API cục bộ | T09, T13 | Ký nhịp bằng khóa chia sẻ riêng hoặc để dịch vụ kiểm trực tiếp tiến trình Tray theo PID và đường dẫn |
| Trung bình | Bộ giới hạn tần suất nằm trong RAM, giới hạn kích thước dựa vào `Content-Length`, WebSocket chưa giới hạn tần suất | T17 | Đưa giới hạn ra tầng Uvicorn hoặc reverse proxy và đếm byte thực tế khi đọc thân yêu cầu |
| Trung bình | Khóa ký Ed25519 lưu PEM không mã hóa và chưa có quy trình xoay vòng | T16 | Bảo vệ khóa bằng DPAPI hoặc biến môi trường; hỗ trợ hai khóa công khai song song khi xoay vòng |
| Thấp | Có thể dò email qua `/auth/register`; cơ chế khóa tài khoản dễ bị lợi dụng gây DoS | T11 | Trả thông báo chung khi đăng ký; khóa tạm theo cặp tài khoản và IP |
| Thấp | Phiên đăng nhập chưa có thời hạn nhàn rỗi | T10 | Thêm thời hạn nhàn rỗi 30 đến 60 phút |
| Thấp | Bản băm gỡ cài đặt ngoại tuyến không cập nhật khi đổi mật khẩu; mã TOTP dùng lại được trong cửa sổ hiệu lực | T07, T11 | Gửi bản băm mới khi phụ huynh đổi mật khẩu; lưu bước thời gian TOTP đã dùng |

## 5. Ghi chú về bộ kiểm thử trích dẫn

Toàn bộ bài kiểm thử nêu trên nằm trong `tests/unit/` và `tests/integration/`, chạy bằng `run_tests.bat` (hoặc `.venv\Scripts\python -m pytest`) mà không cần Internet hay quyền Administrator. Kết quả chạy thật và ảnh chụp cửa sổ kiểm thử được lưu trong `tests/results/` (`run_tests_window.png`). Các phép thử yêu cầu quyền Admin chỉ thực hiện trên máy ảo của nhóm, không thử nghiệm trên trẻ em thật hay thiết bị của người khác (C4).
>>>>>>> Stashed changes
>>>>>>> Stashed changes
