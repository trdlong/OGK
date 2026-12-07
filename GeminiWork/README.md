# OpenGuard Kids Studio v3

> **Công cụ đồng hành minh bạch hỗ trợ quản lý sử dụng máy tính của trẻ em — KHÔNG PHẢI phần mềm theo dõi lén.**

OpenGuard Kids Studio v3 là bản thiết kế và xây dựng độc lập từ đầu (Kiến trúc hướng miền `guardcore` `/api/v2` + Windows Agent `guardagent` + Bảng điều khiển **Warm Ivory & Midnight Indigo Editorial Bento**), đáp ứng đầy đủ các nguyên tắc đạo đức **NT1–NT6**, yêu cầu chức năng **F1–F5**, **M1–M6** và danh mục sản phẩm bàn giao của đề tài HCMUS.

---

## 1. Kiến trúc & Điểm nhấn thiết kế

| Thành phần | Công nghệ & Kiến trúc | Điểm nổi bật |
|---|---|---|
| **Backend (`server/guardcore`)** | FastAPI + SQLAlchemy 2.0 (SQLite WAL) + Alembic + Pure-ASGI Middleware | 8 miền API `/api/v2/*`, mã hóa AES-256-GCM tại DB, Argon2id, chữ ký Ed25519 chống rollback chính sách, nhật ký kiểm toán chuỗi băm **SHA-256 Ledger**, chống replay TOTP 2FA, SSE + WebSocket thời gian thực |
| **Windows Agent (`agent/guardagent`)** | Python 3.11+ + `dnslib` + `psutil` + `pywin32` + `pystray` + `tkinter` | DNS Shield cục bộ (UDP+TCP, chặn DoH, ép SafeSearch IPv4 & triệt rò rỉ AAAA/HTTPS), trang chặn NT4 dual-stack `127.0.0.1` + `::1`, đồng hồ đơn điệu chống chỉnh giờ, đo thời gian trừ đuôi nhàn rỗi 5 phút (`GetTickCount64`), bảo vệ tiến trình chống đổi tên bằng SHA-256, biểu tượng khay luôn hiện hữu |
| **Web Studio (`dashboard`)** | React 19 + TypeScript + Vite (100% nội bộ, **0 request ra ngoài**) | Bản sắc thị giác **Warm Ivory & Midnight Indigo** (và chế độ tối **Observatory Navy**), thanh điều hướng nổi không sidebar, 5 không gian làm việc (`Gia đình`, `Quy tắc`, `Đối thoại`, `Thống kê`, `Bảo mật`), **Bộ mô phỏng DNS trực tiếp**, **Mã QR 2FA ISO-18004 SVG offline**, **Góc của con kiểu sách minh họa (Storybook Portal)** |

---

## 2. Chạy nhanh trên Windows (1 bước)

### Bước 1 — Cài đặt ban đầu (chỉ cần chạy lần đầu)
```bat
setup.bat
```
Lệnh sẽ tự động: tạo `.env` với khóa `OGK_MASTER_KEY` 256-bit ngẫu nhiên, sinh Lab Root CA & chứng chỉ TLS 1.2+ kèm mã ghim SPKI (`certs/spki_pin.txt`), biên dịch giao diện `dashboard/dist`, và khởi tạo dữ liệu mô phỏng an toàn (gắn nhãn `(Demo)`).

*(Tùy chọn để trình duyệt hiển thị ổ khóa HTTPS xanh không cảnh báo — không cần quyền Admin)*:
```bat
trust_ca.bat
```

### Bước 2 — Khởi chạy Demo hoàn chỉnh
```bat
run_demo.bat
```
Mở trình duyệt tại **`https://127.0.0.1:8443`** với các tài khoản mô phỏng:

| Vai trò | Email | Mật khẩu |
|---|---|---|
| **Phụ huynh (Parent)** | `parent@guard.lab` | `GuardParent#2026` |
| **Quản trị Lab (Ops Admin)** | `ops@guard.lab` | `GuardAdmin#2026` |
| **Góc của con (Child-View)** | Bấm nút **"Mở góc của con"** trên thẻ hồ sơ bé, hoặc tạo mã 6 số từ Khay hệ thống | Chỉ xem + nhận thưởng nhiệm vụ |

### Bước 3 — Dừng Demo & Chạy kiểm thử
```bat
stop_demo.bat
run_tests.bat
```
Kiểm thử E2E trực tiếp trên HTTPS + Microsoft Edge Playwright:
```bat
python tools\e2e_verify.py
```

---

## 3. Cam kết Nguyên tắc Đạo đức (NT1–NT6) & Danh mục Cấm

- **NT1 — Minh bạch tuyệt đối**: Biểu tượng khay hệ thống luôn hiển thị; khi khay bị tắt quá 60 giây, Agent dừng chế độ ẩn và ghi nhận trạng thái. Cửa sổ *"Mình đang được bảo vệ thế nào?"* giải thích rõ cho trẻ.
- **NT2 — Tối thiểu hóa dữ liệu (đúng 7 trường)**: Bảng `activity_events` chỉ lưu `ts`, `device_id`, `child_id`, `type`, `subject`, `duration_sec`, `policy_id`. **Tuyệt đối không** chụp màn hình, không ghi phím, không đọc nội dung tin nhắn/email/tài liệu, không đọc tiêu đề cửa sổ, không ghi âm/camera.
- **NT3 — Đối thoại hai chiều**: Trẻ chủ động gửi yêu cầu *"Xin thêm giờ"* (`more_time`) hoặc *"Báo chặn nhầm"* (`wrong_block`), phụ huynh phản hồi kèm lời nhắn và tự động nới hạn mức / mở khóa tên miền-ứng dụng.
- **NT4 — Giải thích rõ ràng**: Trang chặn cục bộ và thông báo khóa máy giải thích bằng ngôn ngữ thân thiện (tên miền/ứng dụng, lý do chính sách, thời gian mở lại, nút báo chặn nhầm).
- **NT5 — Báo cáo chung & Kiểm toán bất biến**: Trẻ xem cùng số liệu thời lượng và quy tắc với cha mẹ; mọi thay đổi chính sách được xâu chuỗi SHA-256 (`ledger_entries`) có nút kiểm tra toàn vẹn trực tiếp.
- **NT6 — Ngoại lệ khẩn cấp không thể chặn**: `tongdai111.vn`, `moet.gov.vn`, `chinhphu.vn` và đầu số `111`, `113`, `114`, `115` luôn được ưu tiên cho phép ở cả Server, Policy Engine và DNS Shield.

---

## 4. Cấu trúc thư mục & Tài liệu bàn giao

- [`docs/PRIVACY.md`](docs/PRIVACY.md) — Bảng kiểm kê dữ liệu đối chiếu 1-1 với ORM `schema_models.py`, chính sách lưu giữ 90 ngày và quyền xóa F3.4.
- [`docs/PRIVACY_CHO_EM.md`](docs/PRIVACY_CHO_EM.md) — Bản giải thích quyền riêng tư thân thiện dành cho trẻ em.
- [`docs/THREATMODEL.md`](docs/THREATMODEL.md) — Mô hình đe dọa STRIDE và đối chiếu kiểm soát OWASP ASVS.
- [`docs/TECHNICAL_REPORT_M1_M6.md`](docs/TECHNICAL_REPORT_M1_M6.md) — Báo cáo kỹ thuật đầy đủ các mô-đun M1–M6, F1–F5, NT1–NT6.
- [`docs/AI_USAGE.md`](docs/AI_USAGE.md) — Khai báo minh bạch việc sử dụng công cụ AI.
- [`agent/SERVICE_SETUP.md`](agent/SERVICE_SETUP.md) — Hướng dẫn cài đặt Windows Service, cấu hình DNS giữ DHCP và chính sách DoH trình duyệt.
