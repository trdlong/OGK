# Đánh giá giao diện qua ảnh chụp (mục 8.4)

Công cụ: `tools/screenshot_ui.py` (Playwright + Microsoft Edge có sẵn, `ignore_https_errors`), server chạy trong tiến trình với DB tạm + dữ liệu mẫu. Mỗi vòng chụp toàn bộ màn hình phụ huynh (mục 8.2), trang của trẻ (mục 8.3) ở 360 / 768 / 1280 px, sáng và tối, cùng các trạng thái rỗng, đang tải, lỗi và hộp thoại xác nhận. Kết quả máy đo của vòng gần nhất: `docs/screenshots/_report.json`.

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

| Cặp màu | Tỉ lệ |
|---|---|
| Chữ chính / nền kem | 13,64 : 1 |
| Chữ phụ `#55646A` / nền kem | 5,70 : 1 |
| Chữ trắng / nút xanh mòng két | 7,50 : 1 |
| Chữ trắng / nút san hô | 5,71 : 1 |
| San hô / nền san hô nhạt (huy hiệu “bị chặn”) | 4,80 : 1 — **vòng 4 phát hiện màu cũ `#B9503D` chỉ đạt 4,12 : 1, đã đổi sang `#A9483A`** |
| Xanh lá / nền xanh lá nhạt | 4,81 : 1 |
| Mực vàng / nền vàng nhạt | 8,20 : 1 |
| Tối: chữ / nền | 15,23 : 1 · chữ phụ / bề mặt 7,56 : 1 · chữ trên nút chính 7,41 : 1 |

### Điểm còn để ý (không nghiêm trọng)
- Ảnh toàn trang không thể hiện vị trí thật của thanh dính (thanh điều hướng dưới, thanh Lưu) — công cụ cố ý cho chúng đứng yên khi chụp. Hành vi dính khi cuộn **chưa được kiểm bằng ảnh**; sinh viên xem trực tiếp khi chạy demo trên điện thoại.
- Cửa sổ Tray (customtkinter) không chụp được bằng Playwright — đã chạy thử từng cửa sổ không lỗi (`python -m ogk_agent.tray --demo-windows`), việc xem bằng mắt đưa vào `docs/CHUA_KIEM_CHUNG.md`.

## Vòng 5 — sau Chặng C (109 ảnh)

Màn hình mới: hộp thoại "Xóa hẳn hồ sơ trẻ" (`dialog_delete_child_*`), thẻ "Chặn theo đường dẫn (nâng cao, tùy chọn)" trên trang Website. Máy đo: **0 lỗi console, 0 yêu cầu ra ngoài, 0 cuộn ngang**. Xem bằng mắt `dialog_delete_child_360` và `web_768`: chữ đủ dấu, không tràn/đè, nút "Xóa hẳn" bị mờ cho tới khi gõ đúng tên và nhập mật khẩu.
