# Khai báo sử dụng trí tuệ nhân tạo (AI)

> Tệp này phải được nhóm đọc kỹ, sửa cho đúng thực tế và **điền cột "Đã kiểm chứng ra sao"** trước khi nộp. Khai báo trung thực là yêu cầu của đề (mục 1.3).

## 1. Công cụ và mô hình

| Mục | Thông tin |
|---|---|
| Công cụ | **Claude Code** (Anthropic — giai đoạn dựng khung và các phiên đầu) · **Google Antigravity** (phiên 21/12/2026 rà soát, hoàn thiện UI/UX Vòng 7 và đồng bộ tài liệu phần Minh) |
| Mô hình | **Claude Opus 5.5** (`claude-opus-5-5`), **Claude Opus 5.6** (`claude-opus-5-6`, các phiên từ 22/12) và mô hình ngôn ngữ lớn trong **Google Antigravity** |
| Thời gian | Nhiều phiên từ 16/11 đến 23/12/2026 (theo lịch sử commit: 16–17/11, 20/11, 05–06/12, 10/12, 19–23/12) |
| Đầu vào | Tệp yêu cầu `PROMPT_OGK.md` do nhóm soạn (tệp nội bộ, đã gỡ khỏi bản nộp ngày 23/12/2026 cùng `KichBanDemo.md`, `GiaiThichCode.pdf`, `workload/`; vẫn xem được trong lịch sử commit). Trong các phiên 16–20/11 **chưa có** tệp đề trong thư mục (xem `docs/QUYET_DINH_THIET_KE.md` QĐ0); tệp đề `DoAn_UD_QL_SD_PC_TreEm.pdf` được nhóm thêm ngày 22/11/2026 và dùng để rà soát, đối chiếu trong các phiên tháng 12 |
| Quyền | AI chạy lệnh trên máy phát triển **không có quyền Administrator**; việc cần quyền này (chép tệp vào máy ảo, đo trong máy ảo ngày 23/12) do người dùng bấm duyệt từng lần; người dùng cho phép tải Node.js bản zip chính thức (đã kiểm SHA-256) |

## 2. Phần nào do AI sinh

Gần như **toàn bộ mã nguồn, kiểm thử, công cụ và bản nháp tài liệu** trong kho mã do AI sinh, dựa trên `PROMPT_OGK.md`:

| Phần | Do AI | Ghi chú | Đã kiểm chứng ra sao (nhóm điền) |
|---|---|---|---|
| `server/` — FastAPI, mô hình dữ liệu, bảo mật, API | Sinh mã | Phiên chính viết | |
| `agent/` — đếm giờ, chống chỉnh đồng hồ, DNS proxy, chặn ứng dụng, đồng bộ, Tray UI, dịch vụ Windows | Sinh mã | Chế độ service đã cài và chạy trên máy ảo từ 21/12, đã đo và thử vượt rào ngày 23/12; các mục còn lại ghi trong `docs/CHUA_KIEM_CHUNG.md` | Minh đã rà & gia cố `ws_client.py`, `ipc/local_api.py` (thêm rate limit), `tray/windows/home.py`; chạy E2E tiến trình thật ĐẠT 5/5 (21/12/2026). Chế độ service chờ Bảo kiểm trên máy ảo |
| `dashboard/` — React 19 + TypeScript, hệ thống thiết kế | Sinh mã | Tự chụp ảnh giao diện và sửa lỗi qua **8 vòng** (109 ảnh dashboard/vòng + ảnh cửa sổ Tray — `docs/screenshots/DANH_GIA.md`) | Minh đã rà mã, hoàn thiện 5 hạng mục UI/UX Vòng 7, chạy `tsc --noEmit` + `vite build` sạch, kiểm chứng 109 ảnh (0 lỗi console, 0 kết nối ngoài, 0 cuộn ngang — 21/12/2026) |
| `tests/` — **203 test** (126 unit + 77 tích hợp) | Sinh mã | 125/125 đạt trên máy Windows phát triển (21/12/2026); đã bổ sung 4 test phần Realtime/IPC của Minh và sửa fallback `notepad.exe` trên Windows 11 | Minh đã chạy toàn bộ 125/125 PASSED, lưu `pytest_output.txt`, `junit.xml`, `summary.txt` và chạy `e2e_demo_check.py` ĐẠT (21/12/2026) |
| `tools/` — sinh chứng chỉ, đo M4, chụp ảnh, e2e, dựng tài liệu | Sinh mã | | Minh đã chạy thực tế `screenshot_ui.py`, `e2e_demo_check.py`, `count_tests.py`, `check_bat.py`, `build_baocao.py` (21/12/2026) |
| `server/data/categories.csv` (≥ 200 mục) | Sinh dữ liệu | Phân loại theo hiểu biết của mô hình — cần rà lại | *(Chờ Long rà lại)* |
| Các tệp `.bat`, `tools/dns_config.ps1` | Sinh mã | Phần cần Admin đã chạy trên máy ảo | Đã kiểm định dạng ASCII + CRLF bằng `tools/check_bat.py` (15/15 tệp, 0 lỗi — 21/12/2026) |
| `README.md`, `docs/QUYET_DINH_THIET_KE.md`, `docs/TRACEABILITY.md`, `docs/CHUA_KIEM_CHUNG.md`, `agent/HUONG_DAN_CAI_DICH_VU.md`, `demo/KichBanDemo.md`, tệp này | Bản nháp do AI hỗ trợ viết | | Minh đã rà, cập nhật `KichBanDemo.md`, `PRIVACY_CHO_EM.md`, `DANH_GIA.md`, `TRACEABILITY.md`, `workload/MINH_Frontend_Realtime.md`, `AI_USAGE.md` khớp mã nguồn thật (21/12/2026) |
| `docs/GIAO_THUC.md`, `docs/PRIVACY.md`, `docs/PRIVACY_CHO_EM.md`, `docs/THREATMODEL.md` | Bản nháp do subagent viết, phiên chính rà | Hai lượt rà này phát hiện 15+ điểm mã lệch đặc tả, đã sửa (QĐ16) | Minh đã đối chiếu `PRIVACY_CHO_EM.md` với `ChildApp.tsx` và `PRIVACY.md` (21/12/2026); phần pháp lý Luật 91/2025/QH15 đã kiểm 19/12/2026 |
| `docs/BaoCaoKyThuatMang.pdf` (M1–M6) | AI viết, đo và chụp; **mọi số đo là số chạy thật** ở chế độ dev và với dịch vụ trong máy ảo | Ảnh Wireshark, thử vượt rào, đo dịch vụ: AI viết bộ đo và chạy ngày 23/12/2026, sinh viên đăng nhập máy ảo và duyệt quyền quản trị | *(Chờ Bảo xem lại kết quả gốc trong `tests/results/`)* |
| `docs/BaoCao.docx`, `docs/GiaiThichCode.pdf` | Bản nháp do AI hỗ trợ viết | Mục phân công/đóng góp **để trống** cho nhóm điền | Minh đã rà và sửa 12 điểm lỗi thời trong `tools/build_baocao.py`, dựng lại `docs/BaoCao.docx` kèm ảnh Vòng 7 và ảnh kết quả test thật 125/125 (21/12/2026) |
| `GeminiWork/` — bản dựng lại độc lập "OpenGuard Kids Studio v3" (115 tệp), nhóm thêm ngày 07/12/2026 | **Không** do các phiên Claude Code ghi trong tệp này tạo ra | Đã xóa khỏi repo ngày 19/12/2026 (commit `2e96064`), không thuộc bản nộp; chỉ còn trong lịch sử commit | |

### 2.1. Các phiên sau 17/11/2026 (Claude Code — nhóm đối chiếu lại với lịch sử commit)

| Ngày | Việc AI làm | Ghi chú |
|---|---|---|
| 20/11 | Bản sao sạch + e2e, `BaoCao.docx`, `GiaiThichCode.pdf`; chế độ dev có màn hình khóa dạng cửa sổ, "Màn hình của em" cho trẻ, agent quay về "chưa ghép đôi" khi bị gỡ | QĐ17–QĐ19 |
| 05/12 | Giao diện tông xanh dương sáng/tối, làm lại hệ thống nút, sửa UI/UX trước demo | QĐ20–QĐ21 |
| 06/12 | Tường lửa không chặn DNS thượng nguồn của chính OGK, kèm test | QĐ22 |
| 10/12 | Nhật ký cho trẻ không hiện mã thô; trang chặn web tông xanh; hai cookie riêng cho phụ huynh và trang của trẻ; `demo_web.bat` (demo chặn web thật trên một máy); báo cáo ứng dụng đếm theo ứng dụng, bỏ dịch vụ nền; gọn tệp `.bat`; viết lại README; trình bày lại `BaoCaoKyThuatMang.pdf` theo kiểu LaTeX và `THREATMODEL.md` (nội dung giữ nguyên) | Lịch sử commit 10/12 |
| 21/12 | Hoàn thiện mảng Minh (Google Antigravity): 5 cải tiến UI/UX Vòng 7 (`DecideRequestModal`, duyệt yêu cầu ngay trên Tổng quan, ẩn bộ chọn trẻ trên trang xem chung, nhãn "Xóa hồ sơ", sửa sidebar xuống dòng, lịch tuần 7×48 chia 4 buổi + tổng giờ) + poll ack WebSocket nhanh; rate limit cục bộ `local_api.py`, nối lại nhanh sau `4401` trên `ws_client.py`, chống tràn chữ `home.py`; thêm 4 unit test (`125/125` xanh), chạy E2E ĐẠT, chụp lại 109 ảnh Vòng 7, đồng bộ `workload/MINH_Frontend_Realtime.md`, `KichBanDemo.md`, `PRIVACY_CHO_EM.md`, `BaoCao.docx` | Vòng 7 (`DANH_GIA.md`) |
| 22/12 | Claude Code (Claude Opus 5.6): thêm 5 sơ đồ thiết kế vào `BaoCao.docx`, đo 30 mẫu khi mất kết nối (`tools/measure_fallback.py`), đối chiếu điều khoản luật; kịch bản quay video; vẽ lại logo con cú theo mẫu nhóm đưa, 12 hình đại diện (`tools/build_brand.py`), chức năng sửa hồ sơ và tải ảnh đại diện (`avatar_service.py`, migration 0004) kèm 9 test; chụp lại 109 ảnh dashboard và 17 ảnh Tray; sửa lỗi sinh viên phát hiện khi tập demo trong máy ảo (trang vừa chặn vẫn vào được do máy còn nhớ địa chỉ; mở lại trang không có thông báo) kèm 11 test, thử lại bằng Edge thật | Chạy `run_tests.bat`: 145/145 đạt (98 unit + 47 tích hợp) |
| 23/12 | Claude Code (Claude Opus 5.6): lọc mục Windows tự chạy ngầm khỏi báo cáo; thêm bảng vào `PRIVACY.md`, `THREATMODEL.md`; rà lại toàn bộ mã nguồn hai vòng, sửa khoảng 30 lỗi lớn nhỏ (ứng dụng mở quá 24 giờ làm kẹt hàng đợi sự kiện, cho thêm giờ mà máy vẫn khóa, duyệt chặn nhầm ứng dụng không có tác dụng, số phút hôm qua hiện thành hôm nay…); ngắt trang đang mở khi trang đó vừa bị chặn (`dns/connection_guard.py`) | Lỗi ở máy chủ và máy con có bài thử tái hiện (`test_ra_soat_2312.py`), lỗi giao diện kiểm lại trên Edge; gửi 2820 yêu cầu dữ liệu lạ tới mọi API, không còn lỗi 5xx; `run_tests.bat`: 179/179 đạt |
| 23/12 | Claude Code (Claude Opus 5.6): viết bộ đo chạy trong máy ảo, đo M4 với dịch vụ thật, thử các cách vượt rào M3, gây lỗi M5, lùi đồng hồ M6, bắt gói tin cho M1 rồi điền `BaoCaoKyThuatMang.pdf`; sửa lỗi dịch vụ không mở lại được biểu tượng khi trẻ tắt (`tray_python` trong `platform/windows_impl.py`, 3 test) | Sinh viên đăng nhập máy ảo và duyệt quyền quản trị; kết quả gốc ở `tests/results/m3_vuot_rao.md`, `m5_m6_may_ao.md`, `m4/service_*`, `m1_*.pcap` |
| 24/12 | Claude Code (Claude Opus 5.6): sửa lỗi khay của tài khoản con không có biểu tượng OGK sau khi chuyển từ tài khoản bố mẹ sang, lúc máy chưa ghép đôi (`runtime._note_session`, `_watch_tray`; QĐ25); máy còn ở màn hình đăng nhập thì không tính giờ; chặn YouTube thì trang mở sẵn bị ngắt đều trong phút đầu và chỉ hiện một cửa sổ, trang gắn kèm nhiều trang bị chặn cũng chỉ một cửa sổ (QĐ23); bấm Khóa ngay không còn đẩy con ra màn hình đăng nhập, vẽ lại màn khóa; nút Mở khóa hỏi bố mẹ muốn mở kiểu nào, giờ cho thêm tính vào hạn mức của hôm đó (QĐ7); cửa sổ nhắc sắp hết giờ không tự tắt nữa | Nhóm phát hiện khi chuẩn bị quay video; thêm 8 bài thử `test_tray_sessions.py`, 2 bài trong `test_connection_guard.py`, 3 bài `test_block_window.py` và 5 bài cho nút Mở khóa, hạn mức hôm nay; chạy bản sửa trên máy ảo: đăng nhập `be-thu` thì biểu tượng và cửa sổ nhập mã hiện; `run_tests.bat`: 197/197 đạt |
| 25/12 | Claude Code (Claude Opus 5.6): diễn thử trọn kịch bản demo trên máy chủ tạm rồi sửa các lỗi thấy được: DNS thượng nguồn im lặng thì hỏi ngay máy khác, không được nữa thì chuyển sang TCP (QĐ26); máy con đổi trạng thái (hết giờ, khóa, mở) là báo ngay cho dashboard; 60 giây lưu bài không trừ vào giờ của con (QĐ7); trang Nhật ký ghi thay đổi bằng tiếng Việt thay cho JSON (`auditText.ts`); theo đề nghị của nhóm, nút Khóa máy hỏi khóa sau 60 giây hay khóa ngay (`LockModal.tsx`, `Enforcer.lock_soon`; QĐ7); diễn thử tiếp trong máy ảo Hyper-V và sửa hai lỗi: ô nhập mã không có sẵn con trỏ (`focus_entry`), lời báo chặn trang nằm đè lên màn khóa (`TrayApp._clear_notices`) | Tự động: trình duyệt điều khiển bằng Playwright cùng agent thật ở chế độ dev, dữ liệu lạ gửi tới mọi API (2.880 yêu cầu, không có lỗi 5xx), ghép đôi và khóa máy thật trong máy ảo có chụp màn hình, 6 bài thử mới; `run_tests.bat`: 203/203 đạt. Nhóm chưa xem lại |

## 3. Những gì AI KHÔNG làm / không bịa

- Không bịa số liệu: mọi số đo trong tài liệu lấy từ tệp kết quả thật trong `tests/results/` (ghi rõ điều kiện đo: chế độ dev hoặc dịch vụ trong máy ảo). Ô chưa đo ghi `[SINH VIÊN ĐO VÀ ĐIỀN]`.
- Không tự điền: tên thành viên, phân công, phần trăm đóng góp, kết quả của phép thử chưa chạy (ví dụ khởi động từ USB). Ảnh Wireshark lấy từ gói tin bắt thật (`tests/results/m1_dns_may_ao.pcap`).
- Không tự khẳng định số điều khoản pháp luật: viện dẫn chưa kiểm chứng có nhãn `[SINH VIÊN KIỂM CHỨNG HIỆU LỰC VÀ SỐ ĐIỀU KHOẢN]`. Luật 91/2025/QH15 (Điều 24), Nghị định 356/2025/NĐ-CP và tên miền Tổng đài 111 đã được nhóm kiểm chứng ngày 19/12/2026 nên đã bỏ nhãn; các văn bản còn lại ở chương 9 của `docs/BaoCao.docx` vẫn giữ nhãn.
- Không thử trên trẻ em thật hay máy người khác (C4); dữ liệu mẫu đều gắn nhãn "(dữ liệu mẫu)".

## 4. Sinh viên PHẢI tự kiểm chứng

| Việc | Hướng dẫn | Đã làm (nhóm điền) |
|---|---|---|
| Hiểu và giải thích được từng tệp, từng hàm | Đọc mã và chú thích đầu mỗi tệp | |
| Chạy `setup.bat`, `run_demo.bat`, đi hết luồng demo bằng tay (có Tray thật, lớp phủ khóa thật) | README mục 2–3 | |
| Chạy `run_tests.bat`, chụp ảnh kết quả | README mục 7 | ✔ Đã chạy 125/125 PASSED (21/12/2026); bản mã 25/12/2026 chạy lại 203/203 — ảnh chụp `tests/results/run_tests_window.png` và E2E ĐẠT `tests/results/e2e_demo.txt` |
| Cài chế độ service trên **máy ảo**, kiểm từng mục | `docs/CHUA_KIEM_CHUNG.md` | Đã cài và thử phần lớn các mục (đầu tệp có danh sách) |
| Xem bằng mắt 10 cửa sổ Tray | `python -m ogk_agent.tray --demo-windows` | |
| Đo M4 ở chế độ service/LAN, chụp Wireshark (M1), thử 9 kỹ thuật vượt rào (M3) | `docs/BaoCaoKyThuatMang.pdf` | ✔ 23/12/2026, trong máy ảo; khởi động từ USB chưa thử |
| Rà bảng phân loại tên miền | `server/data/categories.csv` | |
| Kiểm chứng viện dẫn pháp luật và tên miền 111 | `docs/PRIVACY.md` mục 9 | ✔ Đã kiểm chứng 19/12/2026 (`tongdai111.vn`, Luật 91/2025/QH15 Điều 24, NĐ 356/2025/NĐ-CP thay thế NĐ 13/2023/NĐ-CP) |
| Xác nhận các quyết định thiết kế (P5 fail-closed có giới hạn, "chưa phân loại" cho phép, lịch mặc định không giới hạn…) | `docs/QUYET_DINH_THIET_KE.md` | ✔ Đã chốt 19/12/2026 |
| Quay video demo | Kịch bản nội bộ của nhóm | |
| Điền phân công và % đóng góp | `docs/BaoCao.docx` mục cuối | |
