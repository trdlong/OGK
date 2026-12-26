# Nhật ký sử dụng công cụ AI

Tài liệu khai báo việc sử dụng công cụ AI trong đồ án OGK theo ba nội dung đề bài yêu cầu: phần việc có sử dụng AI, công cụ được sử dụng và cách kiểm chứng kết quả.

## 1. Mức độ sử dụng

Phần lớn mã nguồn, bài kiểm thử và bản nháp tài liệu của đồ án do AI tạo ra theo yêu cầu của nhóm, bao gồm cả bản nháp của tài liệu này. Vai trò của hai bên được phân định như sau:

| Nội dung | AI | Nhóm |
|---|---|---|
| Yêu cầu và phạm vi | Đối chiếu với đề bài | Soạn mô tả yêu cầu, quyết định phạm vi |
| Thiết kế | Đề xuất phương án, trình bày ưu và nhược điểm | Lựa chọn và chốt quyết định thiết kế |
| Mã nguồn | Viết mã và sửa lỗi | Dùng thử, phát hiện lỗi, rà soát và chỉnh sửa |
| Kiểm thử | Viết bài kiểm thử và công cụ đo | Chạy kiểm thử, cấp quyền quản trị khi đo trên máy ảo |
| Tài liệu | Viết bản nháp, vẽ sơ đồ | Rà soát, sửa nội dung, quyết định phân công |

## 2. Công cụ sử dụng

| Công cụ | Mô hình | Phạm vi sử dụng |
|---|---|---|
| Claude Code (Anthropic) | Claude Opus 5.5 và Claude Opus 5.6 | Mã nguồn, bài kiểm thử, công cụ đo, tài liệu, rà soát lỗi |
| Google Antigravity | Mô hình ngôn ngữ lớn tích hợp trong công cụ | Cải tiến giao diện và phần kết nối thời gian thực do Minh phụ trách |

AI chạy lệnh trên máy phát triển bằng quyền người dùng thường. Các thao tác cần quyền quản trị do thành viên nhóm chấp thuận từng lần.

## 3. Quá trình sử dụng theo giai đoạn

### 3.1. Phân tích yêu cầu

- Đầu vào: bản mô tả yêu cầu do nhóm soạn và tệp đề bài.
- Kết quả của AI: danh sách yêu cầu và bảng đối chiếu yêu cầu, mã nguồn, kiểm thử tại [TRACEABILITY.md](TRACEABILITY.md).

### 3.2. Thiết kế

- Đầu vào: yêu cầu đã phân tích và các ràng buộc về quyền riêng tư của đề bài.
- Kết quả của AI: kiến trúc ba thành phần, giao thức, mô hình đe dọa và các phương án thiết kế.
- Quyết định của nhóm: ghi tại [QUYET_DINH_THIET_KE.md](QUYET_DINH_THIET_KE.md).

### 3.3. Lập trình

| Thành phần | Nội dung AI thực hiện |
|---|---|
| Máy chủ `server/` | API, xác thực, ghép đôi, chính sách ký số, mã hóa dữ liệu, xuất báo cáo |
| Agent `agent/` | Tính thời gian, khóa máy, lọc DNS, chặn ứng dụng, dịch vụ Windows, giao diện của trẻ |
| Dashboard `dashboard/` | Giao diện của phụ huynh, trang minh bạch của trẻ, giao diện sáng và tối |
| Dữ liệu `server/data/categories.csv` | Bảng phân loại tên miền, lập theo hiểu biết của mô hình |
| Công cụ `tools/` và tệp `.bat` | Cài đặt, khởi chạy, đo đạc, dựng tài liệu |

Google Antigravity được dùng cho năm cải tiến giao diện, chức năng duyệt yêu cầu tại trang Tổng quan, lịch tuần, cơ chế kết nối lại và giới hạn tần suất gọi API cục bộ.

### 3.4. Kiểm thử và đo đạc

- Kết quả của AI: 203 bài kiểm thử tự động, bộ công cụ đo hiệu năng, kịch bản thử các cách vượt kiểm soát trên máy ảo.
- Phần nhóm thực hiện: đăng nhập máy ảo, chấp thuận quyền quản trị để cài đặt dịch vụ, bắt gói tin và đo các mục M1 đến M6.

### 3.5. Viết tài liệu

- Kết quả của AI: bản nháp báo cáo đồ án, báo cáo kỹ thuật mạng, chính sách quyền riêng tư, mô hình đe dọa, đặc tả giao thức và README.
- Phần nhóm thực hiện: rà soát, chỉnh sửa nội dung, cung cấp thông tin phân công và đóng góp.

## 4. Phương pháp và kết quả kiểm chứng

| Sản phẩm | Phương pháp kiểm chứng | Kết quả |
|---|---|---|
| Toàn bộ mã nguồn | Kiểm thử tự động | 203/203 đạt, gồm 126 kiểm thử đơn vị và 77 kiểm thử tích hợp |
| Máy chủ | Gửi 2.880 yêu cầu có dữ liệu bất thường tới các API | Không có lỗi 5xx |
| Agent | Cài đặt dưới dạng dịch vụ trên máy ảo Windows, thử các cách vượt kiểm soát | Kết quả tại [m3_vuot_rao.md](../tests/results/m3_vuot_rao.md) |
| Dashboard | Chụp 109 ảnh ở ba kích thước màn hình, hai chế độ sáng và tối | Không có lỗi console, không có kết nối ra bên ngoài |
| Bảng phân loại tên miền | Thử với bộ 50 tên miền | Phân loại đúng 100%, không chặn nhầm |
| Tệp cài đặt | Chạy `setup.bat` trên bản tải mới | Cài đặt hoàn tất sau 69 giây trên máy phát triển, máy chủ hoạt động và đăng nhập được |
| Số liệu trong báo cáo | Đọc trực tiếp từ tệp kết quả đo | Tệp gốc lưu tại [tests/results](../tests/results) |
| Tài liệu kỹ thuật | Đối chiếu với mã nguồn | Các điểm sai lệch đã được sửa (QĐ16) |
| Viện dẫn pháp luật | Thành viên nhóm kiểm chứng | Luật 91/2025/QH15 (Điều 24) và Nghị định 356/2025/NĐ-CP đã được kiểm chứng |

Các nội dung chưa kiểm chứng được liệt kê tại [CHUA_KIEM_CHUNG.md](CHUA_KIEM_CHUNG.md).

## 5. Lỗi của AI do nhóm phát hiện

Các lỗi dưới đây không bị kiểm thử tự động phát hiện tại thời điểm đó, chỉ bộc lộ khi nhóm sử dụng thực tế. Sau mỗi lần sửa, toàn bộ bài kiểm thử được chạy lại.

| Hiện tượng | Nguyên nhân | Cách khắc phục |
|---|---|---|
| Trang vừa bị chặn vẫn truy cập được | Windows còn lưu địa chỉ cũ trong bộ nhớ đệm DNS | Xóa bộ nhớ đệm DNS khi nhận chính sách mới |
| Truy cập lại trang bị chặn thì không còn thông báo | Agent bỏ qua tên miền vừa được thông báo | Thông báo ở mỗi lần truy cập |
| Mất biểu tượng OGK khi chuyển tài khoản Windows | Giao diện chỉ khởi động ở phiên đăng nhập đầu tiên | Theo dõi phiên đang hoạt động và khởi động lại giao diện (QĐ25) |
| Một trang bị chặn sinh nhiều cửa sổ thông báo | Mỗi tên miền phụ tạo một thông báo riêng | Gộp thành một thông báo (QĐ23) |
| Lệnh khóa máy đưa trẻ về màn hình đăng nhập | Agent ngắt phiên Windows trước khi màn hình khóa hiển thị | Chỉ ngắt phiên khi màn hình khóa không hiển thị được |
| Thiết bị vừa ghép đôi đã có thời gian sử dụng | Bộ đếm giữ số liệu của hồ sơ trước | Đặt lại bộ đếm khi ghép đôi (QĐ18) |

Các trường hợp trên cho thấy kiểm thử tự động do AI viết không thay thế được việc sử dụng thử trong điều kiện thực tế.

## 6. Nguyên tắc sử dụng

- Không tạo số liệu giả. Số liệu đo được lấy từ kết quả chạy thực tế; phép thử chưa thực hiện được ghi rõ là chưa thực hiện.
- Không dùng AI để quyết định phân công, tỉ lệ đóng góp và nội dung xác nhận của thành viên.
- Không sử dụng viện dẫn pháp luật chưa được kiểm chứng.
- Không thử nghiệm trên trẻ em. Chỉ sử dụng thiết bị của nhóm, máy ảo và dữ liệu mẫu có gắn nhãn.

## 7. Xác nhận của nhóm

| Nội dung | Người thực hiện | Kết quả |
|---|---|---|
| Rà soát dashboard, chỉnh sửa năm hạng mục giao diện | Minh | Hoàn thành |
| Rà soát `ws_client.py`, `local_api.py`, `home.py` và chạy thử toàn bộ luồng | Minh | Đạt 5/5 |
| Chạy bộ kiểm thử | Minh | Đạt 125/125 ở phiên bản tại thời điểm rà soát |
| Rà soát và cập nhật báo cáo đồ án | Minh | Sửa 12 điểm, bổ sung nội dung và hình ảnh |
| Đối chiếu tài liệu quyền riêng tư với giao diện | Minh | Hoàn thành |
| Chỉnh sửa báo cáo kỹ thuật mạng và mô hình đe dọa | Bảo | Hoàn thành |
| Chốt quyết định thiết kế, kiểm chứng viện dẫn pháp luật | Nhóm | Hoàn thành |
| Chạy bộ kiểm thử phiên bản cuối (203 bài) | [NHÓM ĐIỀN] | [NHÓM ĐIỀN] |
| Cài đặt theo README và sử dụng thử các chức năng | [NHÓM ĐIỀN] | [NHÓM ĐIỀN] |
| Rà soát mã nguồn máy chủ và các phần còn lại của agent | [NHÓM ĐIỀN] | [NHÓM ĐIỀN] |
| Rà soát bảng phân loại tên miền | [NHÓM ĐIỀN] | [NHÓM ĐIỀN] |
| Đọc hiểu và giải thích được mã nguồn thuộc phần phụ trách | [NHÓM ĐIỀN] | [NHÓM ĐIỀN] |
