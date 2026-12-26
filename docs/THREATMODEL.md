# Mô hình mối đe dọa của OGK

OGK chạy với quyền cao trên máy của trẻ và giữ dữ liệu sử dụng máy của các em, nên nhóm phải trả lời hai câu hỏi: ai có thể phá nó, và ai có thể lợi dụng nó để làm việc xấu. Tài liệu này liệt kê 21 mối đe dọa theo STRIDE, cách OGK xử lý từng cái và những chỗ nhóm biết là chưa xử lý được. Phần cuối là checklist OWASP ASVS.

Đề yêu cầu hai kịch bản bắt buộc. "Chính trẻ là người tấn công" nằm ở mục 2.1, "sản phẩm bị lạm dụng để theo dõi người lớn" nằm ở mục 2.2.

Để phần chính dễ đọc, tên file code và tên test được gom vào bảng tra cứu ở mục 5.

## 1. Bối cảnh

### 1.1. Các phần của hệ thống nói chuyện với nhau thế nào

Bố mẹ mở dashboard bằng trình duyệt, kết nối HTTPS tới máy chủ ở cổng 8443, đăng nhập bằng cookie phiên và có token CSRF. Trang của trẻ cũng đi qua HTTPS nhưng dùng một phiên riêng tên `child-view`, hết hạn sau 2 giờ.

Trên máy của trẻ, agent chạy dưới tài khoản LocalSystem. Nó nối về máy chủ qua HTTPS và WSS, kiểm tra khóa công khai của máy chủ (ghim SPKI) rồi mới gửi Bearer token. Biểu tượng OGK dưới khay (gọi tắt là Tray) là một tiến trình khác, chạy bằng quyền của trẻ. Tray hỏi agent qua `127.0.0.1:47913` với một token được sinh lại mỗi lần agent khởi động.

Máy chủ lưu `ogk.db`, file `.env` chứa `OGK_DATA_KEY` và khóa ký `policy_signing_key.pem`. Máy của trẻ lưu `agent.db` và `token.bin`, trong đó `token.bin` được mã hóa bằng DPAPI.

### 1.2. Những thứ cần bảo vệ

| Mã | Tài sản | Nếu mất thì sao |
| --- | --- | --- |
| A1 | Dữ liệu sử dụng của trẻ (`events`, `daily_usage`, `child_requests`, `tasks`) | Lộ đời tư của trẻ |
| A2 | Tài khoản và phiên của bố mẹ (`parents`, `sessions`) | Người khác đổi được luật, xem được báo cáo |
| A3 | Chính sách (`policies`, `kv.policy_envelope`) | Luật bị sửa thì OGK coi như vô dụng |
| A4 | Bộ đếm giờ và trạng thái khóa (`usage`, `kv.enforcer`, `kv.last_trusted_ts`) | Hạn mức và lịch không còn đúng |
| A5 | Token của thiết bị (access, refresh, `token.bin`) | Người khác giả làm máy của trẻ |
| A6 | Khóa trên máy chủ (`OGK_DATA_KEY`, `policy_signing_key.pem`, khóa TLS) | Giải mã được dữ liệu, ký được chính sách giả |
| A7 | Sự minh bạch: biểu tượng, thông báo, nhật ký | OGK thành phần mềm theo dõi lén |
| A8 | Máy chủ và kênh lệnh khẩn còn hoạt động | Lệnh khóa không tới trong 5 giây |

### 1.3. Ai có thể tấn công

- Trẻ, dùng tài khoản Windows chuẩn và khá rành máy tính. Đây là đối thủ chính của OGK.
- Một người lớn muốn theo dõi người lớn khác và có quyền Admin trên máy của họ.
- Người ở cùng mạng LAN hoặc Wi-Fi.
- Một phụ huynh khác có tài khoản trên cùng máy chủ.
- Người lấy được file cơ sở dữ liệu hoặc bản sao lưu.
- Một chương trình khác đang chạy trên máy của trẻ.

## 2. Các mối đe dọa

Cột STRIDE dùng chữ cái đầu: S giả mạo, T sửa đổi, R chối bỏ, I lộ thông tin, D từ chối dịch vụ, E nâng quyền.

| Mã | STRIDE | Chuyện gì xảy ra | Ai làm | Nhắm vào | OGK chống bằng | Còn hở ở đâu |
| --- | --- | --- | --- | --- | --- | --- |
| T01 | T | Chỉnh đồng hồ Windows | Trẻ | A4 | Giờ tin cậy lấy từ máy chủ | Mất mạng thì chỉnh tới vẫn được |
| T02 | S | Đổi tên file game | Trẻ | A3, A4 | So mã SHA-256 của file | Luật chỉ ghi tên thì vẫn lách được |
| T03 | T, E | Vượt bộ lọc web | Trẻ | A3 | Tường lửa, chặn DoH và DoT | VPN, IP trực tiếp, Wi-Fi khác |
| T04 | D | Tắt agent hoặc Tray | Trẻ | A4, A7 | Dịch vụ hệ thống, tự chạy lại | Hở khoảng 1 phút khi agent tự dừng |
| T05 | T | Sửa chính sách lưu trên máy | Trẻ | A3 | ACL và chữ ký Ed25519 | Luật dự phòng không giống luật của nhà |
| T06 | T | Đưa lại chính sách cũ | Trẻ | A3 | Từ chối phiên bản cũ hơn | Xóa được `agent.db` thì mất mốc so sánh |
| T07 | S, E | Dò mật khẩu gỡ cài đặt | Trẻ | A2, A7 | Cần Admin, giới hạn số lần thử | Bộ đếm mất khi máy chủ khởi động lại |
| T08 | I, S | Đọc `token.bin` | Trẻ | A5, A1 | ACL và DPAPI | ACL sai là mất tác dụng |
| T09 | S, E | Gọi API cục bộ thay Tray | Trẻ, chương trình khác | A4, A7 | Token riêng, chỉ có quyền của trẻ | Chương trình của trẻ đọc được token |
| T10 | S | Cướp phiên của bố mẹ, CSRF | Kẻ tấn công web | A2 | Cookie an toàn, token CSRF, CSP | Phiên chưa tự hết hạn khi để không |
| T11 | S, D | Dò mật khẩu đăng nhập | Người trong mạng | A2, A8 | Argon2id, khóa tạm, TOTP | Cố tình làm tài khoản bị khóa tạm |
| T12 | I, E | Xem dữ liệu nhà khác (IDOR) | Phụ huynh khác, trẻ | A1, A3 | Lọc chủ sở hữu trong truy vấn | API mới phải tự nhớ làm theo |
| T13 | I, E | Cài OGK để theo dõi người lớn | Người lớn | A1, A7 | Không có chế độ ẩn, thu rất ít dữ liệu | Có quyền Admin thì sửa được code |
| T14 | T, I | Chen giữa agent và máy chủ | Người trong mạng, trẻ | A3, A5 | TLS 1.2 trở lên, ghim khóa | Đổi chứng chỉ phải cấu hình lại |
| T15 | I | Lộ cơ sở dữ liệu | Người lấy được file | A1, A2, A5 | AES-256-GCM, khóa để ngoài | Tên app, tên miền, nhật ký không mã hóa |
| T16 | T, S | Làm giả chính sách | Trẻ, người trong mạng | A3 | Chữ ký Ed25519 | Chiếm được máy chủ là ký được |
| T17 | D | Làm ngập API | Người trong mạng, máy bị chiếm | A8 | Giới hạn tần suất và kích thước | Bộ đếm nằm trong RAM |
| T18 | R | Chối việc mình đã làm | Bố mẹ, trẻ | A7 | Nhật ký chỉ thêm, không sửa | Người giữ máy chủ sửa được file |
| T19 | I | Lộ trang của trẻ | Người dùng chung máy | A1 | Mã 2 phút, dùng một lần | Phiên còn trong trình duyệt chung |
| T20 | T, D | Rút mạng thật lâu | Trẻ | A3, A4 | Vẫn áp luật đã lưu | Bố mẹ chọn `fail_open` thì hở |
| T21 | I, E | Lợi dụng proxy HTTP để đọc nội dung | Bố mẹ, chương trình khác | A1 | Mặc định tắt, không giải mã TLS | HTTP thường thì proxy thấy đường dẫn |

### 2.1. Khi chính trẻ là người tấn công

#### T01. Chỉnh đồng hồ

Trẻ có thể lùi giờ Windows để được tính lại hạn mức, hoặc chỉnh sang khung giờ được phép chơi.

OGK không tin giờ Windows. Agent tự giữ một "giờ tin cậy", lấy mốc từ máy chủ ở mỗi heartbeat rồi cộng thêm thời gian trôi qua theo `time.monotonic()`. Mốc này không bao giờ nhỏ hơn mốc đã lưu trước đó, nên lùi giờ không có tác dụng. Nếu giờ Windows lệch quá 120 giây, agent ghi sự cố `clock_tamper` vào nhật ký và vẫn tính theo giờ tin cậy.

Nhóm đã thử trên máy ảo ngày 23/12/2026. Tài khoản của trẻ không có quyền đổi giờ. Dùng quyền Admin lùi 3 giờ thì thời gian còn lại không tăng, và nhật ký có dòng `incident.clock_tamper`.

Chỗ hở là lúc mất mạng: agent chấp nhận giờ nhảy tới, vì máy vừa ngủ dậy cũng cho kết quả y như vậy và nhóm không muốn khóa nhầm. Trẻ nào có quyền đổi giờ và rút mạng thì có thể nhảy sang ngày mai để lấy hạn mức mới, dù sự cố vẫn bị ghi lại.

#### T02. Đổi tên file game

Trẻ có thể đổi `game.exe` thành `notepad.exe`, hoặc thành một tên được bảo vệ như `python.exe`, để qua mặt danh sách ứng dụng.

Agent nhận diện file bằng mã SHA-256 của nội dung chứ không chỉ nhìn tên. Luật cho phép có kèm mã băm thì file phải khớp mã đó. Các tên hệ thống được bảo vệ cũng chỉ được bỏ qua khi file nằm đúng trong `System32`, `SysWOW64` hoặc `SystemApps`; nằm chỗ khác mà mã băm trùng luật chặn thì vẫn bị chặn.

Ngày 25/12/2026 nhóm chép Notepad thành `game.exe` trên máy ảo rồi chặn bằng SHA-256. Ứng dụng không mở được, cửa sổ giải thích hiện đúng tên `notepad.exe`. Lần đó nhóm chưa bấm giờ xem mất bao lâu.

Cách này không phải lúc nào cũng đủ. Luật chỉ ghi tên mà không có mã băm thì đổi tên là qua. Sửa vài byte trong file cũng làm mã băm khác đi. Còn game mới chưa có trong luật nào thì không bị chặn, chỉ bị trừ vào hạn mức chung.

#### T03. Vượt bộ lọc web

Có nhiều đường: đổi DNS của card mạng, bật DoH hoặc DoT, dùng VPN hay proxy, gõ thẳng địa chỉ IP, hoặc phát Wi-Fi từ điện thoại.

Tài khoản chuẩn không đổi được DNS. Tường lửa chặn cổng 53 tới các DNS công cộng hay dùng và chặn cổng 853 của DoT. Với DoH, OGK trả NXDOMAIN cho 16 máy chủ phổ biến và cho tên miền `use-application-dns.net` mà Firefox dùng để dò, đồng thời đặt chính sách tắt DoH trong trình duyệt. SafeSearch cũng được ép qua DNS.

Trang đang mở sẵn mà vừa bị chặn thì agent đóng luôn các kết nối TCP tới trang đó. Tường lửa chặn UDP 443 để trình duyệt không chuyển sang QUIC. Phần này chỉ có ở chế độ dịch vụ.

Kết quả thử ngày 23/12/2026 trên máy ảo: trẻ không đổi được DNS, DoH trong Edge và DoT đều bị chặn. Nhưng hỏi thẳng một DNS ít gặp, đi qua proxy bên ngoài, hoặc ép đúng IP bằng công cụ dòng lệnh thì vượt được. Nhóm chưa thử trên Chrome và Firefox thật.

Ngoài ra, lọc bằng DNS không với tới VPN, máy chủ DoH lạ, DNS của router và điểm phát Wi-Fi khác. Kết nối IPv6 đang mở cũng không ngắt được vì Windows không có hàm để làm việc đó. Mục M3 của báo cáo kỹ thuật mạng nói kỹ hơn về từng cách.

#### T04. Tắt agent hoặc Tray

Trẻ mở Task Manager hoặc gõ `taskkill` để tắt OGK.

Agent là dịch vụ chạy dưới LocalSystem nên tài khoản chuẩn không tắt được. Nếu nó chết vì lý do khác, Windows chạy lại sau 60 giây. Tray thì chạy bằng quyền của trẻ nên tắt được, nhưng agent sẽ mở lại sau 15 giây; đổi sang tài khoản khác thì Tray mở ngay cho tài khoản đó. Đang khóa máy mà màn khóa không hiện thì agent ngắt phiên Windows, lặp lại mỗi 5 giây, sau khi đã chờ 12 giây đầu cho Tray kịp mở. Bộ đếm giờ được lưu mỗi 10 giây. Mọi lần như vậy đều vào nhật ký của bố mẹ (`tray_missing`, `agent_self_stop`).

OGK không khóa Task Manager, vì đó là kiểu làm của mã độc và nằm trong danh mục cấm của đề.

Trên máy ảo, tài khoản của trẻ không dừng được dịch vụ, còn Tray mở lại sau 11 đến 14 giây. Nếu trẻ cứ tắt Tray liên tục thì agent tự dừng sau 63 giây rồi chạy lại sau 61 giây. Tự dừng là cố ý: không hiện được biểu tượng thì OGK không được phép chạy. Cái giá là khoảng 1 phút trống. Trong lúc đó web không vào được vì DNS vẫn trỏ về `127.0.0.1` mà không có ai trả lời, nhưng ứng dụng thì không bị chặn. Chế độ dev không có lớp bảo vệ này.

#### T05. Sửa chính sách lưu trên máy

Trẻ mở `agent.db`, sửa `kv.policy_envelope` cho luật dễ hơn.

Thư mục `C:\ProgramData\OGK` chỉ cho SYSTEM và Administrators đọc, ghi. Kể cả khi sửa được, chữ ký Ed25519 sẽ không còn khớp, và agent kiểm lại chữ ký mỗi lần khởi động. Gặp chữ ký sai, agent không thả lỏng mà chuyển sang luật dự phòng: 90 phút ngày thường, 150 phút cuối tuần, trò chơi 45 phút, chặn mạng xã hội và nhóm không phù hợp, bật SafeSearch, danh sách an toàn (NT6) luôn mở. Nó ghi sự cố `policy_rejected` và tải lại luật thật ở lần đồng bộ sau.

Trên máy ảo, trẻ mở `agent.db` và `token.bin` đều bị từ chối. Điểm yếu còn lại là luật dự phòng lấy theo mức chung cho trẻ 6 đến 11 tuổi, nên khi mất mạng nó có thể lỏng hoặc chặt hơn luật của gia đình. Chế độ dev thì không có ACL.

#### T06. Đưa lại chính sách cũ

Không cần làm giả, trẻ chỉ cần giữ một bản chính sách cũ có chữ ký thật nhưng ít luật hơn, rồi chép đè lên.

Agent từ chối bản có số phiên bản nhỏ hơn bản đang dùng (`old_version`), và từ chối luôn chính sách của trẻ khác (`wrong_child`). Heartbeat mỗi 60 giây cũng kéo bản mới nhất về. Chỉ khi xóa được cả `agent.db`, tức là đã có quyền ghi, thì số phiên bản mới về 0 và bản cũ mới được nhận, cho tới khi máy có mạng lại.

#### T07. Dò mật khẩu gỡ cài đặt

Muốn gỡ OGK phải có quyền Admin và mật khẩu của bố mẹ. Khi có mạng, máy chủ kiểm mật khẩu bằng Argon2id, cho thử 5 lần trong 5 phút trên mỗi IP, và mỗi lần sai đều ghi `incident.uninstall_denied`. Khi mất mạng, agent so với bản băm Argon2id (64 MiB, 3 vòng) trong `agent.db`, file mà tài khoản của trẻ không đọc được. Nhóm đã thử quyền đọc này trên máy ảo.

Còn ba điểm chưa ổn. Bộ đếm số lần thử nằm trong RAM nên máy chủ khởi động lại là mất. Bản băm trên máy không đổi theo khi bố mẹ đổi mật khẩu. Và nếu ACL bị chỉnh sai thì trẻ lấy được bản băm về dò từ từ.

#### T08. Đọc `token.bin`

Có token của thiết bị, trẻ có thể gửi heartbeat và sự kiện giả để dashboard hiện ít giờ hơn, hoặc đổi refresh token làm agent thật mất kết nối.

Tài khoản của trẻ không vào được `C:\ProgramData\OGK`, trừ thư mục con `ipc` chứa `tray_token`. Token được mã hóa DPAPI, refresh token hết hạn sau 90 ngày. Máy chủ lấy `device_id` và `child_id` từ token chứ không nghe agent tự khai, chỉ nhận 9 loại sự kiện và từ chối URL. Quan trọng hơn, có token cũng không nới được luật: chính sách phải có chữ ký, còn khóa máy và đếm giờ chạy ngay trên máy.

Lớp chặn thật sự ở đây là ACL. DPAPI đang dùng phạm vi cả máy với một chuỗi entropy cố định trong code, nên nếu ACL sai hoặc trẻ có quyền Admin thì DPAPI không giúp được gì. Trên máy ảo, trẻ đọc `token.bin` bị từ chối.

#### T09. Gọi API cục bộ thay cho Tray

API giữa agent và Tray nghe ở `127.0.0.1:47913`, nên chương trình khác trên máy cũng thử gọi được.

Muốn gọi phải có token. Token sinh lại mỗi lần agent khởi động, đặt trong `ipc/tray_token` và được so sánh theo kiểu thời gian không đổi. Nội dung gửi lên tối đa 16 KiB. API cũng chỉ làm được những gì trẻ được làm: xem trạng thái, xin thêm 15 hoặc 30 phút (bố mẹ vẫn phải duyệt), báo chặn nhầm, báo biểu tượng đang hiện, mở trang của em, và ghép đôi khi máy chưa ghép. Không có lệnh nào để cộng giờ, mở khóa hay tắt lọc. Xin giờ, báo chặn nhầm và ghép đôi bị giới hạn 10 lần trong 60 giây cho mỗi loại, quá thì trả 429. Thiếu hoặc sai token thì trả 401.

Vì Tray chạy bằng quyền của trẻ, mọi chương trình của trẻ đều đọc được token này. Chương trình đó có thể gửi yêu cầu thay trẻ trong giới hạn trên, hoặc giả báo "biểu tượng đang hiện" (liên quan tới T13). Xem trạng thái, báo biểu tượng và mở trang của em thì chưa bị giới hạn tần suất.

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

#### T12. Xem dữ liệu của nhà khác (IDOR)

Một phụ huynh sửa `child_id`, `device_id` hoặc `request_id` trên URL để xem hay đổi dữ liệu nhà khác, hoặc trẻ xem dữ liệu của anh chị em.

Mọi truy vấn đều lọc `parent_id` ngay trong câu truy vấn. ID không phải của mình thì nhận 404, nên cũng không biết nó có tồn tại hay không. Trang của trẻ lấy `child_id` từ phiên chứ không lấy từ URL. Điểm cần nhớ là API viết sau này phải tự làm theo mẫu đó, vì chưa có gì tự động kiểm cho mọi route.

#### T14. Chen giữa agent và máy chủ

Ví dụ dựng Wi-Fi giả, cài CA giả vào máy để đọc HTTPS, hoặc giả làm máy chủ để đẩy lệnh và lấy token.

Agent chỉ dùng TLS 1.2 trở lên. Ngay sau khi bắt tay, nó so SHA-256 khóa công khai của máy chủ với giá trị đã ghim, đúng mới gửi byte HTTP đầu tiên. WebSocket cũng kiểm như vậy rồi mới gửi token. Sai pin thì từ chối, và mã ghép đôi không bị mất. Giả sử kênh truyền vẫn bị chiếm thì chính sách giả cũng không có chữ ký đúng.

Khi không có `ca_file`, agent bỏ qua bước kiểm chuỗi chứng chỉ và tên máy, chỉ dựa vào pin; pin đúng thì vẫn an toàn tương đương. Đổi chứng chỉ máy chủ thì phải cấu hình lại pin trên từng máy. Phía dashboard yếu hơn: chứng chỉ do nhóm tự ký, và nếu bố mẹ quen tay bấm bỏ qua cảnh báo thì có thể bị chen giữa thật.

#### T15. Lộ cơ sở dữ liệu

Nếu ai đó lấy được `ogk.db` hoặc bản sao lưu, tên trẻ, ảnh đại diện, bí mật TOTP và fingerprint của thiết bị đã được mã hóa AES-256-GCM với nonce ngẫu nhiên 96 bit. Mã phiên, các token, mã ghép đôi và mã đăng nhập của trẻ chỉ lưu SHA-256. Mật khẩu và bản băm gỡ cài đặt dùng Argon2id. `OGK_DATA_KEY` lấy từ biến môi trường hoặc `.env`, không nằm trong code và đã có trong `.gitignore`.

Email của bố mẹ, tên ứng dụng, tên miền, lý do trong yêu cầu và nhật ký thì lưu dạng đọc được. Nếu cả máy chủ bị chiếm thì `.env` ở ngay đó, khóa cũng lộ. Nhóm chưa làm phần đổi khóa định kỳ.

#### T16. Làm giả chính sách

Kẻ tấn công tự viết một chính sách "không giới hạn" rồi tìm cách cho agent nhận.

Chính sách được ký Ed25519 trên JSON đã chuẩn hóa (khóa sắp thứ tự, không khoảng trắng). Agent chỉ giữ khóa công khai, nên lấy được khóa trên máy trẻ cũng không ký được. HMAC thì không được như vậy, vì hai bên giữ chung một khóa. Chữ ký sai thì agent giữ luật cũ và ghi sự cố.

Khóa riêng đang nằm ở `server/instance/policy_signing_key.pem` dưới dạng PEM không mã hóa. Ai chiếm được máy chủ là ký được, và nhóm chưa có cách đổi khóa ký.

#### T17. Làm ngập API

Kẻ tấn công gửi đăng nhập liên tục, gửi lô sự kiện khổng lồ hoặc mở thật nhiều WebSocket.

Mỗi IP được 600 yêu cầu một phút trên toàn hệ thống. `/auth`, `/enroll` và `/child/login` được 20 yêu cầu một phút, đếm riêng. Nội dung gửi lên tối đa 1 MB, mỗi lô tối đa 500 sự kiện và 50 sự cố, danh sách phân trang tối đa 100 dòng. ID lệnh xác nhận sai kiểu thì trả 422. Với WebSocket, tin đầu tiên phải là `type=auth` kèm token hợp lệ trong 10 giây. Sau đó cứ 30 giây im lặng là máy chủ kiểm lại token và thiết bị, hỏng thì đóng với mã 4401.

Các bộ đếm nằm trong RAM của từng tiến trình, khởi động lại là mất và không dùng chung được nếu chạy nhiều worker. Giới hạn 1 MB dựa vào `Content-Length` nên yêu cầu kiểu chunked không bị chặn sớm. WebSocket không đi qua bộ giới hạn, kết nối chưa đăng nhập vẫn giữ chỗ được tối đa 10 giây. Nhiều người sau cùng một NAT thì dùng chung hạn mức của một IP.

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

## 3. Checklist OWASP ASVS 4.0

Nhóm chọn các mục mức 1 và 2 có liên quan tới OGK. "Một phần" nghĩa là đã làm nhưng còn thiếu, lý do ghi ngay trong ô. File code và test của từng mục ở mục 5.

| Mục | Yêu cầu | OGK đang làm | Kết quả |
| --- | --- | --- | --- |
| **V2** | **Xác thực** | | |
| V2.1.1 | Mật khẩu đủ dài | Từ 10 đến 256 ký tự theo đề; ASVS muốn ít nhất 12 | Một phần |
| V2.1.7 | Kiểm mật khẩu đã lộ | Chưa làm. Nếu làm thì phải kiểm ngoại tuyến để không gửi dữ liệu ra ngoài | Chưa |
| V2.2.1 | Chống dò tự động | 20 yêu cầu/phút/IP với `/auth`, khóa 15 phút sau 5 lần sai, có ghi nhật ký. Bộ đếm nằm trong RAM và có thể bị lợi dụng để khóa người khác | Một phần |
| V2.4.1 | Băm mật khẩu chậm, có muối | Argon2id 64 MiB, t = 3, p = 4 | Đạt |
| V2.8.1, V2.8.4 | OTP theo thời gian, dùng một lần | TOTP, bí mật mã hóa AES-GCM. Chưa chặn dùng lại một mã khi mã còn hiệu lực (`valid_window=1`) | Một phần |
| **V3** | **Phiên** | | |
| V3.2.1, V3.2.2 | Phiên mới khi đăng nhập, đủ ngẫu nhiên | Mã 256 bit mới cho mỗi lần đăng nhập | Đạt |
| V3.3.1 | Đăng xuất hủy phiên | Hủy ở máy chủ, cookie cũ bị từ chối | Đạt |
| V3.3.2 | Phiên có hạn | 12 giờ cho bố mẹ, 2 giờ cho trẻ, thao tác nhạy cảm phải nhập lại mật khẩu. Chưa có hạn khi để không | Một phần |
| V3.4.1 đến V3.4.3 | Cookie an toàn | `HttpOnly; Secure; SameSite=Lax; Path=/` cho cả hai cookie | Đạt |
| **V4** | **Phân quyền** | | |
| V4.1.3, V4.2.1 | Quyền tối thiểu, chống IDOR | Ba vai trò `parent`, `child-view`, `admin`. Lọc chủ sở hữu trong truy vấn, ID lạ trả 404. `admin` chỉ xem được số đếm ở `/api/v1/admin/overview` | Đạt |
| V4.2.2, V13.2.3 | Chống CSRF | `X-CSRF-Token` cho mọi thao tác ghi. API thiết bị dùng Bearer nên được miễn | Đạt |
| **V5** | **Dữ liệu vào, ra** | | |
| V5.1.3, V5.1.4 | Kiểm dữ liệu vào | Pydantic `extra="forbid"`, giới hạn độ dài và khoảng giá trị, regex tên miền, 9 loại sự kiện, `subject` không nhận URL | Đạt |
| V5.3.3, V5.3.4 | Chống XSS và SQL injection | React tự thoát ký tự, CSP, SQLAlchemy ORM, chặn path traversal khi phục vụ file tĩnh. CSP còn mở `style-src 'unsafe-inline'` | Đạt |
| **V6** | **Mật mã** | | |
| V6.2.1, V6.2.2 | Thuật toán chuẩn, lỗi thì dừng | AES-256-GCM (sai tag là báo `InvalidTag`), Ed25519, SHA-256, Argon2id | Đạt |
| V6.3.1 | Số ngẫu nhiên an toàn | `secrets` cho token và mã, `os.urandom(12)` cho nonce | Đạt |
| V6.4.1, V6.4.2 | Giữ khóa ngoài code | `OGK_DATA_KEY` trong biến môi trường hoặc `.env`, agent dùng DPAPI. Khóa ký là PEM chưa mã hóa, chưa đổi khóa định kỳ | Một phần |
| **V7** | **Nhật ký** | | |
| V7.1.1 | Không ghi mật khẩu, token | Token chỉ ở header hoặc thân yêu cầu, mã của trẻ ở sau dấu `#`, agent không ghi token vào log | Đạt |
| V7.2.1, V7.2.2 | Ghi việc đăng nhập và phân quyền | `login.success`, `login.failed`, `login.locked`, `consent.given`, `incident.uninstall_denied` và mọi thay đổi chính sách | Đạt |
| V7.3.3 | Chống sửa nhật ký | Không có API sửa, xóa. Chưa có chuỗi băm, và xóa hồ sơ trẻ thì mất nhật ký của trẻ đó | Một phần |
| **V8** | **Dữ liệu cá nhân** | | |
| V8.1 | Bảo vệ dữ liệu trên máy trẻ | DPAPI, ACL chỉ cho SYSTEM và Administrators, riêng `ipc\tray_token` cho Users đọc. Chính sách hỏng thì dùng luật dự phòng. Đã thử trên máy ảo | Đạt |
| V8.2.1 | Không lưu cache dữ liệu nhạy cảm | `Cache-Control: no-store` cho mọi đường dẫn `/api/v1` | Đạt |
| V8.3.1 | Không để dữ liệu nhạy cảm trong URL | Không có thông tin cá nhân trong query | Đạt |
| V8.3.2, V8.3.8 | Xuất, xóa, tự hết hạn | Xuất CSV và PDF, xóa dữ liệu ở cả hai phía, xóa hồ sơ trẻ, tự xóa sau 90 ngày. Chưa xóa được tài khoản bố mẹ | Một phần |
| **V9** | **Đường truyền** | | |
| V9.1.1 | Luôn dùng TLS | Dashboard, API và WebSocket đều qua cổng 8443, kể cả khi demo | Đạt |
| V9.1.2, V9.1.3 | TLS 1.2 trở lên, bộ mã mạnh | Đo ngày 23/12/2026 với 155 bộ mã: máy chủ từ chối TLS 1.0 và 1.1, nhận TLS 1.3 và TLS 1.2 với năm bộ mã đều dùng ECDHE (ba bộ AEAD, hai bộ CBC với SHA-2). Đang dùng mặc định của Python và Uvicorn, chưa tự chọn bộ mã | Đạt |
| V9.2.1, V9.2.4 | Chứng chỉ tin cậy | Agent ghim SPKI. Dashboard dùng CA nhóm tự ký nên trình duyệt còn cảnh báo | Một phần |
| **V13** | **API** | | |
| V13.1.3, V13.2.1 | URL không lộ dữ liệu, giới hạn phương thức | Mỗi route khai báo rõ phương thức, ID trên URL luôn được kiểm chủ sở hữu | Đạt |
| V13.1 (thêm) | Giới hạn kích thước, tần suất, kênh lâu dài | 1 MB, giới hạn theo IP, tối đa 100 dòng mỗi trang, WebSocket phải đăng nhập và được kiểm lại mỗi 30 giây. WebSocket chưa giới hạn tần suất | Một phần |
| **V14** | **Cấu hình** | | |
| V14.1 (thêm, F5.7) | Tài khoản và thư mục đúng quyền | `icacls` khi cài. Trẻ mà là Admin thì ghi sự cố `admin_user_warning` | Đạt |
| V14.2.1 | Ghim phiên bản thư viện | `==` trong hai file `requirements.txt`, dashboard có `package-lock.json` | Đạt |
| V14.3.2 | Tắt debug, không lộ thông tin thừa | Không bật debug, lỗi chỉ báo câu chung. Trang `/api/v1/docs` để mở cho thầy và nhóm tra API | Một phần |
| V14.4.3 đến V14.4.7 | Header bảo mật | CSP, `nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `Permissions-Policy`, HSTS một năm. HSTS chưa có `includeSubDomains` và preload vì không hợp với `localhost` và CA tự ký | Một phần |

## 4. Việc nên làm tiếp

Nhóm xếp theo mức đáng lo. Đây là dự định, chưa có mục nào được làm.

| Ưu tiên | Vấn đề | Hướng làm | Mối đe dọa |
| --- | --- | --- | --- |
| Cao | DPAPI chỉ an toàn nhờ ACL, trẻ có Admin là hỏng | Luôn để trẻ dùng tài khoản chuẩn; xem xét DPAPI theo tài khoản SYSTEM | T07, T08 |
| Vừa | Chính sách hỏng lúc mất mạng thì phải dùng luật dự phòng | Giữ thêm một bản hợp lệ gần nhất | T05 |
| Vừa | Giả được tín hiệu "biểu tượng đang hiện" | Agent tự kiểm Tray bằng PID và đường dẫn file, hoặc cho Tray ký tín hiệu | T09, T13 |
| Vừa | Bộ giới hạn nằm trong RAM, WebSocket không bị giới hạn | Chặn ở Uvicorn hoặc reverse proxy, đếm byte thật khi đọc | T17 |
| Vừa | Khóa ký chưa mã hóa, chưa đổi được | Bảo vệ khóa bằng DPAPI hoặc biến môi trường, cho agent nhận hai khóa công khai để đổi dần | T16 |
| Thấp | Dò được email, cố ý khóa được tài khoản | Trả thông báo chung, khóa theo cặp tài khoản và IP | T11 |
| Thấp | Phiên không hết hạn khi để không | Thêm hạn 30 đến 60 phút | T10 |
| Thấp | Bản băm gỡ cài đặt không đổi theo mật khẩu, mã TOTP dùng lại được | Gửi bản băm mới qua lệnh, nhớ mã TOTP vừa dùng | T07, T11 |

## 5. Tra cứu code và test

Code của agent nằm trong `agent/ogk_agent/`, của máy chủ trong `server/app/`. Test nằm trong `tests/unit/` và `tests/integration/`, chạy hết bằng `run_tests.bat`, không cần Internet hay quyền Admin. Kết quả lần chạy thật ở `tests/results/run_tests_window.png`.

Các phép thử cần quyền Admin chỉ làm trên máy ảo, không thử trên trẻ em thật hay máy của người khác. Kết quả gốc ở `tests/results/m3_vuot_rao.md` (T03, T05, T07, T08) và `tests/results/m5_m6_may_ao.md` (T01, T04, T13).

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

Bằng chứng cho checklist ASVS ở mục 3:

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
