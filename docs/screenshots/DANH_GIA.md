# Đánh giá giao diện qua ảnh chụp (mục 8.4)

Công cụ: `tools/screenshot_ui.py` (Playwright + Microsoft Edge có sẵn, `ignore_https_errors`), server chạy trong tiến trình với DB tạm + dữ liệu mẫu. Mỗi vòng chụp toàn bộ màn hình phụ huynh (mục 8.2), trang của trẻ (mục 8.3) ở 360 / 768 / 1280 px, sáng và tối, cùng các trạng thái rỗng, đang tải, lỗi và hộp thoại xác nhận. Kết quả máy đo của vòng gần nhất: `docs/screenshots/_report.json`.

Kho mã nguồn chỉ giữ những ảnh được tài liệu dùng tới. Muốn xem đủ 109 ảnh thì chạy lại `.venv\Scripts\python tools\screenshot_ui.py`.

Tiêu chí chấm từng ảnh: tràn/cắt/đè chữ; dấu tiếng Việt (ặ, ễ, ữ, ợ); phân cấp thị giác (3 giây biết thông tin chính); khoảng cách đều; cuộn ngang ở 360 px; vùng chạm ≥ 44 px; tương phản; biểu đồ đọc được; lịch 7×48 dùng được trên điện thoại; phần của trẻ thân thiện, không giống bảng giám sát.

## Vòng 1 — 106 ảnh (2026-11-17)

| # | Mức | Màn hình | Lỗi tìm thấy | Cách sửa |
|---|---|---|---|---|
| 1 | **Nghiêm trọng** | `children_*` | Đường dẫn `#/children` bị nhận nhầm là trang của trẻ (`/child…`) → hiện “Em mở lại từ biểu tượng OGK” thay vì trang Trẻ và thiết bị | `App.tsx`: chỉ coi là trang trẻ khi đường dẫn là `/child` hoặc bắt đầu bằng `/child/` |
| 2 | **Cuộn ngang** | `overview_360` (sáng/tối) | 3 nút nhanh (Khóa ngay / Mở khóa / +15 phút) tràn khỏi thẻ 4 px | Cho nút co lại và xuống dòng trong lưới (`min-width:0`, `white-space:normal`) |
| 3 | Trung bình | mọi trang ở 1280 | Nền thanh bên chỉ cao 100vh, trang dài thì phần dưới mất nền | Tô nền cột thanh bên bằng nền của `.shell` |
| 4 | Trung bình | Thời gian/Ứng dụng/Website ở 1280 | Thanh Lưu dính cách đáy 72 px (dùng khoảng của thanh điều hướng điện thoại) | Lớp `.savebar`, máy tính dính cách đáy 16 px |
| 5 | Nhỏ | `web_360`, trang của trẻ | Biểu tượng trong hộp thông báo và đầu trang trẻ bị bóp nhỏ trong hàng flex | `flex-shrink:0` cho biểu tượng |
| 6 | Nhỏ | `child_*_360` | Thanh điều hướng của trẻ phải vuốt ngang, tab thứ 4 bị che | Cho tab xuống dòng |
| 7 | Nhỏ | `reports_*` | Con trỏ hover của biểu đồ là khối xám đậm | Đổi sang màu `--color-primary-soft` |
| 8 | Console | mọi trang | 16 lỗi “401” do `/auth/me` khi chưa đăng nhập; 500 do công cụ cố ý giả lập lỗi | `/auth/me` trả 200 + `authenticated:false`; công cụ không tính lỗi 500 cố ý |
| 9 | Ghi chú | ảnh toàn trang | Thanh điều hướng dưới/thanh Lưu (fixed/sticky) bị vẽ chồng giữa ảnh — hiệu ứng của chụp toàn trang | Công cụ cho hai thanh này “đứng yên” khi chụp |

Không có yêu cầu mạng nào ra ngoài máy chủ OGK (C3 đạt). Dấu tiếng Việt hiển thị đúng với Be Vietnam Pro và Nunito đóng gói sẵn.

## Vòng 2 — 106 ảnh

Máy đo: **0 lỗi console, 0 yêu cầu ra ngoài, 0 ảnh có cuộn ngang.**

| # | Mức | Màn hình | Lỗi tìm thấy | Cách sửa |
|---|---|---|---|---|
| 10 | Trung bình | `child_today_*` | Số phút “Hôm nay em đã dùng máy” hiện cỡ chữ thường (luật `.kid p` đè `.kid-big`) | Tăng độ đặc hiệu `.kid .kid-big` |
| 11 | Trung bình | `time_360` | Bộ chọn ngày T2…CN trong lịch điện thoại bị cắt mất “CN” | Chia đều 7 cột theo bề rộng |
| 12 | Nhỏ | `overview_360` | Nhãn “Khóa ngay”, “Mở khóa” xuống 2 dòng | Ẩn biểu tượng trong nút nhanh dưới 420 px |

## Vòng 3 — 106 ảnh

Máy đo: 0 lỗi console, 0 yêu cầu ra ngoài, 0 cuộn ngang.

| # | Mức | Màn hình | Lỗi tìm thấy | Cách sửa |
|---|---|---|---|---|
| 13 | Trung bình | mọi trang ở 1280 | Thanh trên cùng cao bất thường (~145 px) vì lưới chia đều chiều cao dư cho hai hàng | `grid-template-rows: auto 1fr` |
| 14 | Trung bình | `audit_360` | Bảng nhật ký 6 cột trên điện thoại phải cuộn ngang trong khung, dòng rất cao | Dưới 768 px hiển thị mỗi dòng là một thẻ có nhãn (`.table-cards`) |
| 15 | Nhỏ | `audit_*` | Mã hành động thô (`seed.sample_data`, `task.*`, `account.*`) | Bổ sung bản dịch tiếng Việt |
| 16 | Nhỏ | `overview_1280` | Nút nhanh vẫn xuống dòng vì thẻ hẹp | Bỏ biểu tượng trong nút nhanh (nhãn đã đủ rõ, có aria-label) |

## Vòng 4 — 106 ảnh (vòng cuối của GĐ7)

Máy đo: **0 lỗi console, 0 yêu cầu ra ngoài máy chủ OGK, 0 ảnh có cuộn ngang ở 360 px.**
Xem bằng mắt các ảnh tiêu biểu (`overview`, `time`, `web`, `audit`, `reports`, `settings`, `child_*`, hộp thoại) ở 360/768/1280, sáng và tối: không còn lỗi mức “tràn, cắt, đè, không đọc được, phải cuộn ngang”. Còn một sửa nhỏ: ô “Cũ → Mới” ở dạng thẻ bị tách hai dòng → đã gộp vào một phần tử.

### Tương phản (tính bằng công thức độ chói tương đối WCAG 2.1 trên mã màu trong `tokens.css`)

Bảng màu từ vòng 7 (QĐ21 — tông xanh dương). Bảng của các vòng 1–6 (nền kem, xanh mòng két) đã thay.

| Cặp màu | Tỉ lệ |
|---|---|
| Chữ chính `#050505` / nền `#F0F2F5` | 18,17 : 1 |
| Chữ phụ `#65676B` / nền `#F0F2F5` · / thẻ trắng | 5,05 : 1 · 5,67 : 1 |
| Chữ trắng / nút chính `#0866FF` | 4,82 : 1 — `#1877F2` quen thuộc hơn nhưng chỉ đạt 4,24 : 1 nên không dùng |
| Chữ xanh `#0055D4` / nền xanh nhạt `#E7F0FF` (mục menu đang chọn, nút nhẹ) | 5,63 : 1 |
| Chữ / nút phụ xám `#E4E6EB` | 16,32 : 1 |
| Đỏ `#C8102E` / nền đỏ nhạt (nút nguy hiểm, huy hiệu “bị chặn”) | 4,99 : 1 |
| Xanh lá `#1A7430` / nền xanh lá nhạt | 5,12 : 1 — `#1E7E34` thử đầu chỉ đạt 4,49 : 1, đã đổi |
| Mực vàng / nền vàng nhạt | 7,31 : 1 |
| Tối: chữ / nền | 14,10 : 1 · chữ phụ / thẻ 7,30 : 1 · chữ trắng / nút `#1A6FE0` 4,78 : 1 · chữ xanh / thẻ 5,45 : 1 · đỏ / nền đỏ nhạt 4,76 : 1 |

### Điểm còn để ý (không nghiêm trọng)
- Ảnh toàn trang không thể hiện vị trí thật của thanh dính (thanh điều hướng dưới, thanh Lưu) — công cụ cố ý cho chúng đứng yên khi chụp. Hành vi dính khi cuộn **chưa được kiểm bằng ảnh**; sinh viên xem trực tiếp khi chạy demo trên điện thoại.
- Cửa sổ Tray (customtkinter) không chụp được bằng Playwright — đã chạy thử từng cửa sổ không lỗi (`python -m ogk_agent.tray --demo-windows`), việc xem bằng mắt đưa vào `docs/CHUA_KIEM_CHUNG.md`.

## Vòng 5 — sau Chặng C (109 ảnh)

Màn hình mới: hộp thoại "Xóa hẳn hồ sơ trẻ" (`dialog_delete_child_*`), thẻ "Chặn theo đường dẫn (nâng cao, tùy chọn)" trên trang Website. Máy đo: **0 lỗi console, 0 yêu cầu ra ngoài, 0 cuộn ngang**. Xem bằng mắt `dialog_delete_child_360` và `web_768`: chữ đủ dấu, không tràn/đè, nút "Xóa hẳn" bị mờ cho tới khi gõ đúng tên và nhập mật khẩu.

## Vòng 6 — rà UI/UX trước demo (109 ảnh dashboard + 17 ảnh cửa sổ Tray)

Lần đầu chụp được cửa sổ Tray: `tools/screenshot_tray.py` → `docs/screenshots/tray/`. Máy đo dashboard: **0 lỗi console, 0 yêu cầu ra ngoài, 0 cuộn ngang**.

| # | Mức | Màn hình | Lỗi tìm thấy | Cách sửa |
|---|---|---|---|---|
| 17 | **Nghiêm trọng (nội dung)** | `overview_*` | Thẻ trẻ vừa ghi "Đang dùng được" vừa ghi "Ngoại tuyến · 3 giờ trước" | Máy ngoại tuyến → "Máy đang tắt hoặc mất mạng" + "Lần cuối (…): …"; một máy thì không lặp huy hiệu "Ngoại tuyến" |
| 18 | Trung bình | `overview_1280` | Hai thẻ chỉ chiếm 2/3 bề rộng, "Khóa ngay" xuống 2 dòng | Lưới `auto-fill minmax(340px)`, nút nhanh `nowrap` + co giãn |
| 19 | Trung bình | `child_today_*` | Không có thời gian còn lại; tên ứng dụng là tên tệp `.exe`; tab lệch cột nội dung | "Hôm nay em còn" + thanh tiến độ; tên dễ đọc; tab thẳng cột 880 px |
| 20 | **Nghiêm trọng (Tray)** | `tray/response` | Lời nhắn của bố mẹ bị cắt cả hai đầu | `wrap` theo bề rộng hộp (370) |
| 21 | Trung bình | `tray/more_time`, `wrong_block`, `warning`, `block_*`, `pair`, `about` | Chiều cao cố định, thừa 40–100 px trống ở đáy | `fit_height` theo nội dung |
| 22 | Trung bình | `tray/lock` | Tiêu đề căn trái trong thẻ căn giữa; hai câu cùng nói "ngày mai"; không biết mấy giờ mở lại | Căn giữa, `unlock_text` từ lịch ("Máy mở lại lúc 6:00 ngày mai.") |
| 23 | Nhỏ | `tray/home_*` | Chấm "● Đã kết nối" không màu | Xanh khi kết nối, san hô khi mất mạng |
| 24 | Nhỏ | `tray/warning`, `tray/pair` | "5 phút" lặp hai lần; chữ mờ "ABCD2345" trông như mã đã điền | Bỏ câu lặp; gợi ý "Ví dụ" bên dưới ô |

Xem bằng mắt sau khi sửa: `overview_360/1280` (sáng/tối), `child_today_360/1280`, toàn bộ 17 ảnh `tray/`. Còn để vòng sau (ưu tiên 2): duyệt yêu cầu ngay trên thẻ Tổng quan, nút xóa hồ sơ trẻ chỉ có biểu tượng, mục "Yêu cầu của con" xuống dòng khi được chọn, bộ chọn trẻ ở thanh trên trên trang Tổng quan, lịch 7×48 một màu khó đọc.

## Vòng 7 — hoàn thiện toàn bộ 5 hạng mục ưu tiên 2 & Realtime UX (109 ảnh dashboard, 2026-12-21)

Toàn bộ 5 hạng mục tồn đọng từ Vòng 6 đã được hiện thực và kiểm chứng bằng `tools/screenshot_ui.py` (Playwright + Edge). Máy đo: **0 lỗi console, 0 yêu cầu ra ngoài máy chủ OGK, 0 ảnh có cuộn ngang ở 360/768/1280 px (sáng & tối)**.

| # | Mức | Màn hình | Điểm cải tiến | Kết quả sau kiểm tra mắt |
|---|---|---|---|---|
| 25 | Trung bình | `overview_*` | Tách `DecideRequestModal.tsx` dùng chung; hiển thị hộp yêu cầu đang chờ kèm nút **Đồng ý / Từ chối** ngay trên thẻ từng trẻ ở Tổng quan; nâng cấp `sendCommand` poll xác nhận lệnh nhanh (350 ms) hiện độ trễ thực tế WebSocket | Rõ ràng, cân đối trên 360 / 768 / 1280 px, sáng và tối; nút chạm ≥ 44 px |
| 26 | Nhỏ | `children_*` | Nút xóa hồ sơ trẻ chỉ có biểu tượng thùng rác | Đã thêm nhãn rõ **"Xóa hồ sơ"** cạnh biểu tượng, đồng bộ với nút "Gỡ" thiết bị |
| 27 | Trung bình | `requests_1280` (sidebar) | Mục "Yêu cầu của con" kèm badge số `2` bị xuống 2 dòng khi đang chọn (`font-weight: 700`) | Tăng `--sidebar-w` lên `264px` + `white-space: nowrap` → tất cả 10 mục menu gọn 1 dòng |
| 28 | Trung bình | `overview_*`, `children_*`, `requests_*`, `audit_*` | Bộ chọn trẻ (`#child-picker`) xuất hiện thừa ở thanh trên trên các trang xem toàn bộ trẻ | Chỉ hiển thị `#child-picker` ở 6 trang thao tác theo từng trẻ (`/time`, `/apps`, `/web`, `/reports`, `/tasks`, `/settings`) |
| 29 | Trung bình | `time_768`, `time_1280` | Lịch tuần 7×48 một mảng xanh liền khó đọc giờ và không thấy tổng giờ; lần chụp đầu của Vòng 7 phát hiện cột `Tổng` hơi bị chạm mép ở `768 px` | Chia rõ 4 khung buổi (**Đêm / Sáng / Chiều / Tối**), rãnh ngăn mỗi 6 giờ, cột **Tổng** giờ từng ngày, dòng trạng thái trực tiếp khi trỏ/bàn phím; tinh chỉnh chiều rộng cột để vừa khít hoàn toàn cả ở `768 px` và `1280 px` |

## Vòng 7b — Tổng rà soát toàn bộ ảnh Dashboard & Tray (109 ảnh Dashboard + 17 ảnh Tray, 2026-12-21)

Rà soát thủ công từng ảnh ở cả `docs/screenshots/` và `docs/screenshots/tray/` trước khi dựng lại toàn bộ tài liệu PDF/DOCX. Máy đo Dashboard: **0 lỗi console, 0 yêu cầu ra ngoài máy chủ OGK, 0 ảnh có cuộn ngang**.

| # | Mức | Màn hình | Lỗi phát hiện khi double-check | Cách sửa & xác minh |
|---|---|---|---|---|
| 30 | **Nghiêm trọng (riêng tư & nội dung)** | `tray/lock_demo.png` & toàn bộ `tray/*.png` | Ảnh `lock_demo.png` cũ thực chất chụp nhầm cửa sổ File Explorer của máy dev (lộ danh sách tệp cá nhân) do cửa sổ demo mất tiêu điểm; 10 ảnh Tray còn lại vẫn dùng tông kem/xanh mòng két cũ trước QĐ21 và thiếu 6 ảnh `home_*`, `lock.png` | Viết lại `tools/screenshot_tray.py` bật DPI awareness (`SetProcessDpiAwareness(2)`), căn giữa, nâng `HWND_TOPMOST` và chụp đúng khung client vật lý; chụp mới toàn bộ **17/17 ảnh Tray** tông xanh dương QĐ21 và kiểm mắt 100% — `lock_demo.png` hiện đúng màn hình khóa demo kèm số khẩn cấp `111–115` |
| 31 | Trung bình | `reports_1280` (sáng & tối) | Tooltip Recharts (`T7 12/12`) bị kẹt giữa biểu đồ che mất nhãn trục Y và cột số liệu do vị trí chuột Playwright sau bước đăng nhập | Di chuyển chuột về `(0, 0)` trước mỗi lần chụp trong `tools/screenshot_ui.py` → biểu đồ cột sạch hoàn toàn cả sáng và tối |
| 32 | Trung bình | `dialog_*` (nhất là `dialog_wipe_confirm_360`, `dialog_pairing_*_360`) | Chụp `full_page=True` cho modal `position: fixed` làm nền tối bị hụt bên dưới và thanh trên cùng (`sticky`) cắt ngang giữa ảnh | Đổi `full_page=False` cho 5 ảnh hộp thoại trong `tools/screenshot_ui.py` → nền tối phủ đều 100% khung nhìn, không bị thanh dính cắt |
| 33 | Trung bình | `dialog_pairing_consent_360` | Ô tick đồng ý bị rớt xuống thành một dòng riêng phía trên văn bản trên màn hình hẹp 360 px | `Children.tsx`: đặt `flexWrap: "nowrap"`, `flexShrink: 0` cho ô tick, `flex: 1, minWidth: 0` cho nhãn → ô tick thẳng hàng ngang với văn bản |
| 34 | Trung bình | `apps_360` | Thanh 3 tab (`Luôn chặn / Luôn cho phép / Gán nhóm`) bị cắt mất tab thứ 3 trên 360 px | `app.css`: `@media (max-width: 480px)` cho `.tabs` xuống dòng gọn (`flex-wrap: wrap`) → cả 3 tab hiển thị đầy đủ, cân đối |
| 35 | Nhỏ | `web_360` | Nhóm nút `.seg` (`Cho phép / Chặn`) kéo giãn hết bề rộng thẻ tạo khoảng trắng thừa bên phải | `app.css`: thêm `.cat-row .seg { width: fit-content; }` → khung nút ôm vừa khít chữ |

## Vòng 8: logo mới, hình đại diện mới, tải ảnh lên (109 ảnh Dashboard + 17 ảnh Tray, 2026-12-22)

Nhóm đổi logo sang con cú hình khiên ôm trái tim và thay bộ hình đại diện, nên chụp lại toàn bộ ảnh. Máy đo Dashboard: **0 lỗi console, 0 yêu cầu ra ngoài máy chủ OGK, 0 ảnh có cuộn ngang**.

| # | Mức | Màn hình | Thay đổi hoặc lỗi phát hiện | Cách làm & xác minh |
|---|---|---|---|---|
| 36 | Trung bình | mọi màn hình | Logo mỗi nơi một kiểu: dashboard dùng mặt trời, cửa sổ Tray dùng biểu tượng mặc định của customtkinter | Một nguồn hình duy nhất `tools/build_brand.py` cho dashboard, Tray, biểu tượng khay và trang chặn web |
| 37 | Trung bình | `children_*` | Chỉ có 4 hình đại diện, không sửa được hồ sơ sau khi tạo | 12 hình có sẵn, tải ảnh lên, nút **Sửa**; đã thử bằng ảnh JPG 3000 x 2000 có EXIF, ở khổ máy tính và điện thoại |
| 38 | Trung bình (chưa sửa) | trang của trẻ | Trình duyệt đang đăng nhập phụ huynh thì trang của trẻ báo "Em mở lại từ biểu tượng OGK", vì `/auth/me` ưu tiên phiên phụ huynh | Chỉ gặp khi demo trên một máy; máy của trẻ dùng trình duyệt riêng nên không bị |
