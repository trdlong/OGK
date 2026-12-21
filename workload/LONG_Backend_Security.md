# KẾ HOẠCH NHIỆM VỤ CÁ NHÂN — THÀNH VIÊN 1: TRẦN ĐỨC LONG
**Họ tên:** Trần Đức Long · **MSSV:** `25122078` · **Vai trò:** Kỹ sư Backend, Bảo mật & Cơ sở dữ liệu *(Backend & Security Engineer)*  
**Workload:** **33.3%** khối lượng đồ án · **Mã nguồn chính:** `server/`

---

## 1. Trọng tâm chuyên môn & Đóng góp cốt lõi
Long chịu trách nhiệm làm chủ toàn bộ **trái tim xử lý phía máy chủ (OGK-Server)**:
1. Thiết kế và vận hành toàn bộ Cơ sở dữ liệu SQLite/SQLAlchemy (15 bảng, 124 cột).
2. Xây dựng hạt nhân mật mã học (Cryptography): Mã hóa AES-256-GCM, Băm Argon2id, Ký số Ed25519, Xác thực hai yếu tố TOTP.
3. Cơ chế kiểm soát phiên đăng nhập phía máy chủ (Server-side Session) và mã bảo vệ CSRF.
4. Lập trình tác vụ nền dọn rác tự động theo hạn lưu trữ 90 ngày (Retention).
5. Hiện thực quy trình "Xóa toàn bộ dữ liệu của con tôi" 2 bước theo F3.4.

---

## 2. Danh mục File mã nguồn LONG sở hữu (Bắt buộc phải đọc và hiểu)

| Đường dẫn file | Ý nghĩa & Nghiệp vụ cốt lõi |
|---|---|
| [server/app/models/core.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/server/app/models/core.py) | **File quan trọng nhất:** Định nghĩa 15 bảng CSDL (`parents`, `children`, `devices`, `events`, `consents`, `policies`...). |
| [server/app/security/crypto.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/server/app/security/crypto.py) | Hàm mã hóa/giải mã AES-256-GCM cột nhạy cảm; hàm ký số và xác minh chữ ký Ed25519 cho chính sách. |
| [server/app/security/passwords.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/server/app/security/passwords.py) | Băm và kiểm tra mật khẩu bằng **Argon2id** (64 MiB RAM, 3 vòng, 4 luồng) qua thư viện passlib. |
| [server/app/security/totp.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/server/app/security/totp.py) | Xác thực hai yếu tố TOTP theo chuẩn RFC 6238; sinh mã QR và xác thực mã 6 chữ số. |
| [server/app/security/deps.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/server/app/security/deps.py) | **Chống lỗ hổng IDOR:** Dependency tiêm quyền `owned_child`, `owned_device` đảm bảo Phụ huynh A không truy cập được dữ liệu Phụ huynh B. |
| [server/app/jobs/retention.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/server/app/jobs/retention.py) | Tác vụ chạy ngầm định kỳ 6 giờ/lần để xóa các bản ghi quá 90 ngày (`purge_expired`). |
| [server/app/services/wipe_service.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/server/app/services/wipe_service.py) | Xử lý logic xóa toàn bộ lịch sử sử dụng của trẻ, đặt cờ `pending_wipe` và gửi lệnh xóa xuống máy con. |
| [server/data/categories.csv](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/server/data/categories.csv) | Bảng phân loại hơn 200 tên miền thuộc 6 nhóm (Giáo dục, Giải trí, Mạng xã hội, Game...). |

---

## 3. Tài liệu tài liệu kỹ thuật LONG chịu trách nhiệm:
* 📄 [docs/PRIVACY.md](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/docs/PRIVACY.md): Nắm vững từng bảng dữ liệu, chứng minh tuân thủ Luật Bảo vệ dữ liệu cá nhân `91/2025/QH15` (Điều 24; thay thế NĐ `13/2023/NĐ-CP`) và nguyên tắc Data Minimization.
* 📄 [docs/THREATMODEL.md](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/docs/THREATMODEL.md): Phần phòng thủ Server (T01 Brute force, T02 SQL Injection, T03 IDOR, T04 Stolen DB).

---

## 4. Bộ Unit Tests & Integration Tests LONG phụ trách chạy và giải thích:
Chạy bằng lệnh: `pytest tests/unit/test_server_security.py tests/unit/test_retention_audit.py tests/integration/test_05_idor.py`
1. `test_server_security.py`: Chứng minh các cột nhạy cảm trong CSDL lưu dạng AES-GCM chứ không lưu bản rõ; kiểm tra thuật toán Argon2id.
2. `test_retention_audit.py`: Kiểm chứng dữ liệu trên 90 ngày bị xóa sạch tự động; bảng audit log là chỉ-thêm (append-only), không có API sửa/xóa.
3. `test_05_idor.py`: Giả lập Phụ huynh B cố tình dùng token của mình để xem hồ sơ trẻ của Phụ huynh A và bị chặn 404/403.

---

## 5. Ngân hàng câu hỏi Vấn đáp "Phao cứu sinh" cho LONG:

#### ❓ Câu hỏi 1: *"Tại sao em không dùng SHA-256 hay MD5 để lưu mật khẩu phụ huynh mà phải dùng Argon2id?"*
> **Long trả lời:**  
> *"Dạ thưa Thầy/Cô, SHA-256 hay MD5 là các hàm băm tốc độ nhanh, được thiết kế cho kiểm tra toàn vẹn dữ liệu, không phải cho mật khẩu. Kẻ tấn công có thể dùng card đồ họa GPU để thử hàng tỷ mã băm mỗi giây (brute-force).  
> Nhóm em dùng **Argon2id** (thuật toán chiến thắng cuộc thi Password Hashing Competition). Argon2id là thuật toán 'tốn bộ nhớ' (memory-hard), mỗi lần băm phải tiêu tốn 64 MB RAM và chạy đa luồng, khiến việc tấn công vét cạn bằng GPU hoặc máy đào ASIC trở nên bất khả thi về mặt chi phí."*

#### ❓ Câu hỏi 2: *"Nếu kẻ trộm đột nhập vào máy chủ lấy trộm được file `ogk.db`, dữ liệu nào của trẻ bị lộ?"*
> **Long trả lời:**  
> *"Dạ thưa Thầy/Cô, hệ thống áp dụng cơ chế mã hóa bảo vệ nhiều lớp:  
> 1. Tên hiển thị của trẻ (`display_name`) và mã phần cứng (`fingerprint`) được mã hóa bằng **AES-256-GCM** với khóa `OGK_DATA_KEY` nằm ở biến môi trường bên ngoài CSDL, nên kẻ trộm chỉ thấy chuỗi mã hóa vô nghĩa kèm Nonce 12-byte.  
> 2. Mật khẩu lưu bằng Argon2id không thể dịch ngược.  
> 3. Token và mã OTP chỉ lưu mã băm SHA-256.  
> 4. Kẻ trộm chỉ xem được các trường phi định danh như số giây sử dụng, tên miền cấp 2 và tên tiến trình, hoàn toàn không có URL cá nhân, nội dung chat hay hình ảnh màn hình."*

#### ❓ Câu hỏi 3: *"Tại sao bảng `events` trong CSDL lại có 9 cột, trong khi đề bài F3.1 bắt buộc chỉ có đúng 7 cột dữ liệu?"*
> **Long trả lời:**  
> *"Dạ thưa Thầy/Cô, 7 cột dữ liệu nghiệp vụ của F3.1 gồm: `ts`, `device_id`, `child_id`, `type`, `subject`, `duration_sec`, `policy_id`.  
> Hai cột còn lại là **cột kỹ thuật thuần túy**:  
> - Cột `id`: Khóa chính số nguyên tự tăng để SQLAlchemy và SQLite quản lý và xóa dữ liệu hiệu quả.  
> - Cột `idem_key`: Là Idempotency Key (chuỗi UUID ngẫu nhiên do Agent sinh ra). Nhờ cột này, khi mạng chập chờn mà Agent gửi lại gói tin, Server sẽ phát hiện trùng lặp và bỏ qua, **không bao giờ đếm trùng thời gian của trẻ**."*

---

## 6. Nhiệm vụ của LONG trong buổi Demo trước Hội đồng:
* **Vị trí:** Ngồi trước laptop, phụ trách màn hình **Dashboard Phụ huynh** (nửa màn hình bên trái).
* **Thao tác thực tế:**
  1. Đăng nhập tài khoản demo `demo@ogk.lab`.
  2. Bấm "Thêm trẻ mới" -> Bật popup cam kết đồng ý (Luật `91/2025/QH15` Điều 24) -> Cuộn chuột, tick đồng ý, nhập mật khẩu để tạo mã ghép đôi 8 ký tự cho Bảo.
  3. Cài đặt chính sách hạn mức 3 phút -> Bấm Lưu (ký số Ed25519 phát hành policy).
  4. Khi Bảo gửi yêu cầu xin thêm 15 phút -> Long bấm Duyệt kèm lời nhắn: *"Bố cho 15 phút, nhớ lưu bài đấy!"*.
  5. Vào Cài đặt -> Gõ chữ `XOA DU LIEU` + mật khẩu để trình diễn tính năng xóa dữ liệu F3.4.
