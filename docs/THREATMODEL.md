# Mô hình mối đe dọa của OGK

Tài liệu phân tích các mối đe dọa đối với OGK theo mô hình STRIDE và đánh giá mức độ đáp ứng OWASP ASVS 4.0, theo yêu cầu F5. Phạm vi gồm máy chủ, agent trên máy của trẻ, dashboard và kênh truyền giữa các thành phần.

Hai kịch bản bắt buộc của đề được trình bày riêng: "chính trẻ là người tấn công" tại mục 3 và "sản phẩm bị lạm dụng để theo dõi người lớn" tại mục 4.

## 1. Bối cảnh

### 1.1. Luồng dữ liệu và ranh giới tin cậy

| Luồng | Kênh truyền | Xác thực |
| --- | --- | --- |
| Dashboard của phụ huynh đến máy chủ | HTTPS, cổng 8443 | Cookie phiên 12 giờ và token CSRF |
| Trang của trẻ đến máy chủ | HTTPS, cổng 8443 | Phiên `child-view` riêng, 2 giờ, chỉ đọc |
| Agent đến máy chủ | HTTPS và WebSocket (WSS) | Ghim khóa công khai của máy chủ (SPKI), sau đó gửi Bearer token |
| Giao diện khay (Tray) đến agent | HTTP tại `127.0.0.1:47913` | Token cục bộ, sinh lại mỗi lần agent khởi động |

Ranh giới quan trọng nhất nằm trên máy của trẻ: agent chạy bằng tài khoản LocalSystem, còn Tray chạy bằng quyền của trẻ. Vì vậy agent không tin dữ liệu do Tray gửi lên ngoài các quyền mà trẻ được phép có.

### 1.2. Tài sản cần bảo vệ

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

## 3. Kịch bản 1: chính trẻ là người tấn công

Giả định trẻ dùng tài khoản Windows chuẩn. Các phép thử dưới đây thực hiện trên máy ảo ngày 23/12/2026, riêng T02 ngày 25/12/2026; không thử nghiệm trên trẻ em. Kết quả gốc nằm trong `tests/results/m3_vuot_rao.md` và `tests/results/m5_m6_may_ao.md`.

### T01. Chỉnh đồng hồ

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

Người có quyền Admin cài OGK lên máy của vợ hoặc chồng, người yêu hay nhân viên mà không có sự đồng ý.

Biện pháp hạn chế:

- Không có chế độ ẩn: biểu tượng luôn hiển thị và có thông báo mỗi lần khởi động. Không hiển thị được biểu tượng thì agent ngừng thu thập và tự dừng sau 60 giây (kết quả thử: 63 giây).
- Công khai: dịch vụ có tên và mô tả rõ ràng, tiến trình không bị giấu, Task Manager không bị chặn.
- Tối thiểu dữ liệu: không thu tin nhắn, URL, tiêu đề cửa sổ, phím gõ và ảnh màn hình.
- Ghi nhận trách nhiệm: người cài phải xác nhận là cha mẹ hoặc người giám hộ; hệ thống lưu người đồng ý, thời điểm, địa chỉ IP và phiên bản văn bản.
- Phạm vi sử dụng hợp pháp được nêu trong văn bản đồng ý và `PRIVACY.md`.

Rủi ro còn lại: người có quyền Admin có thể sửa mã nguồn để bỏ bước kiểm tra biểu tượng, giả tín hiệu biểu tượng hoặc khai sai khi đồng ý, vì OGK không xác minh được quan hệ gia đình. Windows 11 có thể đưa biểu tượng vào phần ẩn của khay. Trong trường hợp xấu nhất, dữ liệu bị lộ gồm tên ứng dụng, tên miền và thời lượng.

## 5. Các mối đe dọa khác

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

## 6. Checklist OWASP ASVS 4.0

Nhóm chọn các mục mức 1 và 2 liên quan đến OGK. Kết quả: 20 mục đạt, 11 mục đạt một phần, 1 mục chưa thực hiện.

| Mục | Yêu cầu | Hiện trạng | Kết quả |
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

## 7. Hướng khắc phục

Các hạng mục dưới đây chưa được thực hiện.

| Ưu tiên | Vấn đề | Hướng khắc phục | Liên quan |
| --- | --- | --- | --- |
| Cao | Bảo vệ token phụ thuộc vào ACL | Duy trì tài khoản chuẩn cho trẻ; chuyển DPAPI sang tài khoản SYSTEM | T07, T08 |
| Trung bình | Luật dự phòng khác luật của gia đình | Lưu thêm một bản chính sách hợp lệ gần nhất | T05 |
| Trung bình | Có thể giả tín hiệu biểu tượng | Agent tự kiểm tra tiến trình Tray hoặc yêu cầu tín hiệu có chữ ký | T09, T13 |
| Trung bình | Bộ đếm tần suất nằm trong RAM | Giới hạn tại reverse proxy, bổ sung giới hạn cho WebSocket | T17 |
| Trung bình | Khóa ký chưa mã hóa, chưa thay được | Mã hóa khóa, cho agent nhận hai khóa công khai để chuyển đổi | T16 |
| Thấp | Dò được email, cố ý khóa được tài khoản | Trả thông báo chung, khóa theo cặp tài khoản và IP | T11 |
| Thấp | Phiên không hết hạn khi không hoạt động | Thêm thời hạn 30 đến 60 phút | T10 |
| Thấp | Bản băm gỡ cài đặt không cập nhật, mã TOTP dùng lại được | Gửi bản băm mới xuống agent, ghi nhớ mã đã dùng | T07, T11 |

## 8. Mã nguồn và bài kiểm thử tiêu biểu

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
