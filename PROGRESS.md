# PROGRESS — Tiến độ hiện thực OGK

Cập nhật sau mỗi giai đoạn. Phiên mới: đọc `PROMPT_OGK.md` + tệp này rồi làm tiếp từ giai đoạn chưa xong đầu tiên.

| GĐ | Nội dung | Trạng thái | Ghi chú |
|---|---|---|---|
| 0 | Môi trường, khung thư mục, git, setup.bat | Xong | Python 3.14 (`py -3`), Node 26.13.0 portable ở `.tools/node` (không có Node hệ thống). `setup.bat` chạy không lỗi |
| 1 | Server lõi | Xong | Argon2id, khóa tạm, phiên máy chủ, CSRF middleware, rate limit, IDOR (test 5), kiểm toán, TLS, Alembic |
| 2 | Chính sách, ghép đôi, heartbeat, WS | Xong | Test tích hợp 1–3 xanh (áp chính sách ~0,06 s; lệnh khẩn ~0,01 s đo trong test) |
| 3 | Agent lõi | Xong | Ghim chứng chỉ (HTTP + WS kiểm pin trước khi gửi token), hàng đợi ngoại tuyến, DPAPI. Test 4, 7 xanh |
| 4 | F1 thời gian | Xong | 18 unit test F1; `tools/e2e_demo_check.py` chạy tiến trình thật: quota 3 phút → cảnh báo → ân hạn 60 s → khóa → xin thêm giờ → duyệt → mở khóa 1,12 s (`tests/results/e2e_demo.txt`) |
| 5 | F2 lọc ứng dụng/web | Xong | Test 8: 30/30, 0 dương tính giả. DNS dev chạy cổng 15353 (5353 bị mDNS của Windows chiếm); kiểm tra với DNS thật: `tests/results/dns_dev_check.txt` |
| 6 | Tray UI | Xong | 10 cửa sổ chạy thử không lỗi (`--demo-windows`). Xem bằng mắt → CHUA_KIEM_CHUNG |
| 7 | Dashboard + chụp ảnh | Xong | 4 vòng chụp (106 ảnh/vòng), `docs/screenshots/DANH_GIA.md`; vòng cuối 0 lỗi console, 0 yêu cầu ra ngoài, 0 cuộn ngang |
| 8 | F3 báo cáo | Xong | Test tích hợp 6 (xóa server + agent), PDF/CSV, lưu 90 ngày |
| 9 | Chế độ service | Xong (mã) | `install_agent_service.bat`, `uninstall_agent.bat`, `tools/install_service.py`, `dns_config.ps1`, `browser_policy*.bat`; bước cần Admin → `docs/CHUA_KIEM_CHUNG.md` |
| Cổng A | | **ĐẠT** (thẻ `cong-a`) | Bản sao sạch: `setup.bat` OK (không Node → dùng dist có sẵn), 77/77 test xanh trong bản sao; e2e tiến trình thật ĐẠT; TRACEABILITY đủ BB+NÊN; rà danh mục cấm sạch; README bản đầu. Ghi chú: `run_demo.bat` mở cửa sổ GUI chưa được bấm thử bằng tay (phiên người dùng đang khóa) — e2e chạy đúng các lệnh của run_server/run_agent_dev |
| 10 | Tài liệu trọng tâm | Xong | M4 đo thật (`tests/results/m4/`); `BaoCaoKyThuatMang.pdf` (Edge, 12 trang, đã xem lại bố cục/dấu); `GIAO_THUC.md`, `PRIVACY.md` (124 cột/15 bảng), `PRIVACY_CHO_EM.md`, `THREATMODEL.md` (21 mối đe dọa + ASVS) — 2 subagent soạn, đã rà; sửa 15 lỗi mã do rà soát phát hiện (QĐ16) |
| Cổng B | | **ĐẠT** (thẻ `cong-b`) | 90/90 test (61 unit + 29 tích hợp); e2e chạy lại ĐẠT (mở khóa 0,02 s) |
| 11 | CÓ THÌ TỐT | Xong | F4.6 tạm nghỉ (test), F3.7 20-20-20 (test), F1.7 thưởng giờ (test đủ luồng), F2.8 proxy HTTP tùy chọn mặc định tắt (5 test), TOTP (test). Chụp lại ảnh: 109 ảnh, 0 lỗi. 97/97 test |
| 12 | BaoCao, GiaiThichCode | Xong | `BaoCao.docx` 32 trang (Word), `GiaiThichCode.pdf` 97 trang, `AI_USAGE.md`, `demo/KichBanDemo.md`; tài liệu Chặng B cập nhật cho F2.8. 4 subagent soạn (bị dừng vì giới hạn sử dụng 2 lần, tiếp tục được), phiên chính rà và dựng. Bỏ 2 đoạn mã chết do rà soát phát hiện |
| 13 | Nghiệm thu | Xong (thẻ `nghiem-thu`) | Mục 14: (1) bản sao sạch `setup.bat` + e2e tiến trình thật ĐẠT (mở khóa 0,04 s); (2) 97/97 test; (3) TRACEABILITY 58/58 mã có dòng, không còn ⏳; (4) rà danh mục cấm sạch; (5) PRIVACY khớp 124 cột/15 bảng; (6) categories ≥ 200, không tên miền người lớn; (7) không commit bí mật; (8) 12 tệp .bat ASCII + CRLF; (9) 109 ảnh, 0 lỗi console, 0 yêu cầu ra ngoài, 0 cuộn ngang; (10) CHUA_KIEM_CHUNG đủ lệnh + kết quả mong đợi. Ghi chú: `run_demo.bat` chưa được bấm bằng tay có Tray thật |
| Sau nghiệm thu | Sửa theo chạy thử của người dùng | Xong | QĐ17 (màn hình khóa dev là cửa sổ giả lập, một Tray, stop_demo dọn sạch, trust_lab_ca.bat); QĐ18 (thiết bị bị gỡ → agent về "chưa ghép đôi", ẩn traceback WinError 10054); QĐ19 ("Màn hình của em", logic nút của trẻ, sửa lỗi đọc cờ khóa phiên khiến không đếm giờ — đính chính QĐ15). 102/102 test |
| Sau nghiệm thu | Rà UI/UX trước demo (vòng ảnh 6) | Xong | QĐ20: Tổng quan không còn tự mâu thuẫn khi máy ngoại tuyến, trang của trẻ có "Hôm nay em còn" + tên ứng dụng dễ đọc, cửa sổ Tray tự co theo nội dung, lời nhắn không bị cắt, màn khóa nói giờ mở lại; công cụ `tools/screenshot_tray.py`. 103/103 test |

## Ghi chú kỹ thuật cho phiên sau
- Chạy test: `set PYTHONUTF8=1` rồi `.venv\Scripts\python -m pytest` (90 test xanh lúc Cổng B: 61 unit + 29 tích hợp).
- Build dashboard: `cd dashboard && ..\.tools\node\npm.cmd run build` — `dist/` được commit.
- Chụp ảnh: `.venv\Scripts\python tools\screenshot_ui.py` (cần `pip install playwright`, dùng Edge có sẵn); cửa sổ Tray: `.venv\Scripts\python tools\screenshot_tray.py` (Pillow, chụp vùng cửa sổ).
- `localhost` trên Windows phân giải ::1 trước → agent kết nối IPv4 trước (`sync/pinning.py::connect_tcp`).
- WebSocket: để thư viện `websockets` tự làm TLS rồi `check_pin(ws.socket)` trước khi gửi token (cách tự bọc socket TLS từng bị treo bắt tay).
- Edge KHÔNG ghi được PDF vào đường dẫn có ký tự tiếng Việt → `tools/build_docs.py` in ra thư mục tạm rồi chuyển về.
- `python.exe` của venv trên Windows là trình khởi chạy; đo tài nguyên phải lấy tiến trình con (`measure_resources.real_process`).
