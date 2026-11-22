# BẢNG PHÂN BỔ CÔNG VIỆC NHÓM (WORKLOAD ASSIGNMENT) — OGK
**Môn học:** Mạng máy tính · **Khoa:** CNTT — Đại học Khoa học Tự nhiên (HCMUS)  
**Quy mô nhóm:** 03 sinh viên · **Tỷ lệ khối lượng:** Cân bằng tuyệt đối (33.3% / thành viên)

---

## 1. Kết quả bốc thăm ngẫu nhiên & Phân vai chính thức

| Thành viên | Vai trò đảm nhiệm | Khối lượng | Trọng tâm chuyên môn |
|---|---|:---:|---|
| **LONG** | **Thành viên 1: Kỹ sư Backend, Bảo mật & CSDL** *(Backend & Security Engineer)* | **33.3%** | Server FastAPI, CSDL 15 bảng, Mật mã học (Argon2id, AES-GCM, Ed25519), Phân quyền chống IDOR, Tự dọn rác 90 ngày. |
| **BẢO** | **Thành viên 2: Kỹ sư Mạng & Hệ thống Agent** *(Network & Agent Systems Engineer)* | **33.3%** | Windows Service (LocalSystem), DNS Proxy UDP, Chặn DoH, SafeSearch, Chặn app bằng SHA-256, Báo cáo kỹ thuật mạng M1–M6. |
| **MINH** | **Thành viên 3: Kỹ sư Giao diện, Thời gian thực & Tích hợp** *(Frontend & Real-time Engineer)* | **33.3%** | React TypeScript Dashboard, WebSocket 2 chiều (<0.1s), Giao diện Tray/Màn hình khóa ân hạn 60s, Kịch bản & Quay Demo. |

---

## 2. Đường dẫn đến file nhiệm vụ cá nhân chi tiết

Mỗi thành viên có một bản cẩm nang nhiệm vụ độc lập, bao gồm: danh sách file code sở hữu, tài liệu phụ trách, bộ test tự động sở hữu, ngân hàng câu hỏi vấn đáp "phao cứu sinh", và thao tác trong buổi Demo:

1. 📘 [Nhiệm vụ của LONG — Backend & Security](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/workload/LONG_Backend_Security.md)
2. 📗 [Nhiệm vụ của BẢO — Network & Agent Systems](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/workload/BAO_Network_Agent.md)
3. 📙 [Nhiệm vụ của MINH — Frontend & Realtime](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/workload/MINH_Frontend_Realtime.md)

---

## 3. Ma trận trách nhiệm (RACI Matrix) theo tiêu chuẩn F / NT / P / M

* **R (Responsible):** Người chịu trách nhiệm chính thực hiện và trả lời chất vấn.
* **A (Accountable):** Người chịu trách nhiệm phê duyệt / tích hợp luồng.
* **C (Consulted):** Người phối hợp kỹ thuật.
* **I (Informed):** Người nắm thông tin để nối luồng.

| Hạng mục / Yêu cầu đề bài | LONG (Backend) | BẢO (Agent/Mạng) | MINH (Frontend/Demo) |
|---|:---:|:---:|:---:|
| **F1: Quản lý thời gian & Quota** (Hạn mức, đếm giờ, ngân sách nhóm) | C | **R** | A |
| **F2: Lọc ứng dụng & Lọc Web** (DNS proxy, chặn tên miền, băm SHA-256) | C | **R** | I |
| **F3: Báo cáo & Quyền riêng tư** (Lược đồ sự kiện 7 cột, 90 ngày, xóa dữ liệu) | **R** | C | A |
| **F4: Quản trị & Đồng bộ** (Phiên bản chính sách, ký số, gỡ cài đặt) | **R** | A | C |
| **F5: Bảo mật hệ thống** (Argon2id, TOTP, Access/Refresh token, DPAPI, ACL) | **R** | A | I |
| **NT1–NT6: Tính nhân văn & Minh bạch** (Trang của em, xin thêm giờ, số 111) | I | C | **R** |
| **P1–P5: Giao thức mạng & Ngoại tuyến** (Ghép đôi OTP, WebSocket, Hàng đợi P4) | A | C | **R** |
| **M1–M6: Báo cáo kỹ thuật mạng** (Wireshark, đo độ trễ M4, 9 kỹ thuật vượt rào) | I | **R** | C |
| **Demo & Vấn đáp trước Hội đồng** (Điều phối 13 cảnh kịch bản, quay video) | C | C | **R** |

---

## 4. Kịch bản phối hợp "Bọc lót" khi vấn đáp (Phản xạ 3 người)

Khi giảng viên hỏi về một **luồng liên thông từ đầu đến cuối**, 3 bạn sẽ tiếp lời nhau theo vòng khép kín:

```
[BƯỚC 1: BÊN NGOÀI - GIAO DIỆN]
MINH: "Dạ thưa Thầy/Cô, ở phía người dùng, phụ huynh thao tác trên React Dashboard... hoặc trẻ thao tác trên Tray..."
          │
          ▼
[BƯỚC 2: TRUNG TÂM - XỬ LÝ SERVER]
LONG: "Dạ tiếp theo ở phía Server, FastAPI tiếp nhận request, kiểm tra CSRF và quyền IDOR, ký số Ed25519 và lưu CSDL..."
          │
          ▼
[BƯỚC 3: MÁY CON - THỰC THI MẠNG]
BẢO:  "Dạ cuối cùng ở phía Agent, máy con nhận lệnh qua WebSocket/DNS, kiểm tra hash SHA-256/chữ ký và thực thi khóa/mở ngay lập tức!"
```

Tuyệt đối không một thành viên nào bị "bỏ rơi" trong suốt buổi bảo vệ đồ án!
