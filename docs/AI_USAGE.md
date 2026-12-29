# Nhật ký sử dụng công cụ AI

Tài liệu này khai báo việc sử dụng công cụ AI trong đồ án OGK theo ba nội dung yêu cầu: phần việc có sử dụng AI, công cụ được dùng và cách kiểm chứng kết quả.

## 1. Phần việc có sử dụng AI

Phần lớn mã nguồn, bài kiểm thử và bản nháp tài liệu của đồ án được tạo ra với sự hỗ trợ của công cụ AI, bao gồm cả bản nháp ban đầu của tài liệu này. Nhóm đảm nhận việc xác định yêu cầu, lựa chọn phương án thiết kế, dùng thử trực tiếp trên máy thật và máy ảo, phát hiện lỗi, rà soát tài liệu và quyết định phiên bản nộp cuối cùng.

### 1.1. Phân tích yêu cầu và thiết kế

Nhóm đưa bản mô tả yêu cầu và đề bài cho AI để lập danh mục yêu cầu theo mã số (F1 đến F5, P1 đến P5, M1 đến M6, NT1 đến NT6) và đối chiếu các yêu cầu này với từng mô-đun mã nguồn và bài kiểm thử.

Trong quá trình thiết kế, AI gợi ý phương án cho một số bài toán kỹ thuật chính như lọc web bằng DNS proxy cục bộ thay cho proxy HTTPS giải mã, ký chính sách bằng Ed25519 thay cho HMAC, và xử lý chính sách khi máy trẻ mất kết nối dài ngày. Nhóm đánh giá, lựa chọn và chốt phương án áp dụng; lập luận kỹ thuật được trình bày trong báo cáo đồ án.

### 1.2. Mã nguồn

<<<<<<< Updated upstream
AI viết phần lớn mã nguồn của cả ba thành phần:

- Máy chủ: API, đăng nhập, ghép đôi thiết bị, ký chính sách, mã hóa và báo cáo.
- Agent: đếm giờ, khóa máy, lọc DNS, chặn ứng dụng, dịch vụ Windows và giao diện trên máy của trẻ.
- Dashboard: giao diện cho phụ huynh và các trang minh bạch cho trẻ.

Các tệp cài đặt, khởi chạy và công cụ đo cũng do AI viết. Một số cải tiến giao diện, chức năng duyệt yêu cầu tại trang Tổng quan, lịch tuần, cơ chế kết nối lại và giới hạn tần suất gọi API cục bộ được nhóm thực hiện bằng công cụ AI thứ hai, trình bày tại mục 2.2.

Bảng phân loại tên miền `server/data/categories.csv` được AI lập theo hiểu biết của mô hình, không sao chép từ một danh sách có sẵn. Vì vậy bảng có thể thiếu hoặc chưa hợp với từng gia đình; phụ huynh chỉnh lại được trên dashboard.
=======
Ở phía máy chủ, AI viết các nhóm API, cơ chế đăng nhập và quản lý phiên, xác thực hai yếu tố, ghép đôi thiết bị, ký và phân phối chính sách, mã hóa cột nhạy cảm, tổng hợp số liệu, xuất báo cáo và tác vụ tự xóa dữ liệu quá hạn.

Ở phía agent, AI viết bộ đếm thời gian, cơ chế phát hiện chỉnh đồng hồ hệ thống, khóa máy, bộ lọc DNS, nhận diện và chặn ứng dụng, đồng bộ với máy chủ, dịch vụ Windows và giao diện Tray trên máy trẻ.

Ở phía dashboard, AI viết giao diện cho phụ huynh và các trang minh bạch của trẻ, gồm chế độ sáng, tối và bố cục điện thoại. Một số phần bổ sung về giao diện, duyệt yêu cầu trên trang Tổng quan, lịch tuần, kết nối lại WebSocket và giới hạn tần suất API cục bộ được thực hiện bằng công cụ AI thứ hai nêu ở mục 2.2.

Bảng phân loại tên miền `server/data/categories.csv` do AI tổng hợp thay vì sao chép từ danh sách thương mại có sẵn. Do đó bảng có thể thiếu một số tên miền hoặc chưa sát với nhu cầu từng gia đình, và phụ huynh có thể tự điều chỉnh trên dashboard. Các tệp cài đặt, chạy thử và kịch bản đo đạc cũng do AI hỗ trợ viết.
>>>>>>> Stashed changes

### 1.3. Kiểm thử và đo đạc

AI tạo 203 bài kiểm thử tự động gồm 126 kiểm thử đơn vị và 77 kiểm thử tích hợp, cùng các script đo độ trễ DNS, độ trễ áp dụng chính sách, tài nguyên tiêu thụ, khả năng phục hồi sau mất kết nối và kiểm thử vượt rào trên máy ảo.

Khi chạy thực nghiệm trên máy ảo, thành viên nhóm trực tiếp đăng nhập, cấp quyền quản trị để cài dịch vụ Windows, bắt gói tin và ghi nhận số liệu.

### 1.4. Tài liệu

<<<<<<< Updated upstream
AI viết bản nháp của báo cáo đồ án, báo cáo kỹ thuật mạng, chính sách quyền riêng tư, mô hình đe dọa, đặc tả giao thức và README, đồng thời vẽ các sơ đồ trong báo cáo. Nhóm rà soát các bản nháp này. Ở các bản sau, AI còn viết lại câu chữ của báo cáo kỹ thuật mạng và mô hình đe dọa, rồi rút gọn báo cáo đồ án và tài liệu này theo góp ý của nhóm. Bảng phân công và tỉ lệ đóng góp trong báo cáo do nhóm quyết định.
=======
AI soạn bản nháp cho báo cáo đồ án (bao gồm phần đặc tả giao thức), báo cáo kỹ thuật mạng, chính sách quyền riêng tư, mô hình mối đe dọa, README và mã vẽ sơ đồ. Nhóm rà soát, chỉnh sửa nội dung và tự quyết định bảng phân công, tỉ lệ đóng góp của từng thành viên.
>>>>>>> Stashed changes

## 2. Công cụ được sử dụng

### 2.1. Claude Code

<<<<<<< Updated upstream
Claude Code là công cụ hỗ trợ lập trình của Anthropic, được sử dụng với các mô hình Claude Opus 5.5, Claude Opus 5.6 và Claude Sonnet 5.6. Đây là công cụ chính của đồ án, dùng cho mã nguồn, bài kiểm thử, công cụ đo, tài liệu và rà soát lỗi.

Công cụ này đọc được mã nguồn của dự án, chỉnh sửa tệp và chạy lệnh trên máy phát triển. Nhờ đó, sau mỗi thay đổi, AI có thể tự chạy bộ kiểm thử và sửa tiếp nếu có lỗi. Nhóm giao việc bằng tiếng Việt, xem kết quả, sau đó yêu cầu chỉnh sửa hoặc chấp nhận.
=======
Claude Code của Anthropic được dùng với hai mô hình Claude Opus 5.5 và Claude Opus 5.6. Đây là công cụ chính cho phần mã nguồn, kiểm thử, công cụ đo, bản nháp tài liệu và rà soát lỗi. Công cụ có thể đọc mã, chỉnh sửa tệp và chạy lệnh kiểm thử trực tiếp trên máy phát triển theo yêu cầu tiếng Việt của nhóm.
>>>>>>> Stashed changes

### 2.2. Google Antigravity

Google Antigravity là môi trường lập trình của Google có tích hợp mô hình ngôn ngữ lớn, được nhóm sử dụng cho các hạng mục cải tiến giao diện và kết nối thời gian thực nêu ở mục 1.2, cũng như rà soát biên tập tài liệu.

### 2.3. Giới hạn áp dụng khi dùng AI

AI chạy lệnh trên máy phát triển dưới quyền người dùng chuẩn; mọi thao tác đòi hỏi quyền quản trị đều do thành viên nhóm xem và chấp thuận từng lần. Nhóm quy định không tự bịa số liệu đo đạc, phép thử nào chưa chạy phải ghi rõ là chưa thực hiện, và AI không quyết định phần phân công hay đánh giá thành viên. Mọi thử nghiệm chỉ tiến hành trên thiết bị của nhóm và máy ảo, không thử trên trẻ em thật; dữ liệu mẫu luôn được gắn nhãn phân biệt.

## 3. Cách kiểm chứng kết quả

Vì mã nguồn và tài liệu do AI tạo ra vẫn có thể lệch yêu cầu hoặc thiếu sát thực tế, nhóm kiểm chứng theo bốn bước: chạy kiểm thử tự động, thử nghiệm và đo đạc trên hệ thống thật, đối chiếu tài liệu với mã nguồn, và trực tiếp sử dụng thử sản phẩm.

### 3.1. Kiểm thử tự động

<<<<<<< Updated upstream
Bộ kiểm thử được chạy lại sau mỗi thay đổi mã nguồn. Ở phiên bản nộp, 203/203 bài kiểm thử đạt. Ảnh chụp kết quả được lưu tại [run_tests_window.png](../tests/results/run_tests_window.png).

Bộ lọc tên miền được thử với 60 tên miền: 50 tên miền thật thuộc các nhóm giáo dục, giải trí, mạng xã hội, trò chơi, máy chủ DNS mã hóa và 10 tên miền mô phỏng nội dung không phù hợp. Kết quả phân loại đúng toàn bộ và không chặn nhầm tên miền giáo dục.

Máy chủ được thử thêm bằng 2.880 yêu cầu có dữ liệu bất thường gửi tới các API. Không có yêu cầu nào gây lỗi nội bộ của máy chủ (mã 5xx).

Do cả mã nguồn và bài kiểm thử đều do AI viết, một cách hiểu sai yêu cầu có thể xuất hiện ở cả hai nơi mà bài kiểm thử vẫn đạt. Đây là lý do cần các cách kiểm chứng tiếp theo.
=======
Bộ kiểm thử được chạy lại sau mỗi đợt sửa mã, đạt 203/203 bài (ảnh chụp tại [run_tests_window.png](../tests/results/run_tests_window.png)). Bộ lọc tên miền chạy qua 50 tên miền thuộc các nhóm giáo dục, giải trí, mạng xã hội, trò chơi và điểm cuối DoH, chặn đúng toàn bộ tập cần chặn và không chặn nhầm tên miền giáo dục. Phía máy chủ được thử thêm với 2.880 yêu cầu có dữ liệu bất thường và không phát sinh lỗi 5xx. Do cả mã và test đều có phần do AI viết, một cách hiểu sai yêu cầu có thể cùng xuất hiện ở hai nơi mà test vẫn đạt, nên nhóm kết hợp thêm các bước kiểm chứng trực tiếp dưới đây.
>>>>>>> Stashed changes

### 3.2. Đo và thử trên hệ thống thật

Agent được cài làm dịch vụ Windows trên máy ảo với tài khoản chuẩn làm máy trẻ, kết nối tới máy chủ đặt trên máy thật. Qua 30 mẫu đo, độ trễ áp chính sách trung bình đạt 76 ms và lệnh khóa máy chậm nhất là 177 ms, nằm trong giới hạn 60 giây và 5 giây.

Các phép thử vượt rào xác nhận tài khoản chuẩn không đổi được DNS, không sửa được giờ hệ thống, không dừng được dịch vụ và không đọc được tệp dữ liệu của agent, đồng thời chỉ rõ những giới hạn còn tồn tại như proxy bên ngoài và máy chủ DNS ít phổ biến (lưu tại [m3_vuot_rao.md](../tests/results/m3_vuot_rao.md)). Giao diện dashboard được chụp kiểm tra tự động qua 109 ảnh ở ba kích thước màn hình cho cả chế độ sáng và tối; số liệu trong báo cáo được script đọc trực tiếp từ thư mục [tests/results](../tests/results).

### 3.3. Đối chiếu tài liệu

Phần giao thức, mô hình mối đe dọa và chính sách quyền riêng tư được đối chiếu lại với mã nguồn để sửa các điểm sai lệch. Các viện dẫn pháp luật (Luật 91/2025/QH15 Điều 24, Nghị định 356/2025/NĐ-CP) được thành viên nhóm tra cứu, đối chiếu văn bản gốc trước khi đưa vào báo cáo. Hướng dẫn trong README cũng được thử cài lại từ đầu trên thư mục mới: `setup.bat` chạy xong trong 69 giây trên máy phát triển, máy chủ hoạt động và đăng nhập bình thường.

### 3.4. Các lỗi phát hiện khi nhóm sử dụng thực tế

Một số lỗi không lộ ra trong kiểm thử tự động và chỉ được phát hiện khi nhóm chạy thử thực tế, sau đó sửa mã và chạy lại toàn bộ bộ test:

- Trang web vừa bị chặn vẫn truy cập được do Windows còn lưu địa chỉ cũ trong bộ nhớ đệm DNS; agent được sửa để xóa bộ nhớ đệm DNS của hệ thống mỗi khi áp chính sách mới.
- Truy cập lại trang bị chặn không hiển thị lại thông báo vì agent bỏ qua tên miền vừa báo trước đó; cơ chế được chỉnh để báo ở mỗi lần truy cập.
- Một trang web kéo theo nhiều tên miền phụ bị chặn làm bật nhiều cửa sổ thông báo cùng lúc; các thông báo này được gộp chung vào một cửa sổ.
- Biểu tượng OGK biến mất khi chuyển từ tài khoản phụ huynh sang tài khoản trẻ do Tray chỉ khởi động ở phiên đăng nhập đầu tiên; agent được sửa để theo dõi phiên hoạt động và khởi chạy lại Tray trong phiên mới.
- Lệnh khóa máy đẩy người dùng ra màn hình đăng nhập Windows thay vì hiện màn hình khóa vì dịch vụ ngắt phiên quá sớm; cơ chế được chỉnh để chỉ ngắt phiên dự phòng khi lớp phủ khóa không hiện được.
- Thiết bị vừa ghép đôi mang sẵn thời lượng dùng của hồ sơ trước; bộ đếm được sửa để đặt lại về 0 khi ghép đôi mới.

<<<<<<< Updated upstream
Kiểm thử tự động không phát hiện được các lỗi dưới đây, nhóm chỉ thấy khi dùng thử. Sau mỗi lần sửa, toàn bộ bài kiểm thử được chạy lại.

| Lỗi nhóm gặp | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Trang vừa bị chặn vẫn vào được | Windows còn nhớ địa chỉ cũ trong bộ nhớ đệm DNS | Xóa bộ nhớ đệm này khi nhận chính sách mới |
| Vào lại trang bị chặn thì không còn thông báo | Agent bỏ qua tên miền vừa được thông báo | Thông báo ở mỗi lần truy cập |
| Một trang bị chặn hiện nhiều cửa sổ thông báo | Mỗi tên miền phụ tạo một thông báo riêng | Gộp thành một thông báo |
| Mất biểu tượng OGK khi chuyển sang tài khoản của trẻ | Giao diện chỉ khởi động ở phiên đăng nhập đầu tiên | Theo dõi phiên đang dùng và mở lại giao diện trong phiên đó |
| Lệnh khóa máy đưa trẻ về màn hình đăng nhập | Agent ngắt phiên Windows trước khi màn hình khóa kịp hiện | Chỉ ngắt phiên khi màn hình khóa không hiện được |
| Thiết bị vừa ghép đôi đã có sẵn thời gian sử dụng | Bộ đếm giữ số liệu của hồ sơ trước | Bắt đầu đếm từ 0 khi ghép đôi |

Vì vậy nhóm không chỉ dựa vào kiểm thử tự động do AI viết mà vẫn phải tự dùng thử.

### 3.5. Phần rà soát của nhóm

Nhóm rà soát mã nguồn dashboard và chỉnh sửa năm hạng mục giao diện; rà soát các tệp `ws_client.py`, `local_api.py`, `home.py`; chạy bộ kiểm thử và chạy thử toàn bộ luồng sử dụng trên phiên bản tại thời điểm đó, kết quả đạt. Nhóm cũng rà soát, sửa các nội dung lỗi thời và cập nhật hình ảnh trong báo cáo đồ án, đồng thời đối chiếu tài liệu quyền riêng tư với giao diện. Báo cáo kỹ thuật mạng và mô hình đe dọa được chỉnh sửa theo góp ý của nhóm, có dùng AI như đã nêu ở mục 1.4.
=======
### 3.5. Rà soát trực tiếp của nhóm

Nhóm rà soát mã nguồn dashboard và điều chỉnh năm hạng mục giao diện, kiểm tra các tệp `ws_client.py`, `local_api.py`, `home.py`, chạy kiểm thử toàn luồng sử dụng, cập nhật hình ảnh và sửa các đoạn lỗi thời trong báo cáo đồ án, báo cáo kỹ thuật mạng, chính sách quyền riêng tư và mô hình mối đe dọa.
>>>>>>> Stashed changes
