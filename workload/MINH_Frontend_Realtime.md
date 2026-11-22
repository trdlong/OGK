# KẾ HOẠCH NHIỆM VỤ CÁ NHÂN — THÀNH VIÊN 3: MINH
**Họ tên:** MINH · **Vai trò:** Kỹ sư Giao diện, Thời gian thực & Tích hợp *(Frontend, Real-time & Integration Engineer)*  
**Workload:** **33.3%** khối lượng đồ án · **Mã nguồn chính:** `dashboard/` + Realtime WebSockets

---

## 1. Trọng tâm chuyên môn & Đóng góp cốt lõi
Minh chịu trách nhiệm làm chủ **bộ mặt sản phẩm, trải nghiệm người dùng và giao tiếp thời gian thực**:
1. Xây dựng toàn bộ ứng dụng web Single Page Application (SPA) bằng React 18, TypeScript và Tailwind CSS.
2. Thiết kế và vận hành kênh giao tiếp thời gian thực hai chiều **WebSocket** giữa Server và Agent, đảm bảo các lệnh khẩn cấp (P3) như khóa máy, mở khóa, cộng giờ đến đích trong vòng **dưới 0.1 giây**.
3. Lập trình giao diện Client phía trẻ em: Ứng dụng Khay hệ thống (System Tray), Màn hình khóa toàn màn hình ân hạn 60 giây nhân văn, và API giao tiếp liên tiến trình cục bộ (Local IPC qua `tray_token`).
4. Hiện thực các tính năng "Tiếng nói của trẻ" (NT3: Xin thêm giờ, Báo chặn nhầm) và "Minh bạch hai chiều" (NT5: Trẻ và bố mẹ cùng xem một bộ báo cáo thống kê).
5. Đạo diễn kịch bản Demo [KichBanDemo.md](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/demo/KichBanDemo.md), quay video demo 5–7 phút và điều phối tổng thể bài thuyết trình.

---

## 2. Danh mục File mã nguồn MINH sở hữu (Bắt buộc phải đọc và hiểu)

| Đường dẫn file | Ý nghĩa & Nghiệp vụ cốt lõi |
|---|---|
| [dashboard/src/App.tsx](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/dashboard/src/App.tsx) | Điều hướng trang (React Router), phân quyền vai trò `parent` / `child-view`, thiết lập Context bảo mật. |
| [dashboard/src/pages/Dashboard.tsx](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/dashboard/src/pages/Dashboard.tsx) | Màn hình trung tâm: Thẻ trạng thái thiết bị thời gian thực (online/offline), số phút còn lại, các nút lệnh khẩn cấp. |
| [dashboard/src/pages/TimeManagement.tsx](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/dashboard/src/pages/TimeManagement.tsx) | Giao diện đặt hạn mức theo ngày thường/cuối tuần, phân bổ ngân sách thời gian cho từng nhóm ứng dụng. |
| [dashboard/src/child/ChildApp.tsx](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/dashboard/src/child/ChildApp.tsx) | **Giao diện dành riêng cho trẻ:** Xem báo cáo hoạt động của chính mình và trang *"Luật của em và ai đã đổi luật"*. |
| [agent/ogk_agent/net/ws_client.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/net/ws_client.py) | **Kênh WebSocket Client:** Tự động kết nối lại, nhận lệnh khẩn cấp thời gian thực (`lock`, `unlock`, `add_time`, `wipe`). |
| [server/app/routers/ws.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/server/app/routers/ws.py) | **Kênh WebSocket Server:** Quản lý danh sách kết nối thiết bị đang online, broadcast lệnh tức thì từ phụ huynh xuống máy con. |
| [agent/ogk_agent/tray/lock_overlay.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/tray/lock_overlay.py) | Màn hình khóa toàn màn hình viết bằng Tkinter, hiển thị số cứu trợ 111, đếm ngược 60 giây và form xin thêm giờ. |
| [agent/ogk_agent/ipc/local_api.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/ipc/local_api.py) | Server HTTP cục bộ mini nghe tại `127.0.0.1` với token ngẫu nhiên `tray_token`, cho phép Tray gửi lệnh an toàn tới Service. |

---

## 3. Tài liệu kỹ thuật MINH chịu trách nhiệm:
* 📄 [demo/KichBanDemo.md](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/demo/KichBanDemo.md): Kịch bản chuẩn xác từng giây cho 13 cảnh hành động, đảm bảo demo không bao giờ bị "vỡ trận".
* 📄 [docs/PRIVACY_CHO_EM.md](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/docs/PRIVACY_CHO_EM.md): Phiên bản giải thích quyền riêng tư bằng ngôn từ thiếu nhi (NT1, NT2, NT5).
* 📄 [docs/AI_USAGE.md](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/docs/AI_USAGE.md): Kê khai sử dụng công cụ AI minh bạch và chuẩn mực học thuật.
* 📄 [docs/BaoCao.docx](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/docs/BaoCao.docx): Báo cáo thuyết minh tổng thể đồ án nộp cho Giảng viên.

---

## 4. Bộ Unit Tests & Integration Tests MINH phụ trách chạy và giải thích:
Chạy bằng lệnh: `pytest tests/integration/test_01_03_pairing_policy.py tests/integration/test_06_wipe_reports.py tests/unit/test_forbidden.py`
1. `test_01_03_pairing_policy.py`: Kiểm chứng luồng ghép đôi thiết bị tạo ra token chuẩn xác và đồng bộ chính sách giao diện.
2. `test_06_wipe_reports.py`: Kiểm chứng trẻ và phụ huynh xem cùng một bộ dữ liệu báo cáo thống kê qua API.
3. `test_forbidden.py`: Quét toàn bộ mã nguồn Dashboard để chứng minh không nhúng bất kỳ font chữ, CDN hay thư viện bên thứ ba nào từ Internet (đáp ứng Content Security Policy `'self'`).

---

## 5. Ngân hàng câu hỏi Vấn đáp "Phao cứu sinh" cho MINH:

#### ❓ Câu hỏi 1: *"Tại sao em chọn WebSocket để truyền lệnh khẩn cấp mà không dùng HTTP Polling định kỳ mỗi 5 giây?"*
> **Minh trả lời:**  
> *"Dạ thưa Thầy/Cô, việc dùng HTTP Polling liên tục có 2 nhược điểm rất lớn:  
> 1. Gây lãng phí băng thông mạng và quá tải CPU server khi hàng nghìn thiết bị liên tục gửi request rỗng dù không có lệnh nào.  
> 2. Độ trễ có thể lên tới 5 giây. Trong khi đó, yêu cầu P3 của đề bài đòi hỏi các lệnh khẩn cấp (như bố mẹ bấm khóa máy ngay hoặc duyệt thêm giờ khi con đang cần nộp bài) phải có hiệu lực tức thì.  
> Nhóm em dùng **WebSocket**: Duy trì một kết nối TCP liên tục được mã hóa TLS. Khi phụ huynh bấm duyệt, Server đẩy ngay frame dữ liệu xuống Agent qua socket đang mở, thời gian phản hồi đo được trong môi trường thử nghiệm chỉ mất **khoảng 0.04 giây**."*

#### ❓ Câu hỏi 2: *"Tại sao khi hết giờ máy không khóa ngay lập tức mà em lại làm thời gian ân hạn 60 giây và cảnh báo trước 10, 5, 1 phút?"*
> **Minh trả lời:**  
> *"Dạ thưa Thầy/Cô, đây là tiêu chí nhân văn **NT6** và yêu cầu **F1.4** của đồ án:  
> Trẻ em dùng máy tính có thể đang làm bài kiểm tra dở dang hoặc vẽ tranh trên Scratch. Nếu hệ thống đột ngột khóa màn hình hoặc tắt máy, công sức của trẻ sẽ bị mất trắng, gây ức chế tâm lý nặng nề và xung đột trong gia đình.  
> Thời gian ân hạn 60 giây kèm chuông cảnh báo rõ ràng là để trẻ có đủ thời gian bấm `Ctrl + S` lưu lại bài học, thể hiện đúng triết lý của OGK: 'Công cụ đồng hành giáo dục, không phải phần mềm trừng phạt'."*

#### ❓ Câu hỏi 3: *"Làm sao đảm bảo tính minh bạch hai chiều giữa con và bố mẹ theo yêu cầu NT5?"*
> **Minh trả lời:**  
> *"Dạ thưa Thầy/Cô, nhóm em thiết kế tính năng này ở 2 điểm cốt lõi:  
> 1. **Cùng chung số liệu:** Cả phụ huynh trên Dashboard và trẻ em trên trang 'Hôm nay em đã dùng gì' đều gọi chung một hàm sinh báo cáo `report_service.build_report`. Bố mẹ thấy con dùng app nào bao nhiêu phút thì con cũng nhìn thấy y hệt như vậy.  
> 2. **Trẻ biết ai đặt luật:** Tại trang 'Luật của em', trẻ thấy rõ tên hiển thị của người đặt luật (ví dụ: 'Mẹ đặt hạn mức 60 phút lúc 19:00 Thứ Ba'), loại bỏ hoàn toàn sự mập mờ."*

---

## 6. Nhiệm vụ của MINH trong buổi Demo trước Hội đồng:
* **Vị trí:** **Thuyết minh chính & Đạo diễn toàn buổi bảo vệ** (Đứng gần máy chiếu, cầm mic).
* **Nhiệm vụ cụ thể:**
  1. Mở đầu bằng tuyên ngôn triết lý: *"OGK là công cụ đồng hành, không phải phần mềm theo dõi lén..."*
  2. Dẫn dắt hội đồng đi qua 13 cảnh theo kịch bản: Hướng dẫn người nghe nhìn sang màn hình trái (Long thao tác phụ huynh) và màn hình phải (Bảo thao tác máy con).
  3. Nhấn mạnh với thầy cô về tốc độ tức thì của WebSocket khi Long bấm duyệt giờ và máy của Bảo lập tức mở khóa.
  4. Trình bày slide và slide kết quả 102 bài test tự động chạy xanh 100%.
  5. Đóng vai trò phân phối câu hỏi vấn đáp: Khi thầy cô hỏi vào mảng nào, Minh sẽ mở đầu tóm tắt rồi chuyển lời cho Long hoặc Bảo trả lời chi tiết.
