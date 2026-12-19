# Khai báo sử dụng trí tuệ nhân tạo (AI)

> Tệp này phải được nhóm đọc kỹ, sửa cho đúng thực tế và **điền cột "Đã kiểm chứng ra sao"** trước khi nộp. Khai báo trung thực là yêu cầu của đề (mục 1.3).

## 1. Công cụ và mô hình

| Mục | Thông tin |
|---|---|
| Công cụ | **Claude Code** (ứng dụng desktop, thẻ Code) của Anthropic |
| Mô hình | **Claude Opus 5.5** (`claude-opus-5-5`) — phiên chính và các "subagent" do phiên chính giao việc |
| Thời gian | Phiên làm việc ngày 16–17/11/2026 |
| Đầu vào | Tệp yêu cầu `PROMPT_OGK.md` do nhóm soạn. **Không có** tệp đề `.docx` trong thư mục lúc làm (xem `docs/QUYET_DINH_THIET_KE.md` QĐ0) |
| Quyền | AI chạy lệnh trên máy phát triển **không có quyền Administrator**; người dùng cho phép tải Node.js bản zip chính thức (đã kiểm SHA-256) |

## 2. Phần nào do AI sinh

Gần như **toàn bộ mã nguồn, kiểm thử, công cụ và bản nháp tài liệu** trong kho mã do AI sinh, dựa trên `PROMPT_OGK.md`:

| Phần | Do AI | Ghi chú | Đã kiểm chứng ra sao (nhóm điền) |
|---|---|---|---|
| `server/` — FastAPI, mô hình dữ liệu, bảo mật, API | Sinh mã | Phiên chính viết | |
| `agent/` — đếm giờ, chống chỉnh đồng hồ, DNS proxy, chặn ứng dụng, đồng bộ, Tray UI, dịch vụ Windows | Sinh mã | Chế độ service **chưa chạy thật** (cần Admin) | |
| `dashboard/` — React + TypeScript, hệ thống thiết kế | Sinh mã | AI tự chụp 109 ảnh giao diện và sửa lỗi qua 5 vòng (`docs/screenshots/DANH_GIA.md`) | |
| `tests/` — 103 test (unit + tích hợp) | Sinh mã | Chạy xanh trên máy phát triển và trên một bản sao sạch | |
| `tools/` — sinh chứng chỉ, đo M4, chụp ảnh, e2e, dựng tài liệu | Sinh mã | | |
| `server/data/categories.csv` (≥ 200 mục) | Sinh dữ liệu | Phân loại theo hiểu biết của mô hình — cần rà lại | |
| Các tệp `.bat`, `tools/dns_config.ps1` | Sinh mã | Phần cần Admin chưa chạy | |
| `README.md`, `docs/QUYET_DINH_THIET_KE.md`, `docs/TRACEABILITY.md`, `docs/CHUA_KIEM_CHUNG.md`, `agent/HUONG_DAN_CAI_DICH_VU.md`, `demo/KichBanDemo.md`, tệp này | Bản nháp do phiên chính viết | | |
| `docs/GIAO_THUC.md`, `docs/PRIVACY.md`, `docs/PRIVACY_CHO_EM.md`, `docs/THREATMODEL.md` | Bản nháp do subagent viết, phiên chính rà | Hai lượt rà này phát hiện 15+ điểm mã lệch đặc tả, đã sửa (QĐ16) | |
| `docs/BaoCaoKyThuatMang.pdf` (M1–M6) | Bản nháp; **số đo M4 là số chạy thật** ở chế độ dev | Ảnh Wireshark, thử vượt rào, đo chế độ service: chưa làm | |
| `docs/BaoCao.docx`, `docs/GiaiThichCode.pdf` | Bản nháp do subagent viết | Mục phân công/đóng góp **để trống** | |

## 3. Những gì AI KHÔNG làm / không bịa

- Không bịa số liệu: mọi số đo trong tài liệu lấy từ tệp kết quả thật trong `tests/results/` (ghi rõ điều kiện đo: chế độ dev, cùng một máy). Ô chưa đo ghi `[SINH VIÊN ĐO VÀ ĐIỀN]`.
- Không tự điền: tên thành viên, phân công, phần trăm đóng góp, ảnh Wireshark, kết quả thử vượt rào chưa chạy.
- Không khẳng định số điều khoản pháp luật: mọi viện dẫn có nhãn `[SINH VIÊN KIỂM CHỨNG HIỆU LỰC VÀ SỐ ĐIỀU KHOẢN]`. Tên miền Tổng đài 111 có nhãn `[SINH VIÊN KIỂM CHỨNG]`.
- Không thử trên trẻ em thật hay máy người khác (C4); dữ liệu mẫu đều gắn nhãn "(dữ liệu mẫu)".

## 4. Sinh viên PHẢI tự kiểm chứng

| Việc | Hướng dẫn | Đã làm (nhóm điền) |
|---|---|---|
| Hiểu và giải thích được từng tệp, từng hàm | `docs/GiaiThichCode.pdf` + đọc mã | |
| Chạy `setup.bat`, `run_demo.bat`, đi hết luồng demo bằng tay (có Tray thật, lớp phủ khóa thật) | README mục 2 | |
| Chạy `run_tests.bat`, chụp ảnh kết quả | README mục 6 | |
| Cài chế độ service trên **máy ảo**, kiểm từng mục | `docs/CHUA_KIEM_CHUNG.md` | |
| Xem bằng mắt 10 cửa sổ Tray | `python -m ogk_agent.tray --demo-windows` | |
| Đo M4 ở chế độ service/LAN, chụp Wireshark (M1), thử 9 kỹ thuật vượt rào (M3) | `docs/BaoCaoKyThuatMang.pdf` | |
| Rà bảng phân loại tên miền | `server/data/categories.csv` | |
| Kiểm chứng viện dẫn pháp luật và tên miền 111 | `docs/PRIVACY.md` mục 9 | ✔ Đã kiểm chứng 19/12/2026 (`tongdai111.vn`, Luật 91/2025/QH15 Điều 24, NĐ 356/2025/NĐ-CP thay thế NĐ 13/2023/NĐ-CP) |
| Xác nhận các quyết định thiết kế (P5 fail-closed có giới hạn, "chưa phân loại" cho phép, lịch mặc định không giới hạn…) | `docs/QUYET_DINH_THIET_KE.md` | ✔ Đã chốt 19/12/2026 |
| Quay video demo | `demo/KichBanDemo.md` | |
| Điền phân công và % đóng góp | `docs/BaoCao.docx` mục cuối | |
