# KẾ HOẠCH NHIỆM VỤ CÁ NHÂN — THÀNH VIÊN 3: LÊ QUANG MINH
**Họ tên:** Lê Quang Minh · **MSSV:** `25122052` · **Vai trò:** Kỹ sư Giao diện, Thời gian thực & Tích hợp *(Frontend, Real-time & Integration Engineer)*  
**Workload:** **33.3%** khối lượng đồ án · **Mã nguồn chính:** `dashboard/` + Kênh WebSocket (`sync/ws_client.py`, `ws_hub.py`, `routers/device.py::device_ws`) + Tray UI & Local IPC (`tray/`, `ipc/local_api.py`)

---

## 1. Trọng tâm chuyên môn & Đóng góp cốt lõi
Minh chịu trách nhiệm làm chủ **bộ mặt sản phẩm, trải nghiệm người dùng, tính minh bạch với trẻ và giao tiếp thời gian thực**:
1. Xây dựng toàn bộ ứng dụng web Single Page Application (SPA) bằng **React 19 (`19.3.1`), TypeScript, Vite (`8.3.8`), Recharts (`3.10.1`)** và hệ thống **CSS Design Tokens thuần** (`tokens.css` + `app.css`, bảng màu xanh dương sáng/tối QĐ21, tương phản đạt chuẩn WCAG AA, vùng chạm ≥ 44 px, hoàn toàn **không dùng CDN hay font tải ngoài** theo C3) với Hash Router gọn nhẹ tự viết (`router.ts`).
2. Thiết kế và vận hành kênh giao tiếp thời gian thực hai chiều **WebSocket bảo mật (WSS)** giữa Server và Agent (`device_ws` ↔ `WebSocketHub` ↔ `WsClient`): kiểm tra ghim chứng chỉ SPKI **trước khi gửi token** (`type: "auth"`), làm mới token nhanh khi `4401`, giữ độ trễ lệnh khẩn cấp (P3: khóa ngay, mở khóa, cộng giờ) đo thực tế ở mức **p50 ≈ 30 ms, p95 ≈ 32 ms, max 35 ms** (30/30 mẫu, yêu cầu đề < 5 giây) và áp chính sách mới **p50 ≈ 71 ms** (yêu cầu ≤ 60 giây).
3. Xây dựng giao diện Client phía trẻ em bằng **`pystray` + `customtkinter`**: biểu tượng khay luôn hiện đổi màu theo trạng thái (F5.9), cửa sổ **"Màn hình của em"** (`windows/home.py`), màn hình khóa toàn màn hình (`windows/lock.py`) có số cứu trợ **111–115** và chế độ cửa sổ giả lập cho demo một máy (QĐ17), cảnh báo `10/5/1` phút + ân hạn 60 giây, cùng API giao tiếp liên tiến trình cục bộ **Local IPC** tại `127.0.0.1:47913` có xác thực `X-OGK-Token` trong thư mục `ipc/tray_token` và giới hạn tần suất (sliding window) chống spam yêu cầu.
4. Hiện thực các nguyên tắc nhân văn **NT1–NT6**: "Tiếng nói của trẻ" (NT3: Xin thêm giờ 15/30 phút, Báo chặn nhầm — duyệt trực tiếp ngay trên thẻ Tổng quan hoặc trang Yêu cầu kèm lời nhắn bắt buộc), "Minh bạch hai chiều" (NT5: Trẻ và phụ huynh xem cùng bộ báo cáo qua `report_service.build_report` trên 2 cookie phiên tách biệt `ogk_session` / `ogk_child_session`), trang *"Luật của em và ai đã đổi"* không hiện mã thô.
5. Tự kiểm tra chất lượng giao diện qua **7 vòng chụp ảnh tự động** (109 ảnh ở 360 / 768 / 1280 px, sáng & tối — **0 lỗi console, 0 yêu cầu mạng ra ngoài, 0 cuộn ngang**), đạo diễn kịch bản Demo [KichBanDemo.md](../demo/KichBanDemo.md), quay video demo 5–7 phút và hoàn thiện báo cáo chính [BaoCao.docx](../docs/BaoCao.docx).

---

## 2. Danh mục File mã nguồn MINH sở hữu (Đối chiếu đúng kho mã thực tế)

| Đường dẫn file | Ý nghĩa & Nghiệp vụ cốt lõi |
|---|---|
| [dashboard/src/App.tsx](../dashboard/src/App.tsx) & [router.ts](../dashboard/src/router.ts) | Điều hướng Hash Router tự viết, phân tách giao diện phụ huynh (`parent`/`admin`) và trang của trẻ (`child-view`), ẩn/hiện bộ chọn trẻ theo ngữ cảnh trang, chuyển giao diện sáng/tối. |
| [dashboard/src/pages/Overview.tsx](../dashboard/src/pages/Overview.tsx) | **Màn hình Tổng quan:** Thẻ từng trẻ (vòng tròn tiến độ quota, trạng thái thiết bị trực tuyến/ngoại tuyến không tự mâu thuẫn), **duyệt nhanh yêu cầu đang chờ ngay trên thẻ**, nút lệnh khẩn Khóa ngay / Mở khóa / +15 phút kèm poll xác nhận WebSocket tức thì hiển thị độ trễ thực tế. |
| [dashboard/src/pages/TimePage.tsx](../dashboard/src/pages/TimePage.tsx) & [components/ScheduleGrid.tsx](../dashboard/src/components/ScheduleGrid.tsx) | Hạn mức ngày thường/cuối tuần, **lịch tuần 7×48** chia 4 khung buổi (Đêm/Sáng/Chiều/Tối) kèm tổng giờ mỗi ngày, kéo chuột/bàn phím/giao diện ngày cho điện thoại, mẫu nhanh, nhắc nghỉ mắt 20-20-20 (F3.7) và cấu hình hết hạn ngoại tuyến (P5). |
| [dashboard/src/pages/Requests.tsx](../dashboard/src/pages/Requests.tsx) & [components/DecideRequestModal.tsx](../dashboard/src/components/DecideRequestModal.tsx) | Hộp thư yêu cầu của con (Xin thêm giờ / Báo chặn nhầm) và hộp thoại duyệt dùng chung, bắt buộc nhập lời nhắn phản hồi theo NT3. |
| [dashboard/src/child/ChildApp.tsx](../dashboard/src/child/ChildApp.tsx) | **Giao diện dành riêng cho trẻ (`child-view`):** Đăng nhập bằng mã ngắn hạn sau dấu `#`, 4 trang *"Hôm nay em đã dùng gì"* (cùng số liệu với phụ huynh + "Hôm nay em còn"), *"Luật của em và ai đã đổi"*, *"Nhiệm vụ"* và *"Ứng dụng này ghi nhận gì về em"*. |
| [dashboard/src/styles/tokens.css](../dashboard/src/styles/tokens.css) & [app.css](../dashboard/src/styles/app.css) | Hệ thống Design Tokens (màu xanh dương sáng/tối QĐ21, font Be Vietnam Pro & Nunito đóng gói qua `@fontsource`, mobile-first từ 360 px, tương phản WCAG AA). |
| [agent/ogk_agent/sync/ws_client.py](../agent/ogk_agent/sync/ws_client.py) | **Kênh WebSocket Client (P3):** Kết nối TCP ưu tiên IPv4, kiểm pin SPKI `check_pin()` trước khi gửi `{"type": "auth"}`, nhận tức thì `command` (`lock`, `unlock`, `add_time`, `wipe`, `request_update`) và `policy_update`, gửi `ack`, tự làm mới token khi `4401` và backoff 1→30 s khi mất mạng. |
| [server/app/routers/device.py](../server/app/routers/device.py) (`device_ws`) & [services/ws_hub.py](../server/app/services/ws_hub.py) | **Kênh WebSocket Server:** Xác thực thông điệp `type="auth"`, giữ danh sách socket đang mở theo `device_id`, đẩy lệnh từ luồng đồng bộ sang vòng lặp asyncio bằng `run_coroutine_threadsafe`, kiểm lại token mỗi 30 giây và đóng `4401` nếu thiết bị bị gỡ. |
| [agent/ogk_agent/tray/tray_app.py](../agent/ogk_agent/tray/tray_app.py) & [windows/home.py](../agent/ogk_agent/tray/windows/home.py) | Ứng dụng Khay hệ thống (`pystray` + `customtkinter`), nhịp tim 5 giây báo `icon_visible`/`idle_sec`/`session_locked` (F5.9, F1.3), cửa sổ **"Màn hình của em"** cập nhật mỗi giây. |
| [agent/ogk_agent/tray/windows/lock.py](../agent/ogk_agent/tray/windows/lock.py) & [windows/request.py](../agent/ogk_agent/tray/windows/request.py) | Màn hình khóa toàn màn hình (hoặc cửa sổ giả lập ở chế độ dev — QĐ17) hiện lý do, giờ mở lại (`unlock_text`), nút *"Xin bố mẹ thêm giờ"* và 5 số khẩn cấp **111–115**; các cửa sổ Xin thêm giờ, Báo chặn nhầm và Phản hồi của bố mẹ. |
| [agent/ogk_agent/ipc/local_api.py](../agent/ogk_agent/ipc/local_api.py) | HTTP server cục bộ tại `127.0.0.1:47913` xác thực `X-OGK-Token` lưu riêng trong `ipc/tray_token`, chỉ mở thao tác mức quyền của trẻ, có giới hạn tần suất (10 lần/60 s) cho `/requests/*` và `/pair`. |

---

## 3. Tài liệu kỹ thuật MINH chịu trách nhiệm
* 📄 [demo/KichBanDemo.md](../demo/KichBanDemo.md): Kịch bản chuẩn xác cho 13 cảnh hành động (5–7 phút), phân vai rõ Minh/Long/Bảo, hỗ trợ cả demo một máy (`demo_web.bat`) lẫn máy ảo.
* 📄 [docs/PRIVACY_CHO_EM.md](../docs/PRIVACY_CHO_EM.md): Phiên bản giải thích quyền riêng tư bằng ngôn từ học sinh tiểu học (NT1, NT2, NT5, NT6 — đồng bộ 100% với `ChildApp.tsx::Privacy`).
* 📄 [docs/AI_USAGE.md](../docs/AI_USAGE.md): Kê khai minh bạch công cụ AI, phần AI sinh và bảng kiểm chứng thực tế của nhóm.
* 📄 [docs/BaoCao.docx](../docs/BaoCao.docx) (dựng tự động từ [tools/build_baocao.py](../tools/build_baocao.py)): Báo cáo thuyết minh tổng thể đồ án nộp cho Giảng viên.
* 📄 [docs/screenshots/DANH_GIA.md](../docs/screenshots/DANH_GIA.md): Nhật ký tự đánh giá giao diện qua 7 vòng chụp ảnh tự động (`tools/screenshot_ui.py` & `tools/screenshot_tray.py`).

---

## 4. Bộ Unit Tests & Integration Tests MINH phụ trách chạy và giải thích
Chạy trực tiếp phần test của Minh:
```powershell
$env:PYTHONUTF8="1"
.venv\Scripts\python -m pytest -v tests/integration/test_01_03_sync.py tests/integration/test_06_wipe_reports.py tests/unit/test_forbidden.py tests/unit/test_minh_realtime_ipc.py
```
Hoặc chạy toàn bộ **176 bài test** (105 unit + 71 tích hợp): `run_tests.bat`.

1. **[test_01_03_sync.py](../tests/integration/test_01_03_sync.py):** Kiểm chứng luồng P1–P3 trên server TLS thật + agent thật: ghép đôi tạo bản ghi đồng ý, đổi chính sách đẩy qua WebSocket (`≈ 0,07 s`), lệnh khẩn khóa/cộng giờ/mở khóa (`≈ 0,02 s`, < 5 giây), đường dự phòng heartbeat khi mất WS và từ chối chính sách bị sửa chữ ký.
2. **[test_06_wipe_reports.py](../tests/integration/test_06_wipe_reports.py):** Kiểm chứng xóa đồng bộ server + cache agent (F3.4), trẻ và phụ huynh xem **cùng một bộ số liệu báo cáo** qua `report_service.build_report` (NT5), và xuất CSV UTF-8 BOM + PDF nhúng phông Be Vietnam Pro (F3.6).
3. **[test_forbidden.py](../tests/unit/test_forbidden.py):** Quét toàn bộ `agent/`, `server/`, `tools/` (bằng AST), `dashboard/src` và bản build `dashboard/dist` để chứng minh không có API giám sát bị cấm (C1–C2), không nhúng tài nguyên/CDN/font ngoài (C3), và không commit bí mật.
4. **[test_minh_realtime_ipc.py](../tests/unit/test_minh_realtime_ipc.py):** Kiểm chứng bảo mật `LocalApiServer` (từ chối sai `X-OGK-Token` 401, không bóp băng thông `/status` và `/tray/beat` cho F5.9, giới hạn tần suất 429 cho `/requests/*`, kiểm hợp lệ 15/30 phút), `WsClient` tự làm mới token và nối lại nhanh sau `4401`, và luồng duyệt yêu cầu NT3 bắt buộc lời nhắn.
5. **Kiểm chứng đầu cuối tiến trình thật:** `.venv\Scripts\python tools\e2e_demo_check.py` (chạy server + agent dev thành 2 tiến trình thật: quota 3 phút → cảnh báo → ân hạn 60 s → khóa → xin thêm giờ → duyệt → mở khóa < 5 s, ghi vào `tests/results/e2e_demo.txt`).

---

## 5. Ngân hàng câu hỏi Vấn đáp "Phao cứu sinh" cho MINH

#### ❓ Câu hỏi 1: *"Tại sao em chọn WebSocket để truyền lệnh khẩn cấp mà không dùng HTTP Polling định kỳ mỗi 5 giây?"*
> **Minh trả lời:**  
> *"Dạ thưa Thầy/Cô, nếu chỉ dùng HTTP Polling định kỳ sẽ có 2 nhược điểm lớn:  
> 1. Gây lãng phí băng thông và tải server khi nhiều thiết bị liên tục gửi request rỗng lúc không có lệnh.  
> 2. Độ trễ trung bình lên tới nửa chu kỳ (hoặc toàn bộ chu kỳ 5–60 giây). Trong khi đó yêu cầu P3/F4.2 đòi hỏi lệnh khẩn cấp (khóa ngay, mở khóa, cộng thêm giờ) phải có hiệu lực dưới 5 giây.  
> Nhóm em dùng **WebSocket trên TLS (`wss://.../api/v1/device/ws`)** kết hợp `WebSocketHub` (`ws_hub.py`) dùng `run_coroutine_threadsafe` để đẩy lệnh tức thì từ luồng HTTP sang kết nối socket đang mở. Khi nhận lệnh, agent đánh thức ngay vòng lặp quyết định và gửi lại `ack`. Đo thực nghiệm M4 với 30 mẫu (`tests/results/m4/policy_latency_summary.md`), độ trễ lệnh Khóa ngay đạt **p50 = 30,13 ms (max 35,06 ms)**, Mở khóa **p50 = 30,24 ms**, và áp chính sách mới **p50 = 71,15 ms** (0/30 mẫu quá hạn). Nếu WebSocket bị rớt mạng, agent tự nối lại theo backoff 1→30 giây và lệnh vẫn đến qua đường dự phòng heartbeat 60 giây."*

#### ❓ Câu hỏi 2: *"Tại sao khi hết giờ máy không khóa ngay lập tức mà có cảnh báo 10/5/1 phút và ân hạn 60 giây?"*
> **Minh trả lời:**  
> *"Dạ thưa Thầy/Cô, đây là yêu cầu F1.4 gắn liền với triết lý nhân văn của OGK: trẻ em có thể đang làm bài kiểm tra trực tuyến hoặc lập trình Scratch. Nếu khóa đột ngột sẽ làm mất công sức và gây căng thẳng trong gia đình. Vì vậy `core/enforcer.py` phát cảnh báo ở các mốc 10, 5, 1 phút, rồi chuyển sang trạng thái `grace` hiện cửa sổ đếm ngược 60 giây (`GraceWindow`) để trẻ bấm `Ctrl+S` lưu bài. Còn khi hết khung giờ lịch tuần (F1.2) hoặc phụ huynh bấm Khóa ngay, hệ thống khóa ngay trong vòng 5 giây. Trên màn hình khóa (`tray/windows/lock.py`), nhóm luôn hiển thị rõ lý do, giờ mở lại theo lịch, nút 'Xin bố mẹ thêm giờ' và 5 số cứu trợ **111–115** (NT6), tuyệt đối không chặn `Ctrl+Alt+Del` hay `Win+L`."*

#### ❓ Câu hỏi 3: *"Làm sao đảm bảo tính minh bạch hai chiều (NT5) và không làm lộn phiên đăng nhập giữa bố mẹ và con?"*
> **Minh trả lời:**  
> *"Dạ thưa Thầy/Cô, nhóm em làm rõ ở 3 điểm:  
> 1. **Cùng chung nguồn số liệu:** Cả `/api/v1/children/{id}/report` của phụ huynh và `/api/v1/child/report` của trẻ đều gọi chung đúng một hàm `report_service.build_report`, nên bố mẹ thấy gì thì con thấy y hệt như vậy, kèm mục 'Hôm nay em còn' thống nhất với đồng hồ trên Tray.  
> 2. **Nhật ký dễ hiểu cho trẻ:** Trang 'Luật của em và ai đã đổi' gọi `services/audit.py::friendly_text` để chuyển nhật ký kiểm toán sang câu tiếng Việt tự nhiên (ẩn địa chỉ IP và mã kỹ thuật thô), ghi rõ ai đổi luật lúc nào.  
> 3. **Tách biệt hoàn toàn phiên đăng nhập:** Khi trẻ bấm mở trang từ biểu tượng khay, Tray xin mã dùng một lần (hạn 2 phút) đặt sau dấu `#` trong URL (không gửi lên server log — QĐ8), đổi lấy vai trò `child-view` lưu ở cookie riêng biệt với cookie của phụ huynh, nên mở trang của trẻ trên cùng trình duyệt demo không bao giờ đá phiên phụ huynh ra và trẻ cũng không truy cập được API ghi của phụ huynh."*

#### ❓ Câu hỏi 4: *"WebSocket xác thực thiết bị bằng cách nào để không bị lộ token cho server giả mạo?"*
> **Minh trả lời:**  
> *"Dạ thưa Thầy/Cô, trong `agent/ogk_agent/sync/ws_client.py`, nhóm em **không** đặt `access_token` lên URL query hay HTTP header khi mở kết nối WebSocket. Thay vào đó, trình tự là: mở kết nối TCP (ưu tiên IPv4) → hoàn tất bắt tay TLS + nâng cấp WebSocket → gọi `check_pin(ws.socket, self.api.pin)` so khớp **SHA-256 SPKI** của chứng chỉ máy chủ → chỉ khi khớp pin mới gửi thông điệp đầu tiên `{"type": "auth", "token": ...}`. Phía server (`routers/device.py::device_ws`) bắt buộc kiểm tra `type == "auth"` và cứ mỗi 30 giây không có tin nhắn sẽ kiểm tra lại token trong CSDL; nếu thiết bị đã bị phụ huynh gỡ hoặc token hết hạn thì đóng ngay với mã `4401`, agent sẽ làm mới token hoặc quay về trạng thái chưa ghép đôi."*

#### ❓ Câu hỏi 5: *"API cục bộ giữa Service và Tray hoạt động ra sao? Nếu trẻ rành máy tính biết cổng 47913 thì có tự mở khóa máy được không?"*
> **Minh trả lời:**  
> *"Dạ thưa Thầy/Cô, hoàn toàn không mở khóa được. Trong `agent/ogk_agent/ipc/local_api.py`, máy chủ HTTP cục bộ chỉ lắng nghe trên `127.0.0.1:47913` và yêu cầu header `X-OGK-Token` sinh ngẫu nhiên mỗi lần khởi động (lưu trong thư mục riêng `ipc/tray_token` để giữ kín `token.bin` và `agent.db` ở thư mục cha — F5.7). Quan trọng nhất là thiết kế đặc quyền tối thiểu: API cục bộ **chỉ mở các thao tác ở mức quyền của trẻ** (xem trạng thái, xin thêm giờ, báo chặn nhầm, mở trang minh bạch, gửi nhịp biểu tượng) và có giới hạn tần suất 10 lần/phút cho các thao tác gửi yêu cầu để tránh spam. Tuyệt đối không có endpoint nào cho phép mở khóa, cộng giờ hay sửa chính sách — các lệnh đó chỉ được chấp nhận từ OGK-Server qua kênh TLS đã ghim hoặc chính sách ký số Ed25519."*

#### ❓ Câu hỏi 6: *"Làm sao chứng minh Dashboard hoàn toàn không gọi CDN, Google Fonts hay theo dõi bên thứ ba (C3)?"*
> **Minh trả lời:**  
> *"Dạ thưa Thầy/Cô, nhóm em kiểm chứng bằng cả 3 lớp:  
> 1. Phông chữ Be Vietnam Pro và Nunito được đóng gói cục bộ qua `@fontsource` vào `dashboard/dist`, toàn bộ biểu đồ và hình minh họa dùng Recharts/SVG nội tuyến, hoàn toàn không nhúng script hay CSS ngoài.  
> 2. Server đặt header bảo mật `Content-Security-Policy: default-src 'self'` chặn đứng mọi kết nối ngoài trình duyệt.  
> 3. Tự động kiểm chứng mỗi lần chạy test bằng `tests/unit/test_forbidden.py::test_dashboard_has_no_external_resources` và công cụ `tools/screenshot_ui.py` (Playwright + Edge) ghi nhận **0 yêu cầu ra ngoài máy chủ OGK, 0 lỗi console, 0 cuộn ngang** trên toàn bộ 109 ảnh chụp ở 360/768/1280 px (sáng & tối)."*

---

## 6. Nhiệm vụ của MINH trong buổi Demo trước Hội đồng
* **Vị trí:** **Thuyết minh chính & Đạo diễn toàn buổi bảo vệ** (Đứng gần máy chiếu, cầm mic).
* **Nhiệm vụ cụ thể:**
  1. Mở đầu bằng tuyên ngôn triết lý: *"OGK là công cụ đồng hành, không phải phần mềm theo dõi lén — 6 nguyên tắc NT1–NT6 và danh mục cấm C1–C4."*
  2. Dẫn dắt hội đồng đi qua **13 cảnh theo [demo/KichBanDemo.md](../demo/KichBanDemo.md)**: điều phối nhịp nhìn giữa màn hình trái (Long thao tác Dashboard phụ huynh) và màn hình phải (Bảo thao tác "Màn hình của em" / máy ảo của con).
  3. Nhấn mạnh 2 điểm "ăn tiền" về trải nghiệm & thời gian thực: duyệt yêu cầu của con **ngay trên thẻ Tổng quan** kèm lời nhắn bắt buộc (NT3) và chỉ ra toast xác nhận **WebSocket tức thì (< 0,1 giây)** khi máy của Bảo mở khóa ngay lập tức.
  4. Trình bày kết quả **176/176 bài test tự động** (`run_tests.bat`), kiểm thử E2E tiến trình thật và 7 vòng tự kiểm giao diện 109 ảnh (0 lỗi console, 0 kết nối ngoài).
  5. Điều phối câu hỏi vấn đáp theo vòng bọc lót 3 người (Minh mở đầu tầng Giao diện/WebSocket/Minh bạch → chuyển Long tầng Backend/Bảo mật/CSDL → chuyển Bảo tầng Agent/DNS/Hệ điều hành).
