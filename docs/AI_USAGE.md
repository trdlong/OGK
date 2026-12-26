# Khai báo sử dụng công cụ AI

Đề bài yêu cầu nêu rõ ba điều: **phần nào** dùng AI, dùng **công cụ nào** và **đã kiểm chứng ra sao**. Tệp này trả lời lần lượt ba câu hỏi đó cho các phần có trong bản nộp.

**Tóm tắt:** gần như toàn bộ mã nguồn, bài kiểm thử và bản nháp tài liệu của OGK do AI viết theo yêu cầu của nhóm. Nhóm soạn yêu cầu, chốt các quyết định thiết kế, dùng thử, phát hiện lỗi, đăng nhập máy ảo và duyệt quyền quản trị khi đo. Bản nháp của tệp này cũng do AI viết.

| Mục | Nội dung |
|---|---|
| [1](#1-công-cụ-nào) | Công cụ nào |
| [2](#2-phần-nào-và-đã-kiểm-chứng-ra-sao) | Phần nào và đã kiểm chứng ra sao |
| [3](#3-lỗi-của-ai-do-nhóm-phát-hiện) | Lỗi của AI do nhóm phát hiện |
| [4](#4-nhật-ký-theo-ngày) | Nhật ký theo ngày |
| [5](#5-nguyên-tắc-khi-dùng-ai) | Nguyên tắc khi dùng AI |
| [6](#6-việc-nhóm-tự-kiểm-chứng) | Việc nhóm tự kiểm chứng |

## 1. Công cụ nào

| Công cụ | Mô hình | Dùng khi nào | Dùng để làm gì |
|---|---|---|---|
| **Claude Code** (Anthropic) | Claude Opus 5.5, từ 22/12 là Claude Opus 5.6 | 16/11 đến 26/12/2026 | Viết mã nguồn, bài kiểm thử, công cụ đo và tài liệu; rà lỗi; đo trong máy ảo |
| **Google Antigravity** | Mô hình ngôn ngữ lớn có sẵn trong công cụ | 21/12/2026 | Hoàn thiện giao diện và phần thời gian thực do Minh phụ trách |

**Đầu vào cho AI:** bản mô tả yêu cầu do nhóm soạn. Tệp đề bài được thêm vào ngày 22/11/2026, từ đó dùng để đối chiếu lại.

**Quyền của AI:** chạy lệnh trên máy phát triển bằng quyền người dùng thường. Việc cần quyền quản trị do thành viên nhóm bấm duyệt từng lần.

## 2. Phần nào và đã kiểm chứng ra sao

Cột "Kiểm chứng bằng cách chạy" ghi kết quả máy chạy ra; tệp kết quả gốc được lưu trong `tests/results/`, trừ lần gửi dữ liệu lạ chỉ ghi lại con số. Cột "Thành viên xác nhận" là phần người trong nhóm tự kiểm tra.

### 2.1. Mã nguồn

| Phần | AI làm gì | Kiểm chứng bằng cách chạy | Thành viên xác nhận |
|---|---|---|---|
| **Máy chủ** `server/` | Viết toàn bộ | Bài kiểm thử tích hợp; gửi 2.880 yêu cầu dữ liệu lạ tới mọi API, không có lỗi 5xx | [NHÓM ĐIỀN] |
| **OGK trên máy con** `agent/` | Viết toàn bộ | Cài làm dịch vụ trong máy ảo Windows từ 21/12; đo và thử vượt rào ngày 23/12; diễn thử lại ngày 25/12 | Minh rà `ws_client.py`, `local_api.py`, `home.py` và chạy thử trọn luồng, đạt 5/5 (21/12). Phần còn lại: [NHÓM ĐIỀN] |
| **Trang quản lý** `dashboard/` | Viết toàn bộ | Chụp 109 ảnh ở ba cỡ màn hình, sáng và tối, qua 8 vòng sửa | Minh rà mã, sửa 5 hạng mục giao diện, kiểm 109 ảnh: không lỗi console, không kết nối ra ngoài (21/12) |
| **Bài kiểm thử** `tests/` | Viết toàn bộ | 203/203 đạt (126 đơn vị, 77 tích hợp) | Minh chạy bộ kiểm thử, đạt 125/125 ở bản ngày 21/12. Bản 203 bài: [NHÓM ĐIỀN] |
| **Bảng phân loại trang web** `server/data/categories.csv` | Lập danh sách theo hiểu biết của mô hình | Bộ 50 tên miền thử: đúng 100%, không chặn nhầm | [NHÓM ĐIỀN] |
| **Công cụ và tệp `.bat`** | Viết toàn bộ | `setup.bat` chạy trên bản tải mới; tệp `.bat` qua `tools/check_bat.py` | Minh chạy 5 công cụ chụp ảnh, kiểm thử và dựng báo cáo (21/12) |

### 2.2. Tài liệu

| Tài liệu | AI làm gì | Kiểm chứng ra sao | Thành viên xác nhận |
|---|---|---|---|
| `docs/BaoCao.docx` | Viết nháp, vẽ sơ đồ, chèn ảnh | Số liệu đọc thẳng từ `tests/results/` | Minh sửa 12 điểm lỗi thời (21/12) và cập nhật ảnh, nội dung (25/12). Phân công do nhóm quyết định |
| `docs/BaoCaoKyThuatMang.pdf` | Viết nháp, viết bộ đo, đo và chụp gói tin | Mọi số đo là số chạy thật, có tệp gốc `m1_*`, `m3_*`, `m4/`, `m5_m6_*` | Bảo sửa ngày 25/12 |
| `docs/PRIVACY.md`, `docs/PRIVACY_CHO_EM.md` | Viết nháp | Đối chiếu với các cột dữ liệu trong mã nguồn | Minh đối chiếu bản cho trẻ với giao diện (21/12), bổ sung `PRIVACY.md` (25/12) |
| `docs/THREATMODEL.md` | Viết nháp | Đối chiếu với mã nguồn, sửa các điểm lệch (QĐ16) | Bảo sửa ngày 25/12 |
| `docs/GIAO_THUC.md` | Viết nháp | Đối chiếu với mã nguồn, sửa các điểm lệch (QĐ16) | [NHÓM ĐIỀN] |
| `README.md` và các tài liệu còn lại | Viết nháp | Làm theo README trên bản tải mới: cài xong sau 69 giây trên máy phát triển, máy chủ chạy và đăng nhập được | [NHÓM ĐIỀN] |

## 3. Lỗi của AI do nhóm phát hiện

Các lỗi dưới đây qua được bài kiểm thử tự động lúc đó, chỉ lộ ra khi nhóm dùng thử thật. Sau mỗi lần sửa đều chạy lại toàn bộ bài kiểm thử.

| Ngày | Nhóm thấy gì | Nguyên nhân | Đã sửa |
|---|---|---|---|
| 22/12 | Vừa chặn một trang mà vẫn vào được | Windows còn nhớ địa chỉ cũ của trang | Xóa bộ nhớ DNS ngay khi có luật mới |
| 22/12 | Mở lại trang bị chặn thì không còn thông báo | OGK không báo lại cho trang vừa báo | Báo mỗi lần mở trang |
| 24/12 | Chuyển từ tài khoản bố mẹ sang tài khoản con thì mất biểu tượng OGK | Biểu tượng chỉ mở ở phiên đăng nhập đầu | Theo dõi và mở lại theo phiên đang dùng (QĐ25) |
| 24/12 | Mở YouTube bị chặn thì hiện liên tiếp nhiều cửa sổ | Mỗi địa chỉ phụ của trang tạo một thông báo | Gộp thành một cửa sổ (QĐ23) |
| 24/12 | Bấm Khóa máy thì con bị đẩy ra màn hình đăng nhập | OGK ngắt phiên Windows trước khi màn khóa kịp hiện | Chờ màn khóa hiện lên, chỉ ngắt phiên khi màn khóa không hiện được |
| 25/12 | Vừa ghép đôi đã có sẵn số phút đã dùng | Bộ đếm giữ lại số của hồ sơ cũ | Bắt đầu đếm từ 0 khi ghép đôi (QĐ18) |

## 4. Nhật ký theo ngày

| Ngày | Công cụ | Việc AI làm | Kết quả kiểm tra |
|---|---|---|---|
| 16/11 | Claude Code | Khung dự án, máy chủ, đăng nhập, ghép đôi, chính sách ký số, đếm giờ, lọc DNS, chặn ứng dụng | Bài kiểm thử viết cùng mã |
| 17/11 | Claude Code | Cửa sổ trên máy con, trang quản lý, xóa dữ liệu, xuất báo cáo, tệp cài dịch vụ, đo M4, tài liệu quyền riêng tư và mối đe dọa | Chạy thử trọn luồng đạt |
| 20/11 | Claude Code | Bản đầu của báo cáo Word; "Màn hình của em"; máy con quay về chưa ghép đôi khi bị gỡ (QĐ17 đến QĐ19) | 97 bài kiểm thử |
| 05/12 và 06/12 | Claude Code | Giao diện xanh dương sáng và tối, làm lại hệ thống nút; sửa tường lửa chặn nhầm DNS của chính OGK (QĐ20 đến QĐ22) | Có bài kiểm thử cho phần tường lửa |
| 10/12 | Claude Code | Nhật ký cho trẻ dễ đọc, tách phiên đăng nhập của bố mẹ và của trẻ, chặn web thật khi demo trên một máy, viết lại README | |
| 21/12 | Google Antigravity | 5 cải tiến giao diện, duyệt yêu cầu ngay trên Tổng quan, lịch tuần chia 4 buổi, máy con kết nối lại nhanh hơn, giới hạn số lần gọi API cục bộ | 125/125 đạt, chạy thử trọn luồng đạt |
| 22/12 | Claude Code | Sơ đồ thiết kế và đối chiếu điều khoản luật cho báo cáo, đo khi mất kết nối, logo và ảnh đại diện, sửa lỗi chặn web nhóm phát hiện | 145/145 đạt, thử lại bằng Edge |
| 23/12 | Claude Code | Rà toàn bộ mã nguồn hai vòng, sửa khoảng 30 lỗi; ngắt trang đang mở khi vừa bị chặn; đo M1 đến M6 trong máy ảo và viết báo cáo mạng | 179/179 đạt, kết quả gốc trong `tests/results/` |
| 24/12 | Claude Code | Sửa lỗi biểu tượng và cửa sổ chặn, làm lại màn khóa, nút Mở khóa hỏi bố mẹ muốn mở kiểu nào, giờ cho thêm tính vào hạn mức hôm đó | 197/197 đạt, thử lại một phần trong máy ảo |
| 25/12 | Claude Code | Diễn thử toàn bộ chức năng và sửa lỗi thấy được (QĐ26); khóa sau 60 giây hoặc khóa ngay; đếm giờ từ lúc ghép đôi; báo cáo thêm mục các phần làm thêm; sắp xếp lại README; bỏ ảnh không dùng | 203/203 đạt |
| 26/12 | Claude Code | Viết lại tệp khai báo này | |

Chi tiết từng thay đổi nằm trong lịch sử commit và [Quyết định thiết kế](QUYET_DINH_THIET_KE.md).

## 5. Nguyên tắc khi dùng AI

| Nguyên tắc | Cách làm |
|---|---|
| **Không bịa số liệu** | Số đo trong tài liệu lấy từ tệp kết quả thật, có ghi điều kiện đo. Phép thử chưa chạy thì ghi rõ là chưa chạy, xem [Những gì chưa kiểm chứng](CHUA_KIEM_CHUNG.md) |
| **Không làm thay phần của nhóm** | Phân công, phần trăm đóng góp và các ô xác nhận của thành viên do nhóm quyết định |
| **Không tự khẳng định pháp luật** | Viện dẫn chưa đối chiếu thì gắn nhãn chờ kiểm chứng, đối chiếu xong mới bỏ nhãn. Luật 91/2025/QH15 (Điều 24) và Nghị định 356/2025/NĐ-CP được nhóm kiểm chứng ngày 19/12/2026 |
| **Không thử trên trẻ em thật** | Chỉ dùng máy của nhóm và máy ảo. Dữ liệu mẫu có gắn nhãn |

## 6. Việc nhóm tự kiểm chứng

| Việc | Kết quả |
|---|---|
| Kiểm chứng viện dẫn pháp luật và tên miền Tổng đài 111 | Đã làm ngày 19/12/2026 |
| Chốt các quyết định thiết kế | Đã làm ngày 19/12/2026 |
| Chạy bộ kiểm thử và chụp ảnh kết quả | Minh chạy ngày 21/12/2026, đạt 125/125 |
| Đăng nhập máy ảo, duyệt quyền quản trị để cài dịch vụ và đo M1 đến M6 | Đã làm ngày 23/12/2026. Chưa thử khởi động từ USB |
| Đọc và giải thích được từng phần mã nguồn | [NHÓM ĐIỀN] |
| Tự chạy `setup.bat`, `run_demo.bat` và đi hết các chức năng bằng tay | [NHÓM ĐIỀN] |
| Rà bảng phân loại trang web | [NHÓM ĐIỀN] |
