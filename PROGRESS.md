# PROGRESS — Tiến độ hiện thực OGK

Cập nhật sau mỗi giai đoạn. Phiên mới: đọc `PROMPT_OGK.md` + tệp này rồi làm tiếp từ giai đoạn chưa xong đầu tiên.

| GĐ | Nội dung | Trạng thái | Ghi chú |
|---|---|---|---|
| 0 | Môi trường, khung thư mục, git, setup.bat | Xong | Python 3.14 (`py -3`), Node 26.13.0 portable ở `.tools/node` (không có Node hệ thống). `setup.bat` chạy không lỗi |
| 1 | Server lõi | Xong | Argon2id, khóa tạm, phiên máy chủ, CSRF middleware, rate limit, IDOR (test 5), kiểm toán, TLS, Alembic |
| 2 | Chính sách, ghép đôi, heartbeat, WS | Xong | Test tích hợp 1–3 xanh (áp chính sách ~0,06 s; lệnh khẩn ~0,01 s đo trong test) |
| 3 | Agent lõi | Xong | Ghim chứng chỉ (HTTP + WS kiểm pin trước khi gửi token), hàng đợi ngoại tuyến, DPAPI. Test 4, 7 xanh |
| 4 | F1 thời gian | Xong (lõi + test) | 18 unit test F1. Chưa chạy demo GUI quota 3 phút thật trên màn hình (tránh khóa màn hình người dùng) — sẽ kiểm bằng `tools/e2e_demo_check.py` (Tray giả lập) ở Cổng A |
| 5 | F2 lọc ứng dụng/web | Xong (trừ F2.7 script tường lửa → GĐ9) | 200+ mục phân loại; test 8: chặn 30/30, 0 dương tính giả. Chưa chạy `nslookup -port=5353` thủ công |
| 6 | Tray UI | Xong | 10 cửa sổ chạy thử không lỗi (`--demo-windows`). Xem bằng mắt → CHUA_KIEM_CHUNG |
| 7 | Dashboard + chụp ảnh | Xong | 4 vòng chụp (106 ảnh/vòng), `docs/screenshots/DANH_GIA.md`; vòng cuối 0 lỗi console, 0 yêu cầu ra ngoài, 0 cuộn ngang |
| 8 | F3 báo cáo | Gần xong | Báo cáo, PDF/CSV, lưu 90 ngày, xóa toàn bộ đã có mã. **Còn:** test tích hợp 6 (xóa server + agent), unit test retention, PDF/CSV |
| 9 | Chế độ service | Một phần | `service.py`, `windows_impl.py` đã có. **Còn:** `install_agent_service.bat`, `uninstall_agent.bat`, `tools/browser_policy.bat` (+ gỡ), quy tắc tường lửa F2.7, `agent/HUONG_DAN_CAI_DICH_VU.md`, `docs/CHUA_KIEM_CHUNG.md` |
| Cổng A | | Chưa | Cần: `tools/e2e_demo_check.py` chạy trọn luồng mục 14 bước 1 (agent dev + Tray giả lập qua API cục bộ), README bản đầu, TRACEABILITY, rà danh mục cấm, thẻ `cong-a` |
| 10 | Tài liệu trọng tâm | Chưa | |
| Cổng B | | Chưa | |
| 11 | CÓ THÌ TỐT | Mã đã có phần lớn | F4.6 tạm nghỉ, F3.7 20-20-20, F1.7 nhiệm vụ, TOTP đã hiện thực; còn test riêng. F2.8 proxy HTTP chưa làm |
| 12 | BaoCao, GiaiThichCode | Chưa | |
| 13 | Nghiệm thu | Chưa | |

## Ghi chú kỹ thuật cho phiên sau
- Chạy test: `set PYTHONUTF8=1` rồi `.venv\Scripts\python -m pytest` (59 test xanh lúc commit GĐ6–7).
- Build dashboard: `cd dashboard && ..\.tools\node\npm.cmd run build` — `dist/` được commit.
- Chụp ảnh: `.venv\Scripts\python tools\screenshot_ui.py` (cần `pip install playwright`, dùng Edge có sẵn).
- `localhost` trên Windows phân giải ::1 trước → agent kết nối IPv4 trước (`sync/pinning.py::connect_tcp`).
- WebSocket: để thư viện `websockets` tự làm TLS rồi `check_pin(ws.socket)` trước khi gửi token (cách tự bọc socket TLS từng bị treo bắt tay).
