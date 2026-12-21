# KẾ HOẠCH NHIỆM VỤ CÁ NHÂN — THÀNH VIÊN 2: NGUYỄN GIA BẢO
**Họ tên:** Nguyễn Gia Bảo · **MSSV:** `25122062` · **Vai trò:** Kỹ sư Mạng & Hệ thống Agent *(Network & Agent Systems Engineer)*  
**Workload:** **33.3%** khối lượng đồ án · **Mã nguồn chính:** `agent/`

---

## 1. Trọng tâm chuyên môn & Đóng góp cốt lõi
Bảo chịu trách nhiệm làm chủ phần **mạng máy tính chuyên sâu và hệ điều hành cấp thấp (OGK-Agent)**:
1. Xây dựng dịch vụ mạng DNS Proxy cục bộ lắng nghe gói tin **UDP + TCP** tại `127.0.0.1:53` (chế độ service) hoặc `:5353` (chế độ dev, dự phòng `:15353`) để lọc web theo tên miền và tên miền con.
2. Đối phó DNS-over-HTTPS (DoH) qua 3 lớp (trả `NXDOMAIN` cho canary `use-application-dns.net` và 16 điểm cuối DoH phổ biến, khóa DoH bằng Registry trong `tools/browser_policy.bat`, chặn DoT cổng `853` và DNS công cộng cổng `53` bằng Windows Firewall trong `tools/dns_config.ps1`) và cưỡng chế SafeSearch (Google, Bing, YouTube, DuckDuckGo) bằng cách phân giải trực tiếp bản ghi `A` của tên máy an toàn (ví dụ `forcesafesearch.google.com`) và trả `AAAA` rỗng.
3. Kiểm soát tiến trình Windows: Quét ứng dụng mỗi 2 giây bằng `psutil`, nhận diện ứng dụng bằng mã băm **SHA-256 của file thực thi** (có cache RAM theo `(đường dẫn, kích thước, mtime)` để chống đổi tên lách luật).
4. Xây dựng cơ chế chống gian lận lùi đồng hồ Windows (`ClockGuard`) bằng đồng hồ đơn điệu `time.monotonic()`, kết hợp mốc giờ tin cậy lưu đĩa mỗi 10 giây (`last_trusted_ts`) và giờ máy chủ mỗi heartbeat 60 giây (đo thêm thời gian nhàn rỗi chuột/phím ở Tray bằng `GetLastInputInfo` + `GetTickCount`).
5. Quản lý lưu trữ cục bộ SQLite `agent.db` (bảng `kv`, hàng đợi sự kiện ngoại tuyến `event_queue` với `idem_key` chống trùng theo P4, và bảng `usage` 14 ngày), bảo vệ token bằng Windows **DPAPI**, và ghim chứng chỉ TLS (SPKI SHA-256).
6. Thực hiện và chấp bút Báo cáo kỹ thuật mạng M1–M6 (Wireshark, so sánh 4 phương án lọc web, 9 kỹ thuật vượt rào, đo độ trễ/CPU/RAM, 3 kịch bản lỗi, chống chỉnh đồng hồ).

---

## 2. Danh mục File mã nguồn BẢO sở hữu (Bắt buộc phải đọc và hiểu)

| Đường dẫn file | Ý nghĩa & Nghiệp vụ cốt lõi |
|---|---|
| [agent/ogk_agent/dns/proxy.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/dns/proxy.py) | **Hạt nhân mạng:** Socket UDP + TCP DNS Proxy (`127.0.0.1:53` hoặc `5353`/`15353`), nhận truy vấn, trả `A 127.0.0.1` / `AAAA ::1` khi chặn, trả `NXDOMAIN` cho DoH, phân giải bản ghi `A` máy an toàn cho SafeSearch, chuyển tiếp & cache TTL lên DNS thượng nguồn (`1.1.1.1`, `8.8.8.8`). |
| [agent/ogk_agent/dns/matcher.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/dns/matcher.py) | Chuẩn hóa tên miền (IDN → punycode), áp dụng thứ tự ưu tiên luật (Canary DoH → Server OGK → NT6 an toàn → Tạm nghỉ → Allow/Block của phụ huynh → DoH endpoints → 6 nhóm phân loại → SafeSearch). |
| [agent/ogk_agent/dns/categories.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/dns/categories.py) | Khớp hậu tố nhãn (`label_suffixes`), tra bảng phân loại 6 nhóm, và rút tên miền cấp 2 bằng `tldextract` (tắt tải mạng, dùng snapshot cục bộ theo C3). |
| [agent/ogk_agent/dns/doh.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/dns/doh.py) & [safesearch.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/dns/safesearch.py) | Danh sách canary `use-application-dns.net`, 16 điểm cuối DoH (`DOH_ENDPOINTS`) và bảng ánh xạ máy chủ SafeSearch (`forcesafesearch.google.com`, `strict.bing.com`, `restrict.youtube.com`, `safe.duckduckgo.com`). |
| [agent/ogk_agent/dns/blockpage.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/dns/blockpage.py) | Máy chủ HTTP cục bộ (`127.0.0.1:80` / `:8081`) hiển thị trang giải thích thân thiện khi web HTTP bị chặn (chỉ đọc header `Host`, không log URL). |
| [agent/ogk_agent/apps/app_controller.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/apps/app_controller.py) | Quét tiến trình Windows bằng `psutil`, bảo vệ tiến trình hệ thống (`PROTECTED`, trừ trường hợp giả mạo nằm ngoài `System32`/`SysWOW64`/`SystemApps`), đối chiếu luật chặn & ngân sách nhóm; cưỡng chế đóng ứng dụng bằng `proc.kill()`. |
| [agent/ogk_agent/apps/hashing.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/apps/hashing.py) | Bộ đệm RAM `HashCache` tính SHA-256 theo khóa `(đường dẫn, kích thước, mtime)`. Đổi `game.exe` thành `word.exe` hay `notepad.exe` vẫn bị nhận diện đúng và đóng ngay. |
| [agent/ogk_agent/core/clock_guard.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/core/clock_guard.py) | Cơ chế chống lùi giờ máy tính: Kết hợp đồng hồ đơn điệu `time.monotonic()`, mốc giờ tin cậy lưu đĩa mỗi 10s (`last_trusted_ts`) và giờ máy chủ mỗi heartbeat; chênh > 120s ghi sự cố `clock_tamper`. |
| [agent/ogk_agent/storage/local_db.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/storage/local_db.py) | CSDL SQLite `agent.db` (WAL + RLock): bảng `kv`, hàng đợi sự kiện ngoại tuyến `event_queue` (P4, chống trùng `idem_key`), và bảng `usage` lưu bộ đếm thời gian 14 ngày. |
| [agent/ogk_agent/storage/secrets.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/storage/secrets.py) | Mã hóa file `token.bin` bằng Windows Data Protection API (DPAPI - `CryptProtectData`, cờ `CRYPTPROTECT_LOCAL_MACHINE` ở chế độ service), tài khoản trẻ không đọc hay chép sang máy khác được. |
| [agent/ogk_agent/sync/pinning.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/sync/pinning.py) | Ghim chứng chỉ TLS (SPKI SHA-256) trong `open_pinned_socket` / `PinnedHTTPSConnection`: từ chối kết nối trước khi gửi bất kỳ byte nào nếu chứng chỉ máy chủ sai pin (`PinMismatch`). |
| [agent/ogk_agent/service.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/service.py) & [platform/windows_impl.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/ogk_agent/platform/windows_impl.py) | Windows Service `OGKAgent` chạy dưới `NT AUTHORITY\LocalSystem` (Session 0), khởi chạy Tray UI trong phiên người dùng bằng `WTSQueryUserToken` + `CreateProcessAsUser`, xử lý F5.9 (`os._exit(3)` để SCM restart sau 1 phút nếu mất icon khay quá 60s). |

---

## 3. Tài liệu kỹ thuật BẢO chịu trách nhiệm:
* 📄 [docs/BaoCaoKyThuatMang.pdf](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/docs/BaoCaoKyThuatMang.pdf) (dựng từ [docs/src/BaoCaoKyThuatMang.html](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/docs/src/BaoCaoKyThuatMang.html)): Báo cáo kỹ thuật mạng 6 mục bắt buộc (M1 bắt gói Wireshark, M2 so sánh 4 phương án lọc web, M3 thử 9 kỹ thuật vượt rào, M4 đo đạc hiệu năng CPU/RAM/DNS/độ trễ chính sách, M5 3 kịch bản lỗi, M6 đồng bộ thời gian & chống chỉnh đồng hồ).
* 📄 [agent/HUONG_DAN_CAI_DICH_VU.md](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/agent/HUONG_DAN_CAI_DICH_VU.md) và các script quản trị [install_agent_service.bat](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/install_agent_service.bat), [tools/dns_config.ps1](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/tools/dns_config.ps1), [tools/browser_policy.bat](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/tools/browser_policy.bat).

---

## 4. Bộ Unit Tests & Integration Tests BẢO phụ trách chạy và giải thích:
Chạy bằng lệnh:
```bash
pytest tests/unit/test_filtering.py tests/unit/test_time_rules.py tests/integration/test_04_07_offline_pin.py
```
1. [test_filtering.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/tests/unit/test_filtering.py): Kiểm chứng DNS Proxy khớp chuẩn theo hậu tố nhãn (chặn `facebook.com` tự động chặn `m.facebook.com`, không chặn nhầm `notfacebook.com`), NT6 luôn ưu tiên trước mọi luật chặn, SafeSearch, DoH canary `NXDOMAIN`, rút tên miền cấp 2 bằng `tldextract`; kiểm tra chặn app đổi tên bằng SHA-256, bảo vệ tiến trình hệ thống và `taskmgr.exe`, và quy định F5.9 không thu thập khi thiếu icon khay.
2. [test_time_rules.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/tests/unit/test_time_rules.py): Kiểm chứng hạn mức ngày thường/cuối tuần, lịch `7×48`, đếm giờ khi active/idle, cảnh báo `10/5/1` phút và ân hạn 60 giây; giả lập chỉnh lùi đồng hồ 3 tiếng (cả lúc đang chạy, qua nửa đêm và qua lần khởi động lại) để kiểm tra `ClockGuard` không cho reset quota và ghi sự cố `clock_tamper`.
3. [test_04_07_offline_pin.py](file:///home/gbaonguyen/working-space/school_projects/computer_network/OGK/tests/integration/test_04_07_offline_pin.py): Kiểm tra Agent khi server ngừng/mất mạng vẫn đếm giờ, áp chính sách cache và lưu 5 sự kiện vào hàng đợi SQLite `event_queue`, khi có mạng gửi bù đầy đủ và server nhận diện `duplicate` qua `idem_key` nếu gửi trùng; kiểm tra ghim chứng chỉ TLS SPKI (sai pin ném `PinMismatch` từ chối kết nối trước khi gửi request).

---

## 5. Ngân hàng câu hỏi Vấn đáp "Phao cứu sinh" cho BẢO:

#### ❓ Câu hỏi 1: *"Cơ chế DNS Proxy của em hoạt động như thế nào? Tại sao trình duyệt con gõ facebook.com lại bị chặn?"*
> **Bảo trả lời:**  
> *"Dạ thưa Thầy/Cô, khi cài đặt ở chế độ Service, script cấu hình DNS của card mạng trỏ về loopback `127.0.0.1:53` (chế độ dev dùng `:5353` hoặc `:15353`).  
> 1. Khi trình duyệt gửi truy vấn DNS cho `www.facebook.com`, module `dns/proxy.py` (lắng nghe cả UDP và TCP) nhận gói tin và chuẩn hóa tên miền.  
> 2. Module `dns/matcher.py` đối chiếu theo thứ tự ưu tiên bằng cách khớp hậu tố nhãn (`label_suffixes` trong `dns/categories.py`), ví dụ `www.facebook.com` khớp với `facebook.com` thuộc nhóm `social` trong chính sách đã ký của phụ huynh.  
> 3. Vì bị chặn, Agent không gửi truy vấn ra DNS thượng nguồn (`1.1.1.1`/`8.8.8.8`) mà trả ngay bản ghi `A 127.0.0.1` (và `AAAA ::1`, TTL 30s). Với HTTP, trình duyệt mở `127.0.0.1:80` gặp trang giải thích cục bộ (`dns/blockpage.py`); với HTTPS, trình duyệt báo lỗi chứng chỉ do OGK không giải mã TLS (NT2), đồng thời Tray UI bật thông báo giải thích lý do và ai đặt luật kèm nút báo chặn nhầm."*

#### ❓ Câu hỏi 2: *"Nếu đứa trẻ dùng trình duyệt Firefox/Chrome bật sẵn tính năng DNS-over-HTTPS (DoH) để qua mặt DNS Proxy thì hệ thống xử lý thế nào?"*
> **Bảo trả lời:**  
> *"Dạ thưa Thầy/Cô, nhóm em xử lý DoH theo mô hình 3 lớp:  
> 1. Agent trả mã lỗi **NXDOMAIN** cho tên miền canary của Mozilla là `use-application-dns.net`. Theo chuẩn của Mozilla, Firefox nhận mã này sẽ hiểu mạng nội bộ có kiểm soát DNS và tự tắt DoH mặc định.  
> 2. Trong `dns/doh.py`, nhóm đã khai báo 16 điểm cuối DoH phổ biến (như `dns.google`, `cloudflare-dns.com`, `dns.quad9.net`...) để `matcher.py` trả `NXDOMAIN` trực tiếp nếu trình duyệt truy vấn qua tên miền.  
> 3. Khi cài đặt Service, script `tools/browser_policy.bat` ghi chính sách Registry tắt DoH cho Chrome, Edge và Firefox (`Enabled=0, Locked=1`), đồng thời `tools/dns_config.ps1` thêm quy tắc Windows Firewall chặn outbound TCP cổng `853` (DNS-over-TLS) và cổng `53` tới các IP DNS công cộng phổ biến (`8.8.8.8`, `1.1.1.1`...)."*

#### ❓ Câu hỏi 3: *"Nếu đứa trẻ đổi tên file `LienMinh.exe` thành `Word.exe` hoặc `notepad.exe` thì phần mềm của em có bị lừa không?"*
> **Bảo trả lời:**  
> *"Dạ thưa Thầy/Cô, hoàn toàn không bị lừa.  
> Trong module `apps/app_controller.py`, mỗi 2 giây khi quét tiến trình bằng `psutil`, Agent gọi `HashCache` (`apps/hashing.py`) để tính mã băm **SHA-256** của file `.exe` trên đĩa (có cache trong RAM theo bộ khóa `(đường dẫn, kích thước, mtime)` để không tốn CPU).  
> - Đối với luật chặn, dù đổi tên file hay chép sang thư mục khác (kể cả đổi thành tên hệ thống như `notepad.exe` hay `python.exe` nằm ngoài `C:\Windows\System32`), chuỗi SHA-256 của nội dung nhị phân vẫn không đổi nên khớp luật và bị `proc.kill()` ngay.  
> - Đối với luật cho phép có gắn SHA-256, `AppRules` bắt buộc phải khớp đúng mã băm (`require_hash=True`), nên game đổi tên thành `notepad.exe` cũng không lọt vào danh sách cho phép."*

---

## 6. Nhiệm vụ của BẢO trong buổi Demo trước Hội đồng:
* **Vị trí:** Ngồi trước laptop, phụ trách màn hình **Giả lập máy của con** (nửa màn hình bên phải).
* **Thao tác thực tế:**
  1. Khi Long đọc mã ghép đôi 8 ký tự, Bảo gõ mã vào cửa sổ Agent để hoàn tất ghép đôi.
  2. Bấm chuột vào biểu tượng OGK khay hệ thống, mở xem trang *"Ứng dụng này ghi nhận gì về em"*.
  3. Khi chính sách hạn mức 3 phút có hiệu lực, chờ đến cảnh báo mốc 1 phút, hết giờ vào 60 giây ân hạn và chứng kiến màn hình khóa bật lên.
  4. Trình diễn đổi tên file `notepad.exe` thành `tro_choi.exe` và bật lên -> để hội đồng thấy ứng dụng bị đóng ngay lập tức.
  5. Mở trình duyệt gõ `facebook.com` -> hiển thị thông báo/màn hình bị chặn thân thiện.
  6. Bấm nút "Xin thêm giờ" (chọn 15 phút, gõ lý do: *"Em cần thêm giờ nộp bài tập"*) gửi về cho phụ huynh Long duyệt.
