# Nhật ký sử dụng công cụ AI

Tài liệu này khai báo việc sử dụng công cụ AI trong đồ án OGK theo ba nội dung mà đề bài yêu cầu: phần việc có sử dụng AI, công cụ được sử dụng và cách kiểm chứng kết quả.

## 1. Phần việc có sử dụng AI

Phần lớn mã nguồn, bài kiểm thử và bản nháp tài liệu của đồ án do AI tạo ra theo yêu cầu của nhóm, bao gồm cả bản nháp của tài liệu này. Nhóm chịu trách nhiệm soạn yêu cầu, lựa chọn phương án thiết kế, sử dụng thử sản phẩm, phát hiện lỗi, rà soát nội dung và quyết định bản nộp cuối cùng.

### 1.1. Phân tích yêu cầu và thiết kế

Nhóm cung cấp cho AI bản mô tả yêu cầu và tệp đề bài. Từ đó, AI lập danh sách yêu cầu theo mã số của đề bài (F1 đến F5, P1 đến P5, M1 đến M6, NT1 đến NT6) và xây dựng bảng đối chiếu giữa yêu cầu, mã nguồn và bài kiểm thử tại [TRACEABILITY.md](TRACEABILITY.md).

Ở giai đoạn thiết kế, AI đề xuất phương án cho các vấn đề kỹ thuật chính, ví dụ lọc tên miền bằng DNS proxy cục bộ thay cho proxy HTTPS, ký chính sách bằng Ed25519 thay cho HMAC, và cách xử lý chính sách khi máy của trẻ mất kết nối dài ngày. Nhóm xem xét và chốt các quyết định này. Bối cảnh, lý do và hệ quả của từng quyết định được ghi tại [QUYET_DINH_THIET_KE.md](QUYET_DINH_THIET_KE.md).

### 1.2. Mã nguồn

Ở phần máy chủ, AI viết các API, cơ chế đăng nhập và quản lý phiên, xác thực hai yếu tố, ghép đôi thiết bị, ký và phân phối chính sách, mã hóa dữ liệu nhạy cảm, tổng hợp số liệu, xuất báo cáo và tự động xóa dữ liệu quá hạn.

Ở phần agent, AI viết bộ đếm thời gian, cơ chế phát hiện thay đổi đồng hồ hệ thống, chức năng khóa máy, bộ lọc DNS, chức năng nhận diện và chặn ứng dụng, đồng bộ với máy chủ, dịch vụ Windows và giao diện trên máy của trẻ.

Ở phần dashboard, AI viết giao diện dành cho phụ huynh và các trang minh bạch dành cho trẻ, bao gồm chế độ sáng, chế độ tối và bố cục cho điện thoại. Một số cải tiến giao diện, chức năng duyệt yêu cầu tại trang Tổng quan, lịch tuần, cơ chế kết nối lại và giới hạn tần suất gọi API cục bộ được thực hiện bằng công cụ AI thứ hai, do Minh phụ trách.

Bảng phân loại tên miền `server/data/categories.csv` được AI lập theo hiểu biết của mô hình, không sao chép từ một danh sách có sẵn. Vì vậy bảng này có thể thiếu tên miền hoặc phân loại chưa phù hợp với quan điểm của từng gia đình. Phụ huynh có thể điều chỉnh trên dashboard.

Các tệp cài đặt, khởi chạy và công cụ đo đạc cũng do AI viết.

### 1.3. Kiểm thử và đo đạc

AI viết 203 bài kiểm thử tự động, gồm 126 kiểm thử đơn vị và 77 kiểm thử tích hợp. AI cũng viết công cụ đo độ trễ DNS, độ trễ áp dụng chính sách, mức sử dụng tài nguyên, khả năng phục hồi khi mất kết nối, và các phép thử vượt kiểm soát trên máy ảo.

Khi đo trên máy ảo, thành viên nhóm trực tiếp đăng nhập và chấp thuận quyền quản trị để cài đặt dịch vụ, bắt gói tin và thực hiện các phép đo.

### 1.4. Tài liệu

AI viết bản nháp của báo cáo đồ án, báo cáo kỹ thuật mạng, chính sách quyền riêng tư, mô hình đe dọa, đặc tả giao thức và README, đồng thời vẽ các sơ đồ trong báo cáo. Nhóm rà soát và chỉnh sửa các bản nháp này. Bảng phân công và tỉ lệ đóng góp trong báo cáo do nhóm quyết định.

## 2. Công cụ được sử dụng

### 2.1. Claude Code

Claude Code là công cụ hỗ trợ lập trình của Anthropic, được sử dụng với hai mô hình Claude Opus 5.5 và Claude Opus 5.6. Đây là công cụ chính của đồ án, dùng cho mã nguồn, bài kiểm thử, công cụ đo, tài liệu và rà soát lỗi.

Công cụ này đọc được mã nguồn của dự án, chỉnh sửa tệp và chạy lệnh trên máy phát triển. Nhờ đó, sau mỗi thay đổi, AI có thể tự chạy bộ kiểm thử và sửa tiếp nếu có lỗi. Nhóm giao việc bằng tiếng Việt, xem kết quả, sau đó yêu cầu chỉnh sửa hoặc chấp nhận.

### 2.2. Google Antigravity

Google Antigravity là môi trường lập trình của Google có tích hợp mô hình ngôn ngữ lớn. Minh sử dụng công cụ này cho phần giao diện và kết nối thời gian thực đã nêu ở mục 1.2.

### 2.3. Giới hạn áp dụng cho công cụ AI

AI chạy lệnh trên máy phát triển bằng quyền người dùng thường. Các thao tác cần quyền quản trị do thành viên nhóm chấp thuận từng lần.

Nhóm yêu cầu AI không tạo số liệu giả. Phép thử chưa thực hiện được phải ghi rõ là chưa thực hiện, và được liệt kê tại [CHUA_KIEM_CHUNG.md](CHUA_KIEM_CHUNG.md). AI không quyết định phân công, tỉ lệ đóng góp và nội dung xác nhận của thành viên.

Việc thử nghiệm chỉ được thực hiện trên thiết bị của nhóm và máy ảo, không có sự tham gia của trẻ em. Dữ liệu mẫu được gắn nhãn để phân biệt với số liệu thật.

## 3. Cách kiểm chứng kết quả

Mã nguồn do AI viết có thể chạy được nhưng vẫn sai yêu cầu, và tài liệu do AI viết có thể mô tả không đúng mã nguồn. Vì vậy kết quả được kiểm chứng bằng bốn cách: kiểm thử tự động, đo và thử trên hệ thống thật, đối chiếu tài liệu với mã nguồn, và sử dụng thử bởi thành viên nhóm.

### 3.1. Kiểm thử tự động

Bộ kiểm thử được chạy lại sau mỗi thay đổi mã nguồn. Ở phiên bản nộp, 203/203 bài kiểm thử đạt. Ảnh chụp kết quả được lưu tại [run_tests_window.png](../tests/results/run_tests_window.png).

Bộ lọc tên miền được thử với 50 tên miền thuộc các nhóm giáo dục, giải trí, mạng xã hội, trò chơi và máy chủ DNS mã hóa. Kết quả phân loại đúng toàn bộ và không chặn nhầm tên miền giáo dục.

Máy chủ được thử thêm bằng 2.880 yêu cầu có dữ liệu bất thường gửi tới các API. Không có yêu cầu nào gây lỗi nội bộ của máy chủ (mã 5xx).

Do cả mã nguồn và bài kiểm thử đều do AI viết, một cách hiểu sai yêu cầu có thể xuất hiện ở cả hai nơi mà bài kiểm thử vẫn đạt. Đây là lý do cần các cách kiểm chứng tiếp theo.

### 3.2. Đo và thử trên hệ thống thật

Agent được cài đặt dưới dạng dịch vụ Windows trên máy ảo, với tài khoản chuẩn đóng vai trò tài khoản của trẻ, trong khi máy chủ chạy trên máy thật. Trong 30 lần đo, chính sách mới được áp dụng sau trung bình 76 ms và lệnh khóa máy có hiệu lực sau tối đa 177 ms, thấp hơn giới hạn 60 giây và 5 giây của đề bài.

Các phép thử vượt kiểm soát cho thấy tài khoản chuẩn không đổi được DNS và giờ hệ thống, không dừng được dịch vụ và không đọc được dữ liệu của agent. Phép thử cũng chỉ ra những điểm còn hạn chế: việc đi qua proxy bên ngoài và một máy chủ DNS ít phổ biến vẫn vượt được bộ lọc. Các hạn chế này được ghi nguyên trạng tại [m3_vuot_rao.md](../tests/results/m3_vuot_rao.md).

Giao diện dashboard được kiểm tra qua 109 ảnh chụp ở ba kích thước màn hình, với cả chế độ sáng và tối. Số liệu trong báo cáo được đọc trực tiếp từ các tệp kết quả tại [tests/results](../tests/results).

### 3.3. Đối chiếu tài liệu

Tài liệu giao thức, mô hình đe dọa và chính sách quyền riêng tư được đối chiếu với mã nguồn. Các điểm sai lệch đã được sửa và ghi lại tại quyết định thiết kế QĐ16.

Viện dẫn pháp luật do AI đưa ra được xem là chưa chắc chắn cho tới khi thành viên nhóm kiểm chứng. Luật 91/2025/QH15 (Điều 24) và Nghị định 356/2025/NĐ-CP đã được nhóm kiểm chứng trước khi đưa vào báo cáo.

README được kiểm tra bằng cách cài đặt theo hướng dẫn trên một bản tải mới. Tệp `setup.bat` hoàn tất sau 69 giây trên máy phát triển, sau đó máy chủ hoạt động và đăng nhập được.

### 3.4. Lỗi của AI do nhóm phát hiện khi sử dụng thử

Các lỗi dưới đây không bị kiểm thử tự động phát hiện tại thời điểm đó và chỉ bộc lộ khi nhóm sử dụng thực tế. Sau mỗi lần sửa, toàn bộ bài kiểm thử được chạy lại.

Lỗi thứ nhất: trang web vừa bị chặn vẫn truy cập được. Nguyên nhân là Windows còn lưu địa chỉ cũ trong bộ nhớ đệm DNS. Agent được sửa để xóa bộ nhớ đệm này khi nhận chính sách mới.

Lỗi thứ hai: truy cập lại một trang bị chặn thì không còn thông báo, do agent bỏ qua tên miền vừa được thông báo trước đó. Agent được sửa để thông báo ở mỗi lần truy cập.

Lỗi thứ ba: một trang bị chặn sinh ra nhiều cửa sổ thông báo, vì mỗi tên miền phụ của trang tạo một thông báo riêng. Các thông báo này được gộp thành một.

Lỗi thứ tư: biểu tượng OGK biến mất khi chuyển từ tài khoản của phụ huynh sang tài khoản của trẻ, vì giao diện chỉ khởi động ở phiên đăng nhập đầu tiên. Agent được sửa để theo dõi phiên đang hoạt động và khởi động lại giao diện trong phiên đó.

Lỗi thứ năm: lệnh khóa máy đưa trẻ về màn hình đăng nhập thay vì hiển thị màn hình khóa. Agent đã ngắt phiên Windows trước khi màn hình khóa kịp hiển thị. Hiện nay agent chỉ ngắt phiên khi màn hình khóa không hiển thị được.

Lỗi thứ sáu: thiết bị vừa ghép đôi đã có sẵn thời gian sử dụng, do bộ đếm giữ số liệu của hồ sơ trước. Bộ đếm được sửa để bắt đầu từ 0 khi ghép đôi.

Các trường hợp trên cho thấy kiểm thử tự động do AI viết không thay thế được việc sử dụng thử trong điều kiện thực tế.

### 3.5. Phần rà soát của từng thành viên

Minh rà soát mã nguồn dashboard và chỉnh sửa năm hạng mục giao diện; rà soát các tệp `ws_client.py`, `local_api.py`, `home.py`; chạy bộ kiểm thử và chạy thử toàn bộ luồng sử dụng trên phiên bản tại thời điểm đó, kết quả đạt. Minh cũng rà soát, sửa các nội dung lỗi thời và cập nhật hình ảnh trong báo cáo đồ án, đồng thời đối chiếu tài liệu quyền riêng tư với giao diện.

Bảo chỉnh sửa báo cáo kỹ thuật mạng và mô hình đe dọa.

Các nội dung sau được thành viên nhóm xác nhận trước khi nộp:

- Chạy bộ kiểm thử của phiên bản nộp: [NHÓM ĐIỀN]
- Cài đặt theo README và sử dụng thử các chức năng: [NHÓM ĐIỀN]
- Rà soát mã nguồn máy chủ và các phần còn lại của agent: [NHÓM ĐIỀN]
- Rà soát bảng phân loại tên miền: [NHÓM ĐIỀN]
