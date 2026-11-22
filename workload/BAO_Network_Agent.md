# KẾ HOẠCH NHIỆM VỤ CÁ NHÂN — THÀNH VIÊN 2: BẢO
**Họ tên:** BẢO · **Vai trò:** Kỹ sư Mạng & Hệ thống Agent *(Network & Agent Systems Engineer)*  
**Workload:** **33.3%** khối lượng đồ án · **Mã nguồn chính:** `agent/`

---

## 1. Trọng tâm chuyên môn & Đóng góp cốt lõi
Bảo chịu trách nhiệm làm chủ phần **mạng máy tính chuyên sâu và hệ điều hành cấp thấp (OGK-Agent)**:
1. Xây dựng dịch vụ mạng DNS Proxy cục bộ lắng nghe gói tin UDP tại cổng 53/5353 để lọc web.
2. Cơ chế đối phó DNS-over-HTTPS (DoH) và ép buộc Google SafeSearch bằng kỹ thuật DNS CNAME rewrite.
3. Kiểm soát tiến trình Windows: Quét ứng dụng bằng `psutil`, nhận diện ứng dụng bằng mã băm **SHA-256 của file thực thi** (chống đổi tên lách luật).
4. Xây dựng cơ chế chống gian lận lùi đồng hồ Windows (`ClockGuard`) qua giờ tin cậy và `GetTickCount64`.
5. Quản lý lưu trữ cục bộ SQLite `agent.db` hỗ trợ chế độ ngoại tuyến P4 và bảo vệ token bằng Windows **DPAPI**.
6. Thực hiện và chấp bút Báo cáo kỹ thuật mạng M1–M6 (Wireshark, đo độ trễ, thử 9 kỹ thuật vượt rào).

---

## 2. Danh mục File mã nguồn BẢO sở hữu (Bắt buộc phải đọc và hiểu)

| Đường dẫn file | Ý nghĩa & Nghiệp vụ cốt lõi |
|---|---|
| [agent/ogk_agent/dns/proxy.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/dns/proxy.py) | **Hạt nhân mạng:** Socket UDP DNS Proxy, nhận truy vấn từ card mạng, đối soát bộ lọc, chuyển tiếp DNS thượng nguồn (`1.1.1.1`, `8.8.8.8`). |
| [agent/ogk_agent/dns/matcher.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/dns/matcher.py) | Tách tên miền cấp 2 bằng `tldextract`; kiểm tra danh sách cấm, ép SafeSearch (`forcesafesearch.google.com`), chặn DoH Canary Domain. |
| [agent/ogk_agent/apps/app_controller.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/apps/app_controller.py) | Quét tiến trình Windows, đối chiếu danh mục cấm theo giờ; cưỡng chế đóng ứng dụng (`proc.terminate()`) khi hết hạn mức. |
| [agent/ogk_agent/apps/hashing.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/apps/hashing.py) | Bộ đệm RAM tính mã băm SHA-256 của file `.exe`. Trẻ đổi `game.exe` thành `word.exe` vẫn bị phát hiện và đóng ngay. |
| [agent/ogk_agent/core/clock_guard.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/core/clock_guard.py) | Cơ chế chống lùi giờ máy tính: Kết hợp mốc giờ tin cậy lưu đĩa mỗi 10s và hàm `GetTickCount64` đo thời gian uptime phần cứng. |
| [agent/ogk_agent/storage/local_db.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/storage/local_db.py) | CSDL SQLite `agent.db`: Hàng đợi sự kiện ngoại tuyến `event_queue` (P4) và bộ đếm thời gian sử dụng 14 ngày. |
| [agent/ogk_agent/storage/secrets.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/storage/secrets.py) | Mã hóa file `token.bin` bằng Windows Data Protection API (DPAPI - `CryptProtectData`), tài khoản trẻ không đọc được token. |
| [agent/ogk_agent/service.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/service.py) | Windows Service chạy dưới tài khoản quyền lực cao nhất `NT AUTHORITY\LocalSystem`. |

---

## 3. Tài liệu kỹ thuật BẢO chịu trách nhiệm:
* 📄 [docs/BaoCaoKyThuatMang.pdf](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/docs/BaoCaoKyThuatMang.pdf): Báo cáo kỹ thuật mạng 6 mục bắt buộc (M1 bắt gói Wireshark, M2 TLS ghim chứng chỉ, M3 thử 9 kỹ thuật vượt rào, M4 đo đạc hiệu năng CPU/RAM/DNS, M5 rủi ro & giới hạn, M6 ma trận truy vết).
* 📄 [agent/HUONG_DAN_CAI_DICH_VU.md](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/HUONG_DAN_CAI_DICH_VU.md) và các script quản trị [install_agent_service.bat](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/install_agent_service.bat).

---

## 4. Bộ Unit Tests & Integration Tests BẢO phụ trách chạy và giải thích:
Chạy bằng lệnh: `pytest tests/unit/test_filtering.py tests/unit/test_clock_guard.py tests/integration/test_04_07_offline_pin.py`
1. `test_filtering.py`: Kiểm chứng DNS Proxy chặn chuẩn subdomain (chặn `facebook.com` thì tự động chặn luôn `m.facebook.com`); kiểm tra việc chặn app theo SHA-256 hash.
2. `test_clock_guard.py`: Giả lập chỉnh lùi đồng hồ hệ thống 2 tiếng; kiểm tra hệ thống phát hiện gian lận và ghi incident `clock_tamper`.
3. `test_04_07_offline_pin.py`: Kiểm tra Agent ngắt mạng vẫn lưu sự kiện vào hàng đợi SQLite, khi có mạng tự gửi lại mà không mất mát hoặc trùng lặp; kiểm tra ghim chứng chỉ TLS (sai cert là từ chối kết nối ngay).

---

## 5. Ngân hàng câu hỏi Vấn đáp "Phao cứu sinh" cho BẢO:

#### ❓ Câu hỏi 1: *"Cơ chế DNS Proxy của em hoạt động như thế nào? Tại sao trình duyệt con gõ facebook.com lại bị chặn?"*
> **Bảo trả lời:**  
> *"Dạ thưa Thầy/Cô, khi cài đặt, Agent cấu hình DNS của card mạng trỏ về loopback `127.0.0.1:53`.  
> 1. Khi trình duyệt gửi truy vấn UDP DNS cho `facebook.com`, module `dns/proxy.py` của Agent bắt gói tin này.  
> 2. Module `dns/matcher.py` dùng thư viện `tldextract` để lấy tên miền gốc là `facebook.com` và tra cứu với danh sách chính sách phụ huynh đặt.  
> 3. Nếu bị chặn, Agent không gửi truy vấn ra Internet mà lập tức trả về bản ghi DNS trỏ về IP của trang thông báo giải thích cục bộ, hoặc trả về `0.0.0.0`, khiến trình duyệt không thể thiết lập kết nối TCP tới server Facebook."*

#### ❓ Câu hỏi 2: *"Nếu đứa trẻ dùng trình duyệt Firefox bật sẵn tính năng DNS-over-HTTPS (DoH) để qua mặt DNS Proxy thì hệ thống xử lý thế nào?"*
> **Bảo trả lời:**  
> *"Dạ thưa Thầy/Cô, nhóm em đã xử lý DoH theo đúng khuyến nghị của chuẩn mạng:  
> 1. Agent trả về mã lỗi **NXDOMAIN** cho tên miền canary của Mozilla là `use-application-dns.net`. Khi nhận mã này, Firefox sẽ hiểu mạng nội bộ có chính sách kiểm soát và tự động tắt DoH để quay về DNS hệ thống.  
> 2. Ngoài ra, trong danh sách phân loại `categories.csv`, nhóm đã đưa toàn bộ IP và domain của các nhà cung cấp DoH phổ biến (Cloudflare DoH, Google DoH) vào danh sách chặn, đồng thời khuyến nghị áp GPO khóa DoH trong trình duyệt."*

#### ❓ Câu hỏi 3: *"Nếu đứa trẻ đổi tên file `LienMinh.exe` thành `Word.exe` thì phần mềm của em có bị lừa không?"*
> **Bảo trả lời:**  
> *"Dạ thưa Thầy/Cô, hoàn toàn không bị lừa.  
> Trong module `apps/app_controller.py`, khi phát hiện một tiến trình mới khởi chạy, Agent không chỉ nhìn vào thuộc tính `name()` mà gọi hàm `hashing.py` đọc file nhị phân trên ổ đĩa để băm mã **SHA-256**.  
> Chuỗi hash này là duy nhất đối với nội dung file thực thi. Dù trẻ có đổi tên file hay copy sang thư mục khác, chuỗi SHA-256 vẫn không đổi và trùng khớp với chữ ký của game bị cấm, Agent lập tức phát lệnh tắt tiến trình."*

---

## 6. Nhiệm vụ của BẢO trong buổi Demo trước Hội đồng:
* **Vị trí:** Ngồi trước laptop, phụ trách màn hình **Giả lập máy của con** (nửa màn hình bên phải).
* **Thao tác thực tế:**
  1. Khi Long đọc mã ghép đôi 8 ký tự, Bảo gõ mã vào cửa sổ Agent để hoàn tất ghép đôi.
  2. Bấm chuột vào biểu tượng OGK khay hệ thống, mở xem trang *"Ứng dụng này ghi nhận gì về em"*.
  3. Khi chính sách hạn mức 3 phút có hiệu lực, chờ đến cảnh báo 60 giây và chứng kiến màn hình khóa bật lên.
  4. Trình diễn đổi tên file `notepad.exe` thành `tro_choi.exe` và bật lên -> để hội đồng thấy ứng dụng bị đóng ngay lập tức.
  5. Mở trình duyệt gõ `facebook.com` -> hiển thị màn hình bị chặn thân thiện.
  6. Bấm nút "Xin thêm giờ" (chọn 15 phút, gõ lý do: *"Em cần thêm giờ nộp bài tập"*) gửi về cho phụ huynh Long duyệt.
