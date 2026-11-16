# CLAUDE.md — Quy ước dự án OGK

OGK = OGK-Agent (Windows) + OGK-Server (FastAPI) + Dashboard (React). Khẩu hiệu: *"Công cụ đồng hành, không phải phần mềm theo dõi lén"*.
Đặc tả đầy đủ: `PROMPT_OGK.md`. Tiến độ: `PROGRESS.md`. Đối chiếu yêu cầu: `docs/TRACEABILITY.md`.

## Cấu trúc
- `server/app/` — FastAPI: `routers/` (API `/api/v1`), `models/` (SQLAlchemy), `services/` (nghiệp vụ), `security/` (mật khẩu, phiên, CSRF, AES-GCM, Ed25519), `jobs/` (dọn dữ liệu 90 ngày).
- `agent/ogk_agent/` — `core/` (chính sách, đếm giờ, chống chỉnh đồng hồ, cưỡng chế), `apps/`, `dns/`, `sync/`, `storage/`, `ipc/`, `tray/`, `platform/` (dev | windows service).
- `dashboard/` — Vite + React + TS; bản build `dashboard/dist` được commit, server phục vụ tĩnh.
- `tests/unit`, `tests/integration` — pytest, không cần Internet, không cần Admin.

## Lệnh
- Cài: `setup.bat` · Demo: `run_demo.bat` · Test: `run_tests.bat` (hoặc `.venv\Scripts\python -m pytest`).
- Build dashboard: `cd dashboard && ..\.tools\node\npm.cmd run build` (Node cục bộ ở `.tools\node`).
- Server: `https://localhost:8443` (TLS tự ký, chứng chỉ ở `certs/`).

## Quy ước
- Tên biến/hàm/tệp tiếng Anh; chú thích, docstring, chuỗi giao diện tiếng Việt có dấu.
- Mỗi tệp mở đầu bằng docstring nêu vai trò + mã yêu cầu (F1.3, NT4…). Chú thích giải thích *vì sao*.
- Tệp `.bat`: chỉ ASCII, CRLF, `cd /d "%~dp0"`.
- Sau mỗi thay đổi mã: chạy toàn bộ test.

## DANH MỤC CẤM (vi phạm = hỏng đồ án)
- C1 không đọc tin nhắn/email/tài liệu · C2 không ẩn tiến trình/dịch vụ, không chống gỡ kiểu mã độc
- C3 không gửi dữ liệu ra bên thứ ba (không CDN, không font mạng, không analytics)
- C4 không thử trên trẻ em thật / máy người khác khi chưa đồng ý
- Không thu: URL đầy đủ, tiêu đề cửa sổ, phím gõ, ảnh màn hình, clipboard. Không keyboard hook, không tắt Task Manager/Ctrl+Alt+Del, không "chế độ ẩn".
- Dữ liệu test không chứa tên miền người lớn — chỉ dùng `*.example`, `*.test`, `*.invalid`.
- Không bịa số liệu đo; ô chưa đo ghi `[SINH VIÊN ĐO VÀ ĐIỀN]`.
