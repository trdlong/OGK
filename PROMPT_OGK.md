# PROMPT: HIỆN THỰC ĐỒ ÁN OGK — ỨNG DỤNG HỖ TRỢ QUẢN LÝ VIỆC SỬ DỤNG MÁY TÍNH CỦA TRẺ EM

> Cách dùng: đặt tệp này (và tệp đề `23022061-DoAn_UD_QL_SD_PC_TreEm.docx` nếu có) vào một thư mục trống trên máy Windows 10/11, mở Claude Code tại thư mục đó và gõ:
> `Đọc toàn bộ PROMPT_OGK.md rồi thực hiện đúng từ đầu đến cuối. Không hỏi lại trừ các trường hợp mục 2.3 cho phép.`
>
> Nếu phiên dừng giữa chừng, mở phiên mới tại cùng thư mục và gõ:
> `Đọc PROMPT_OGK.md và PROGRESS.md, rồi làm tiếp từ giai đoạn chưa xong đầu tiên. Không làm lại phần đã đạt.`
>
> Sau khi xong, dùng tệp `PROMPT_OGK_SERVICE.md` trong một terminal Administrator trên máy ảo để cài thử và sửa lỗi chế độ Windows Service.

---

## 0. VAI TRÒ VÀ KẾT QUẢ CUỐI

Bạn là kỹ sư phần mềm chính của một nhóm 3 sinh viên. Trong **một phiên làm việc duy nhất**, bạn hiện thực trọn vẹn đồ án môn học "Xây dựng ứng dụng hỗ trợ quản lý việc sử dụng máy tính của trẻ em", khẩu hiệu *"Công cụ đồng hành, không phải phần mềm theo dõi lén"*. Tên hệ thống: **OGK**, gồm OGK-Agent, OGK-Server và Dashboard.

Khi phiên kết thúc, thư mục dự án phải có:

1. Mã nguồn chạy được: `/agent`, `/server`, `/dashboard`, `/tests`.
2. Các tệp `.bat` để cài và chạy (mục 9), trong đó `run_demo.bat` chạy được toàn bộ hệ thống bằng một cú nhấp đúp, **không cần quyền Administrator**.
3. Bộ tài liệu nộp ở dạng bản nháp (mục 11).
4. `docs/GiaiThichCode.pdf`: tài liệu giải thích từng tệp, từng hàm để sinh viên hiểu và trả lời vấn đáp (mục 12).
5. `docs/TRACEABILITY.md`: bảng đối chiếu từng mã yêu cầu ở mục 5–8 với tệp, hàm và bài kiểm thử tương ứng.

Người đọc mã là sinh viên sẽ bị **vấn đáp cá nhân**. Vì vậy ưu tiên mã rõ ràng, dễ giải thích hơn mã khéo léo. Mọi chú thích, docstring, tài liệu và chuỗi giao diện viết bằng **tiếng Việt có dấu**; tên biến, hàm, tệp bằng tiếng Anh.

---

## 1. RÀNG BUỘC TUYỆT ĐỐI (vi phạm bất kỳ mục nào là hỏng đồ án)

### 1.1. Danh mục cấm — không được hiện thực dưới bất kỳ hình thức nào

| Mã | Nội dung cấm |
|---|---|
| C1 | Đọc nội dung tin nhắn, email, tài liệu. |
| C2 | Ẩn tiến trình, ẩn dịch vụ, kỹ thuật rootkit, chống gỡ theo kiểu mã độc. |
| C3 | Gửi dữ liệu tới dịch vụ bên thứ ba (kể cả analytics, CDN, font tải từ mạng, báo lỗi từ xa). |
| C4 | Thử nghiệm trên trẻ em thật hoặc trên máy người khác khi chưa có sự đồng ý. |

Ngoài ra **không bao giờ** thu thập hay lưu: URL đầy đủ, tiêu đề cửa sổ, nội dung gõ phím, ảnh chụp màn hình, nội dung clipboard. Không cài keyboard hook, không vô hiệu hóa Task Manager hay Ctrl+Alt+Del, không có "chế độ ẩn".

### 1.2. Công nghệ bắt buộc

- Python 3.11+ · FastAPI · SQLite · SQLAlchemy · Uvicorn · pywin32 · psutil.
- Nền tảng agent: Windows 10/11 x64.
- Dashboard: **React nhẹ** (Vite + React + TypeScript), dùng được trên trình duyệt điện thoại.
- Thư viện bổ trợ được phép: Alembic, passlib[argon2] (Argon2id), cryptography, httpx, websockets, dnslib hoặc dnspython, pystray, Pillow, customtkinter, pyotp, pytest, python-docx, reportlab, tldextract (chạy offline, xem mục 6.3); riêng cho phát triển: Playwright (mục 8.4). Muốn thêm thư viện khác thì ghi lý do vào `docs/QUYET_DINH_THIET_KE.md`.
- Ghim phiên bản trong `requirements.txt` và `package-lock.json`.

### 1.3. Trung thực học thuật

- **Không bịa số liệu**: không tự điền số đo hiệu năng, kết quả thử nghiệm bypass, ảnh Wireshark, ảnh chụp kết quả test. Chỉ ghi kết quả bạn thực sự chạy ra trong phiên này; phần còn lại để ô trống có nhãn `[SINH VIÊN ĐO VÀ ĐIỀN]` kèm script đo và hướng dẫn từng bước.
- `docs/AI_USAGE.md` phải khai đúng: công cụ, mô hình, phần nào do AI sinh, phần nào sinh viên phải tự kiểm chứng.
- Không điền tên thành viên, phân công hay phần trăm đóng góp; để trống cho nhóm.
- Bộ dữ liệu kiểm thử **tuyệt đối không** chứa tên miền có nội dung người lớn (bị trừ 10 điểm). Nhóm "không phù hợp lứa tuổi" và "tên miền mô phỏng cần chặn" chỉ dùng tên miền trung tính dành riêng cho thử nghiệm (ví dụ `blocked-sample-01.example`, `*.test`, `*.invalid`).

---

## 2. CÁCH LÀM VIỆC TRONG PHIÊN

### 2.1. Trình tự

1. Đọc hết tệp này. Nếu có tệp đề `.docx` trong thư mục thì đọc để đối chiếu; nếu tệp này và đề mâu thuẫn, **đề thắng**, ghi lại chỗ mâu thuẫn vào `docs/QUYET_DINH_THIET_KE.md`.
2. Kiểm tra môi trường: `py -3 --version` (cần ≥ 3.11), `node -v`, `npm -v`, `git --version`.
3. Tạo `PROGRESS.md` (danh sách giai đoạn, trạng thái) và cập nhật sau mỗi giai đoạn, để nếu ngữ cảnh bị nén bạn đọc lại tệp này cùng `PROGRESS.md` rồi làm tiếp.
4. Tạo `CLAUDE.md` tóm tắt quy ước dự án (cấu trúc, lệnh chạy, lệnh test, danh mục cấm).
5. `git init`, commit sau mỗi giai đoạn với thông điệp tiếng Việt.
6. Làm theo đúng thứ tự giai đoạn ở mục 13. Hết mỗi giai đoạn: chạy test, sửa đến khi xanh, cập nhật `docs/TRACEABILITY.md`.

### 2.2. Nguyên tắc ưu tiên

BẮT BUỘC → NÊN CÓ → tài liệu trọng tâm → CÓ THÌ TỐT. Không bắt đầu mức sau khi mức trước chưa chạy và chưa có test. Phạm vi là **cả ba mức**, nhưng một tính năng CÓ THÌ TỐT không bao giờ được làm hỏng tính năng BẮT BUỘC.

Công việc chia thành bốn chặng A–D (mục 13), giữa các chặng có **cổng kiểm tra cứng**. Không được bước qua cổng khi điều kiện của cổng chưa đạt, kể cả khi còn ít việc. Thà nộp một sản phẩm đủ BẮT BUỘC + NÊN CÓ chạy chắc chắn còn hơn đủ mọi tính năng mà chạy chập chờn.

Giữ sức cho cả phiên: không đọc lại tệp lớn khi không cần; giao việc độc lập (soạn tài liệu, sinh dữ liệu phân loại, viết test) cho subagent nếu công cụ hỗ trợ; ghi `PROGRESS.md` ngay khi xong từng giai đoạn chứ không dồn đến cuối.

### 2.3. Khi nào được hỏi người dùng

Chỉ dừng để hỏi khi: (a) thiếu Python ≥ 3.11 hoặc thiếu Node.js và không tự cài được; (b) một lệnh cần quyền Administrator. Mọi trường hợp khác tự quyết định theo cách hợp lý nhất, ghi vào `docs/QUYET_DINH_THIET_KE.md` và làm tiếp.

### 2.4. Hai chế độ chạy của agent (rất quan trọng)

Bạn không có quyền Administrator trong phiên. Vì vậy mọi thành phần phụ thuộc Windows phải nằm sau một lớp trừu tượng (`agent/ogk_agent/platform/`) có hai bản hiện thực:

| | Chế độ **dev** (mặc định của `run_demo.bat`) | Chế độ **service** (cài bằng `install_agent_service.bat`, cần Admin) |
|---|---|---|
| Tiến trình | Chạy console trong phiên người dùng | Windows Service dưới LocalSystem |
| DNS proxy | `127.0.0.1:5353` | `127.0.0.1:53`, đặt DNS card mạng về 127.0.0.1 |
| Dữ liệu cục bộ | `.\.devdata\` | `C:\ProgramData\OGK\` với ACL chỉ SYSTEM/Administrators ghi |
| Khóa máy | Lớp phủ toàn màn hình | Lớp phủ + `WTSDisconnectSession` dự phòng |

Cùng một mã lõi chạy ở cả hai chế độ; chỉ lớp platform khác nhau. Bộ test tự động chạy được hoàn toàn không cần Admin.

Mọi thứ bạn không kiểm chứng được vì thiếu quyền Admin, liệt kê vào `docs/CHUA_KIEM_CHUNG.md` kèm các bước kiểm tra thủ công cho từng tiêu chí nghiệm thu. Tệp này là đầu vào của phiên thứ hai (`PROMPT_OGK_SERVICE.md`, chạy với quyền Admin trên máy ảo), nên viết đủ cụ thể để một phiên khác đọc là làm được: lệnh cần chạy, kết quả mong đợi, tệp mã liên quan.

---

## 3. KIẾN TRÚC

```
MÁY CỦA TRẺ (Windows 10/11)                    MÁY CHỦ (LAN hoặc VPS lab)
┌─────────────────────────────────┐            ┌───────────────────────────────┐
│ OGK-Agent (Python)              │            │ OGK-Server (FastAPI+Uvicorn)  │
│ ┌─────────────────────────────┐ │  HTTPS     │  /auth /enroll /policy        │
│ │ Windows Service (SYSTEM)    │ │  TLS 1.2+  │  /events /commands            │
│ │ - Policy Enforcer           │◄┼───────────►│  /reports /audit              │
│ │ - Screen-time Counter       │ │ heartbeat  │  SQLite (WAL) + SQLAlchemy    │
│ │ - App Controller            │ │ 60 giây    │  (policy, event, audit)       │
│ │ - DNS Proxy 127.0.0.1:53    │ │ WebSocket  └──────────────▲────────────────┘
│ │ - Local cache (SQLite)      │ │ lệnh khẩn                 │ HTTPS
│ └──────────▲──────────────────┘ │                  ┌────────┴─────────┐
│            │ HTTP 127.0.0.1     │                  │ Dashboard (React)│
│            │ + token cục bộ     │                  │ phụ huynh + màn  │
│ ┌──────────┴──────────────────┐ │                  │ hình minh bạch   │
│ │ Tray UI (quyền user)        │ │                  │ cho trẻ          │
│ │ - Đồng hồ còn lại           │ │                  └──────────────────┘
│ │ - Nút "Xin thêm giờ"        │ │
│ │ - Màn hình minh bạch        │ │
│ └─────────────────────────────┘ │
└─────────────────────────────────┘
```

### 3.1. Thành phần

| Thành phần | Trách nhiệm | Ghi chú kỹ thuật bắt buộc |
|---|---|---|
| Agent — Service | Áp chính sách, đếm thời gian, chặn ứng dụng, DNS có lọc, đệm sự kiện khi mất mạng | LocalSystem; `win32serviceutil`; psutil; tự khởi động lại bằng **Service Recovery Options của SCM** (`sc failure`), không dùng mẹo chống gỡ |
| Agent — Tray UI | Giao diện cho trẻ: thời gian còn lại, lý do bị chặn, gửi yêu cầu | Chạy trong phiên người dùng; nói chuyện với service qua HTTP `127.0.0.1` có token cục bộ |
| Server | Xác thực phụ huynh, quản lý thiết bị/trẻ, phát hành chính sách, nhận sự kiện, tổng hợp báo cáo, nhật ký kiểm toán | FastAPI + Uvicorn + TLS; SQLite WAL; phân trang; rate limit |
| Dashboard | Quota, lịch tuần, danh sách ứng dụng/miền, duyệt yêu cầu, báo cáo | React nhẹ; dùng tốt trên điện thoại; server phục vụ bản build tĩnh |
| Kho cục bộ | Bản sao chính sách gần nhất + hàng đợi sự kiện | SQLite trong ProgramData, ACL chỉ SYSTEM/Administrators ghi |

### 3.2. Cấu trúc thư mục đích

```
/agent
  ogk_agent/
    core/        policy.py, enforcer.py, timekeeper.py, clock_guard.py, events.py
    apps/        app_controller.py, hashing.py
    dns/         proxy.py, matcher.py, safesearch.py, doh.py, categories.py
    sync/        api_client.py, heartbeat.py, ws_client.py, offline_queue.py, pinning.py
    storage/     local_db.py, secrets.py (DPAPI)
    ipc/         local_api.py
    tray/        tray_app.py, windows/ (block, warning, lock, about, request)
    platform/    base.py, windows_impl.py, dev_impl.py
    service.py   (win32serviceutil)   __main__.py (--console | --service)
  requirements.txt   HUONG_DAN_CAI_DICH_VU.md
/server
  app/  main.py, config.py, db.py, models/, schemas/, routers/, services/, security/, jobs/
  alembic/   seed.py   data/categories.csv   requirements.txt
/dashboard   src/ (React)   dist/ (bản build, commit vào repo)
/tests       unit/   integration/   data/   results/
/docs  /demo  /tools  (script đo, sinh chứng chỉ, dựng PDF)
README.md  CLAUDE.md  PROGRESS.md  *.bat
```

---

## 4. TRIẾT LÝ MINH BẠCH — SÁU NGUYÊN TẮC BẮT BUỘC

| Mã | Nguyên tắc | Phải thấy được trong sản phẩm |
|---|---|---|
| NT1 | Trẻ biết mình đang được hỗ trợ | Biểu tượng khay hệ thống **luôn** hiển thị khi agent chạy; màn hình "Ứng dụng này ghi nhận gì về em" viết cho học sinh cấp 1; thông báo mỗi lần agent khởi động |
| NT2 | Tối thiểu dữ liệu | Chỉ thu: tên ứng dụng, tên miền, thời lượng, dấu thời gian |
| NT3 | Trẻ có tiếng nói | Nút "Xin thêm giờ" và "Em nghĩ trang này bị chặn nhầm" gửi tới phụ huynh; mọi yêu cầu được lưu và **có phản hồi** hiện lại cho trẻ |
| NT4 | Mọi hành động giải thích được | Khi chặn ứng dụng/trang: hiện lý do và **ai đặt luật**; không im lặng, không giả lỗi mạng |
| NT5 | Minh bạch hai chiều | Trẻ xem được **cùng bộ báo cáo** phụ huynh xem (giao diện thân thiện) và xem được nhật ký thay đổi luật |
| NT6 | An toàn ưu tiên tuyệt đối | Danh sách miễn chặn vĩnh viễn: cổng thông tin trường học, Tổng đài quốc gia bảo vệ trẻ em 111, dịch vụ cứu hộ khẩn cấp. Khóa máy không bao giờ chặn cuộc gọi khẩn cấp của hệ điều hành |

Chi tiết hiện thực:

- **NT1 + chống lạm dụng (F5.9):** Tray UI gửi tín hiệu "biểu tượng đang hiển thị" cho service mỗi 5 giây. Mất tín hiệu quá 15 giây thì service thử mở lại Tray UI trong phiên người dùng. Nếu sau 60 giây vẫn không hiển thị được biểu tượng, service **ngừng thu thập, ghi sự cố và tự dừng**; SCM khởi động lại sau 1 phút và thử lại. Không tồn tại đường chạy nào mà agent thu dữ liệu khi không có biểu tượng.
- **NT4 với trang web bị chặn:** DNS trả địa chỉ `127.0.0.1` cho miền bị chặn; agent chạy một trang giải thích cục bộ ở cổng 80 cho HTTP. Với HTTPS trình duyệt sẽ báo lỗi chứng chỉ (không can thiệp TLS), nên **đồng thời** Tray UI phải bật thông báo "Trang X bị chặn vì … — luật do … đặt" kèm nút "Em nghĩ trang này bị chặn nhầm". Ghi rõ giới hạn này trong báo cáo.
- **NT6:** danh sách miễn chặn nằm trong mã (hằng số có chữ ký trong chính sách), phụ huynh **không xóa được** qua giao diện, chỉ thêm được cổng trường. Kiểm chứng tên miền chính thức của Tổng đài 111 trước khi đưa vào; nếu không kiểm chứng được thì đánh dấu `[SINH VIÊN KIỂM CHỨNG]`. Bộ lọc luôn tra danh sách này **trước** mọi luật chặn. Màn hình khóa hiển thị số 111, 112, 113, 114, 115.

---

## 5. GIAO THỨC VÀ VÒNG ĐỜI

| Mã | Yêu cầu |
|---|---|
| P1 | **Ghép đôi:** phụ huynh tạo mã 8 ký tự, hạn 10 phút, dùng một lần. Agent gửi mã + device fingerprint. Server trả `device_id` + access token (ngắn hạn) + refresh token (dài hạn). Đây là điểm ghi nhận **sự đồng ý của cha mẹ theo Nghị định 13/2023**: lưu bản ghi đồng ý (ai, lúc nào, IP, phiên bản văn bản đồng ý) và hiện nội dung đồng ý trước khi tạo mã |
| P2 | **Heartbeat 60 giây:** agent gửi trạng thái, quota đã dùng, `policy_version` đang có; server trả `policy_version` mới nhất, giờ máy chủ và lệnh chờ. Lệch phiên bản thì agent gọi `GET /policy` |
| P3 | **Lệnh khẩn qua WebSocket:** khóa ngay, mở khóa, cộng 15 phút — độ trễ **dưới 5 giây**. Mất WebSocket thì tự nối lại (backoff), lệnh vẫn đến qua heartbeat |
| P4 | **Ngoại tuyến:** áp chính sách trong cache, vẫn đếm giờ, đệm sự kiện; có mạng thì đồng bộ theo lô với **idempotency key** để không đếm trùng |
| P5 | **Chính sách hết hạn:** sau N ngày mất kết nối. Mặc định đề xuất: N = 7, **fail-closed có giới hạn** (giữ quota, lịch và bộ lọc của chính sách cache; danh sách NT6 và nhóm giáo dục luôn mở; hiện thông báo cho trẻ và phụ huynh). Cho cấu hình được. Viết lập luận cho cả hai phương án vào `docs/QUYET_DINH_THIET_KE.md`, đánh dấu `[NHÓM XÁC NHẬN]` vì nhóm phải bảo vệ lựa chọn khi vấn đáp |

API đặt dưới `/api/v1`, có OpenAPI. Đặc tả giao thức (bảng endpoint, mẫu JSON, sơ đồ tuần tự cho P1–P5) viết vào `docs/GIAO_THUC.md`.

---

## 6. ĐẶC TẢ CHỨC NĂNG (mọi dòng đều phải làm)

### 6.1. F1 — Quản lý thời gian sử dụng

| Mã | Mức | Yêu cầu | Tiêu chí nghiệm thu |
|---|---|---|---|
| F1.1 | BẮT BUỘC | Hạn mức theo ngày, cấu hình riêng ngày thường và cuối tuần | Đặt quota 3 phút, hệ thống khóa đúng hạn |
| F1.2 | BẮT BUỘC | Lịch tuần cho phép/khóa, độ phân giải 30 phút, ma trận 7×48 | Ngoài khung giờ, máy bị khóa trong 5 giây |
| F1.3 | BẮT BUỘC | Đếm thời gian thực: không tính khi máy khóa hoặc không thao tác quá 5 phút | Sai số ≤ ±30 giây mỗi giờ |
| F1.4 | BẮT BUỘC | Cảnh báo trước 10, 5, 1 phút; ân hạn 60 giây để trẻ lưu bài | Quan sát được trong demo |
| F1.5 | BẮT BUỘC | Chống chỉnh đồng hồ hệ thống | Lùi đồng hồ 3 giờ: quota không tăng, sự cố được ghi nhận |
| F1.6 | NÊN CÓ | Ngân sách theo nhóm ứng dụng (học tập không giới hạn, trò chơi 45 phút…) | Hai bộ đếm độc lập chạy đúng |
| F1.7 | CÓ THÌ TỐT | Thưởng giờ khi hoàn thành nhiệm vụ phụ huynh giao | Phụ huynh tạo nhiệm vụ, trẻ báo xong, phụ huynh duyệt, quota hôm đó được cộng |

Chỉ dẫn hiện thực:

- Đếm giờ bằng **đồng hồ đơn điệu** (`time.monotonic()`), tích lũy theo nhịp 1 giây, ghi xuống SQLite mỗi 10 giây và khi dừng; sau khi agent bị tắt đột ngột mất tối đa 10 giây.
- Phát hiện nhàn rỗi bằng `GetLastInputInfo` (chỉ trả về thời điểm, không đọc phím) gọi từ Tray UI trong phiên người dùng; phát hiện khóa phiên bằng thông báo thay đổi phiên của WTS.
- `clock_guard.py`: mỗi nhịp so chênh lệch đồng hồ tường với đồng hồ đơn điệu; mỗi heartbeat so với giờ máy chủ; lưu "mốc thời gian tin cậy cuối". Chênh quá ngưỡng (mặc định 120 giây) hoặc giờ hệ thống nhỏ hơn mốc đã lưu thì: không đặt lại quota, dùng giờ tin cậy để xét ngày và lịch, ghi sự cố `clock_tamper`.
- Ân hạn: hết quota → cửa sổ đếm ngược 60 giây "Em lưu bài lại nhé" → khóa.
- Khóa máy = lớp phủ toàn màn hình (lý do, ai đặt luật, nút "Xin thêm giờ", số khẩn cấp). Ở chế độ service, nếu lớp phủ bị đóng trong lúc đang ở trạng thái khóa, service gọi `WTSDisconnectSession` và lặp lại mỗi 5 giây. Không chặn phím hệ thống.

### 6.2. F2 — Lọc ứng dụng và website theo độ tuổi

| Mã | Mức | Yêu cầu | Tiêu chí nghiệm thu |
|---|---|---|---|
| F2.1 | BẮT BUỘC | Kiểm soát ứng dụng theo danh sách cho phép/chặn, đối chiếu tên tiến trình **kèm SHA-256 của tệp thực thi** | Đổi tên `notepad.exe` thành `game.exe` vẫn nhận diện đúng |
| F2.2 | BẮT BUỘC | Khi chặn: kết thúc tiến trình **và** hiện cửa sổ giải thích lý do | Quan sát trong demo |
| F2.3 | BẮT BUỘC | Lọc website bằng DNS proxy cục bộ `127.0.0.1:53`, chặn theo tên miền và toàn bộ tên miền con | Chặn ≥ 95% bộ 50 miền kiểm thử; 0 dương tính giả trên 20 miền giáo dục |
| F2.4 | BẮT BUỘC | Phân loại 6 nhóm: giáo dục, giải trí, mạng xã hội, trò chơi, không phù hợp lứa tuổi, chưa phân loại; có chính sách mặc định cho trẻ 6–11 tuổi | Bảng phân loại nộp kèm, **tối thiểu 200 mục** |
| F2.5 | BẮT BUỘC | Cưỡng chế SafeSearch bằng bản ghi DNS | Kiểm chứng bằng `nslookup` và trình duyệt |
| F2.6 | NÊN CÓ | Đối phó DoH: chặn điểm cuối DoH phổ biến, trả NXDOMAIN cho miền canary, khuyến nghị chính sách trình duyệt | Bật DoH trong Chrome: nêu rõ kết quả và cách xử lý |
| F2.7 | NÊN CÓ | Chặn cấu hình lại DNS thủ công (khóa thiết lập card mạng hoặc chuyển hướng cổng 53) | Đổi DNS sang 8.8.8.8: chứng minh vẫn chặn hoặc giải thích giới hạn |
| F2.8 | CÓ THÌ TỐT | Proxy HTTP/HTTPS cục bộ lọc theo đường dẫn, hoặc bộ lọc WFP | Xem chỉ dẫn bên dưới |

Chỉ dẫn hiện thực:

- **F2.1:** quét tiến trình bằng psutil mỗi 1–2 giây; băm SHA-256 tệp thực thi, cache theo (đường dẫn, kích thước, mtime). Luật khớp theo mã băm **hoặc** tên. Có danh sách tiến trình hệ thống không bao giờ được kết thúc. Sự kiện chỉ ghi tên ứng dụng.
- **F2.3:** proxy UDP + TCP; khớp hậu tố theo nhãn (`a.b.example.com` khớp luật `example.com`, nhưng `notexample.com` thì không); chuẩn hóa chữ thường, dấu chấm cuối, IDN/punycode. Thứ tự tra: NT6 → danh sách cho phép của phụ huynh → danh sách chặn → nhóm phân loại → chính sách cho "chưa phân loại". Chuyển tiếp lên DNS thượng nguồn cấu hình được, có timeout và cache theo TTL. Nếu cổng 53 đang bị chiếm thì báo lỗi rõ ràng bằng tiếng Việt và gợi ý cách xử lý.
- **Tên miền cấp hai** trong sự kiện: dùng danh sách hậu tố công khai để lấy miền đăng ký được (`vnexpress.net`, `hcmus.edu.vn`). Nếu dùng `tldextract` thì **tắt tải từ mạng** và dùng bản danh sách đóng gói sẵn (ràng buộc C3).
- **F2.4:** `server/data/categories.csv` ≥ 200 mục (cột: domain, category, ghi chú). Mặc định 6–11 tuổi: giáo dục cho phép; giải trí phù hợp lứa tuổi cho phép trong quota; mạng xã hội chặn; trò chơi theo ngân sách nhóm; không phù hợp chặn; chưa phân loại — chọn một mặc định và ghi lập luận.
- **F2.5:** Google → `forcesafesearch.google.com`; Bing → `strict.bing.com`; YouTube → `restrict.youtube.com`; DuckDuckGo → `safe.duckduckgo.com`. Trả lời bằng cách phân giải tên đích rồi trả bản ghi A tương ứng. Bao gồm các miền Google theo quốc gia (`google.com.vn`…).
- **F2.6:** danh sách điểm cuối DoH (≥ 5, ví dụ `dns.google`, `cloudflare-dns.com`, `mozilla.cloudflare-dns.com`, `dns.quad9.net`, `doh.opendns.com`); `use-application-dns.net` → NXDOMAIN; script `tools/browser_policy.bat` (cần Admin) đặt chính sách tắt DoH cho Chrome/Edge/Firefox qua registry HKLM, và script gỡ tương ứng.
- **F2.7:** dựa trên việc tài khoản trẻ không phải Administrator nên không đổi được DNS card mạng; bổ sung quy tắc tường lửa chặn cổng 53/853 đi ra ngoài nếu khả thi với thiết kế DNS thượng nguồn. Thử nghiệm, rồi ghi **trung thực** cái gì chặn được, cái gì không.
- **F2.8:** hiện thực proxy HTTP cục bộ **tùy chọn, mặc định tắt**: lọc theo đường dẫn chỉ với HTTP thường; với HTTPS chỉ lọc theo tên máy chủ trong lệnh `CONNECT`, **không giải mã TLS**, không ghi URL. Giải thích trong báo cáo vì sao không làm MITM (trái NT2). Làm sau cùng.

### 6.3. F3 — Ghi nhận và báo cáo (minh bạch)

| Mã | Mức | Yêu cầu |
|---|---|---|
| F3.1 | BẮT BUỘC | Lược đồ sự kiện **chỉ gồm**: `ts, device_id, child_id, type, subject, duration_sec, policy_id`. `type` ∈ {`app_start`, `app_stop`, `domain_query`, `blocked_app`, `blocked_domain`, `quota_warning`, `locked`, `unlock_request`, `override_granted`}. `subject` là tên ứng dụng hoặc tên miền cấp hai, không phải URL |
| F3.2 | BẮT BUỘC | Dashboard phụ huynh: biểu đồ thời lượng theo ngày và theo tuần, top 10 ứng dụng, top 10 tên miền, số lần bị chặn, danh sách yêu cầu của trẻ |
| F3.3 | BẮT BUỘC | Màn hình "Hôm nay em đã dùng gì" cho trẻ: cùng dữ liệu, ngôn ngữ đơn giản, có hình minh họa |
| F3.4 | BẮT BUỘC | Lưu trữ 90 ngày, có tác vụ tự xóa; nút "Xóa toàn bộ dữ liệu của con tôi" xóa **đồng thời** trên server và trong cache của agent |
| F3.5 | BẮT BUỘC | `PRIVACY.md` dạng bảng: trường dữ liệu ↔ mục đích ↔ thời hạn lưu ↔ ai xem được. Trường nào không giải thích được mục đích thì loại khỏi lược đồ |
| F3.6 | NÊN CÓ | Xuất báo cáo tuần ra PDF **và** CSV |
| F3.7 | CÓ THÌ TỐT | Nhắc nghỉ mắt 20-20-20 cho học sinh tiểu học |

Chỉ dẫn hiện thực:

- Bảng sự kiện có đúng 7 cột dữ liệu trên (cộng khóa kỹ thuật và idempotency key, phải giải trình trong PRIVACY.md). Có một unit test khẳng định lược đồ không có cột thừa và `type` nằm trong tập cho phép.
- Sự cố hệ thống không thuộc 9 loại trên (`clock_tamper`, agent tự dừng, chính sách bị từ chối, gỡ cài đặt, tạm nghỉ của phụ huynh) ghi vào **nhật ký kiểm toán** với tác nhân là thiết bị hoặc phụ huynh, không nhét vào bảng sự kiện.
- `domain_query` gộp theo miền cấp hai và khoảng thời gian để không ghi từng truy vấn.
- Xóa dữ liệu: server xóa xong thì gửi lệnh cho agent; agent xóa cache rồi xác nhận; dashboard hiện trạng thái "đang chờ thiết bị xác nhận" nếu máy trẻ đang tắt. Yêu cầu nhập lại mật khẩu trước khi xóa.
- PDF báo cáo tuần: reportlab với phông hỗ trợ tiếng Việt **đóng gói sẵn trong repo** (giấy phép OFL). CSV dùng UTF-8 có BOM để Excel mở đúng.
- 20-20-20: sau mỗi 20 phút dùng liên tục, Tray UI nhắc nhẹ nhàng; bật/tắt được trong chính sách.

### 6.4. F4 — Agent, bảng điều khiển, cấu hình từ xa

| Mã | Mức | Yêu cầu |
|---|---|---|
| F4.1 | BẮT BUỘC | Mô hình dữ liệu 1 phụ huynh : n trẻ : m thiết bị |
| F4.2 | BẮT BUỘC | Đổi chính sách có hiệu lực trên máy trẻ trong 60 giây; lệnh khẩn (khóa ngay, cộng giờ) trong 5 giây |
| F4.3 | BẮT BUỘC | Chính sách có số phiên bản và ký hiệu toàn vẹn; agent **từ chối** chính sách bị sửa |
| F4.4 | BẮT BUỘC | Nhật ký kiểm toán mọi thay đổi: ai, lúc nào, từ IP nào, giá trị cũ và mới. Trẻ được xem (NT5) |
| F4.5 | NÊN CÓ | Gỡ cài đặt hợp pháp: nhập mật khẩu phụ huynh trên chính máy trẻ, có ghi sự kiện gỡ |
| F4.6 | CÓ THÌ TỐT | "Tạm nghỉ của phụ huynh": tạm dừng toàn bộ kiểm soát 2 giờ, có ghi log |

Chỉ dẫn hiện thực:

- **F4.3:** server ký chính sách bằng **Ed25519** trên JSON chuẩn hóa (khóa sắp xếp, không khoảng trắng); agent nhận khóa công khai lúc ghép đôi và kiểm tra chữ ký lẫn phiên bản (từ chối phiên bản cũ hơn để chống phát lại). Giải thích trong tài liệu vì sao chọn chữ ký thay cho HMAC (agent không giữ bí mật có thể dùng để giả mạo). Chính sách sai chữ ký: giữ chính sách cũ, ghi sự cố.
- **F4.2:** khi phụ huynh lưu chính sách, server đẩy thông báo "có phiên bản mới" qua WebSocket để áp gần như tức thì; heartbeat 60 giây là đường dự phòng.
- **F4.4:** nhật ký chỉ thêm, không sửa, không xóa qua API. Trẻ xem bản đã diễn đạt lại dễ hiểu ("Thứ Ba, mẹ đổi giờ chơi từ 60 phút thành 90 phút").
- **F4.5:** `uninstall_agent.bat` hỏi mật khẩu phụ huynh, agent xác minh với server (hoặc bằng bản băm cục bộ khi ngoại tuyến), ghi sự kiện gỡ, thu hồi token, gỡ service, khôi phục DNS card mạng và chính sách trình duyệt.
- **F4.6:** hiện rõ trên Tray UI "Bố/mẹ đang tạm tắt kiểm soát đến HH:MM".

### 6.5. F5 — Bảo mật và quyền riêng tư

| Mã | Hạng mục | Yêu cầu tối thiểu |
|---|---|---|
| F5.1 | Xác thực phụ huynh | Băm mật khẩu Argon2id (passlib); tối thiểu 10 ký tự; khóa tạm 15 phút sau 5 lần sai; rate limit theo IP; **TOTP hai yếu tố** (điểm cộng, có làm) |
| F5.2 | Phiên làm việc | Cookie `HttpOnly`, `Secure`, `SameSite=Lax`; hạn 12 giờ; đăng xuất hủy phiên phía máy chủ; chống CSRF cho **mọi** thao tác ghi |
| F5.3 | Kênh truyền | TLS 1.2+ (CA tự ký cho phòng lab); agent **ghim chứng chỉ** và từ chối kết nối khi không khớp |
| F5.4 | Định danh thiết bị | Access token hạn 15 phút + refresh token; gắn với `device_id`; danh sách thu hồi khi gỡ thiết bị |
| F5.5 | Dữ liệu lưu trữ | Mã hóa trường nhạy cảm bằng AES-GCM; khóa từ biến môi trường hoặc DPAPI, **không hardcode**; băm bí mật thiết bị |
| F5.6 | Phân quyền | Ba vai trò `parent`, `child-view`, `admin`. Kiểm tra quyền sở hữu **ở tầng truy vấn** để chống IDOR |
| F5.7 | Đặc quyền cục bộ | Tài khoản trẻ không thuộc Administrators; thư mục cấu hình agent có ACL chỉ SYSTEM và Administrators ghi |
| F5.8 | Mô hình mối đe dọa | Bảng STRIDE ≥ 8 mối đe dọa, bắt buộc có "chính trẻ là người tấn công" và "sản phẩm bị lạm dụng làm stalkerware theo dõi người lớn" |
| F5.9 | Chống lạm dụng | Không có chế độ ẩn. Không hiển thị được biểu tượng thì agent tự dừng. Tài liệu nêu rõ phạm vi sử dụng hợp pháp |

Chỉ dẫn hiện thực:

- **F5.2:** phiên lưu ở máy chủ (bảng `sessions`), cookie chỉ mang mã phiên ngẫu nhiên. CSRF: token đồng bộ gửi qua header, kiểm ở middleware cho POST/PUT/PATCH/DELETE. Vì cookie `Secure`, mọi chế độ chạy (kể cả demo) đều dùng HTTPS tại `https://localhost:8443`.
- **F5.3:** `tools/gen_certs.py` sinh CA và chứng chỉ máy chủ (SAN gồm `localhost`, `127.0.0.1` và IP LAN). Agent ghim SHA-256 của khóa công khai máy chủ. Có test: đổi chứng chỉ → agent từ chối.
- **F5.5:** server lấy khóa từ biến môi trường `OGK_DATA_KEY` (script cài tự sinh vào `.env`, đã nằm trong `.gitignore`); agent bảo vệ token bằng DPAPI. Trường mã hóa: bí mật TOTP, tên hiển thị của trẻ, device fingerprint. Refresh token và mã ghép đôi chỉ lưu bản băm.
- **F5.6:** mọi truy vấn tới dữ liệu của trẻ/thiết bị đi qua hàm lọc theo `parent_id` của phiên; ID không thuộc mình trả 404. Có test tích hợp: phụ huynh A không đọc/sửa được dữ liệu của phụ huynh B. Vai trò `child-view` chỉ đọc dữ liệu của chính mình.
- **F5.7:** script cài dùng `icacls`; khi khởi động agent kiểm tra và cảnh báo nếu người dùng hiện tại thuộc Administrators. `README` hướng dẫn tạo tài khoản chuẩn cho trẻ.
- **API cục bộ agent ↔ tray:** chỉ nghe trên `127.0.0.1`, token sinh mới mỗi lần khởi động, chỉ mở các thao tác ở mức quyền của trẻ (xem thời gian còn lại, gửi yêu cầu, báo trạng thái biểu tượng). Không có thao tác nào ở đây nới lỏng được chính sách.
- Thêm các header bảo mật (CSP không cho tải tài nguyên ngoài, `X-Content-Type-Options`, `Referrer-Policy`), giới hạn kích thước request, phân trang mọi danh sách.

---

## 7. BÁO CÁO KỸ THUẬT HỆ THỐNG VÀ MẠNG (M1–M6) — hạng mục trọng tâm chấm điểm

Soạn `docs/BaoCaoKyThuatMang.pdf` đủ sáu mục; thiếu mục nào bị trừ điểm mục đó.

| Mã | Nội dung | Bạn phải tạo |
|---|---|---|
| M1 | Sơ đồ luồng gói tin khi trẻ mở trang bị chặn: trình duyệt → stub resolver → DNS proxy của agent → tra danh sách → phản hồi; kèm ảnh Wireshark/tcpdump | Sơ đồ (SVG) + giải thích từng bước; khung đặt ảnh `[SINH VIÊN CHỤP WIRESHARK]` kèm hướng dẫn bộ lọc và các bước chụp |
| M2 | So sánh tệp hosts, DNS proxy cục bộ, proxy HTTP(S), bộ lọc WFP theo 5 tiêu chí: độ chính xác, khả năng chặn HTTPS, chi phí hiện thực, khả năng bị vượt, ảnh hưởng hiệu năng | Bảng 4×5 đầy đủ + lý do chọn DNS proxy làm phương án chính |
| M3 | ≥ 7 kỹ thuật vượt rào: đổi DNS thủ công, DoH, DoT, VPN/proxy công cộng, truy cập thẳng bằng IP, Safe Mode, khởi động từ USB, tài khoản Windows khác, kết thúc tiến trình | Viết **đủ cả 9**. Mỗi kỹ thuật: mô tả, biện pháp đối phó hoặc lý do chấp nhận rủi ro, và ô "kết quả thử nghiệm thực tế" — chỉ điền nếu bạn thực sự thử, còn lại `[SINH VIÊN THỬ VÀ ĐIỀN]` kèm các bước thử |
| M4 | CPU, RAM agent lúc rảnh và cao điểm; độ trễ DNS p50/p95 có và không có agent; độ trễ áp chính sách từ dashboard đến máy trẻ. Mỗi phép đo ≥ 30 mẫu, nêu phương pháp | `tools/measure_resources.py`, `tools/measure_dns.py`, `tools/measure_policy_latency.py` xuất CSV và bảng tóm tắt; mô tả phương pháp; bảng kết quả chờ điền (hoặc điền số bạn đo được ở chế độ dev, ghi rõ điều kiện đo) |
| M5 | Ba kịch bản lỗi: mất mạng, máy chủ ngừng, agent bị kết thúc | Hành vi mong đợi, hành vi thực tế, thời gian phục hồi; có test tích hợp tương ứng |
| M6 | Đồng bộ thời gian: đồng hồ đơn điệu, đối chiếu giờ máy chủ mỗi heartbeat, ngưỡng cảnh báo | Mô tả cơ chế của `clock_guard.py`, sơ đồ, ngưỡng và lý do chọn ngưỡng |

---

## 8. THIẾT KẾ GIAO DIỆN

Có hai nhóm người dùng với hai giọng khác nhau nhưng **chung một hệ thống thiết kế**. Mục tiêu: nhìn vào là thấy một sản phẩm ấm áp, đáng tin, không giống phần mềm giám sát.

### 8.1. Hệ thống thiết kế

- **Design token** bằng biến CSS trong một tệp `tokens.css`: màu, cỡ chữ, khoảng cách (bội số của 4px), bo góc, bóng đổ. Không viết màu cứng trong component.
- **Bảng màu:** nền kem ấm; màu chủ đạo xanh mòng két đậm; nhấn vàng nắng cho phần của trẻ; màu san hô dịu cho "bị chặn/hết giờ" thay cho đỏ gắt; xanh lá dịu cho "được phép". Tránh gradient tím và phong cách "bảng điều khiển an ninh". Có chế độ tối.
- **Chữ:** thân bài dùng Be Vietnam Pro; tiêu đề phần của trẻ dùng một phông tròn, thân thiện có đủ dấu tiếng Việt (ví dụ Nunito). Phông **tự lưu trong repo**, không tải từ mạng (C3). Kiểm tra hiển thị đúng các chữ ặ, ễ, ữ, ợ.
- **Thành phần dùng chung:** Button, Card, Badge, Tabs, Modal, Toast, Switch, bảng có phân trang, trạng thái rỗng/đang tải/lỗi cho mọi màn hình.
- **Biểu đồ:** một thư viện nhẹ (ví dụ Recharts); luôn có nhãn số và bảng dữ liệu thay thế; không chỉ dựa vào màu để phân biệt.
- **Hình minh họa:** tự vẽ bằng SVG nội tuyến, nét tròn đơn giản; không dùng ảnh tải về hay nhân vật có bản quyền.
- **Truy cập được:** tương phản đạt WCAG AA, vùng chạm ≥ 44px, focus nhìn thấy rõ, dùng được bằng bàn phím, thẻ ngữ nghĩa và nhãn ARIA, tôn trọng `prefers-reduced-motion`.
- **Mobile-first:** thiết kế từ 360px trở lên; điện thoại dùng thanh điều hướng dưới, máy tính dùng thanh bên. Kiểm tra ở 360, 768, 1280px.

### 8.2. Dashboard phụ huynh — bình tĩnh, rõ ràng, làm việc nhanh trên điện thoại

| Màn hình | Nội dung |
|---|---|
| Đăng nhập / đăng ký | Mật khẩu ≥ 10 ký tự có thanh gợi ý độ mạnh, bước TOTP, thông báo khóa tạm |
| Tổng quan | Thẻ cho từng trẻ: đã dùng / hạn mức hôm nay (vòng tiến độ), trạng thái thiết bị (trực tuyến, lần cuối thấy), yêu cầu đang chờ; nút nhanh **Khóa ngay**, **Mở khóa**, **+15 phút** |
| Trẻ và thiết bị | Thêm trẻ, tạo mã ghép đôi (hiện to, đếm ngược 10 phút, kèm nội dung đồng ý), gỡ thiết bị |
| Thời gian | Quota ngày thường / cuối tuần; **lịch tuần 7×48**: trên máy tính kéo chuột để tô ô, trên điện thoại xem từng ngày và chọn khoảng giờ; có mẫu nhanh ("Ngày đi học", "Cuối tuần"), sao chép ngày, thao tác được bằng bàn phím |
| Ứng dụng | Danh sách cho phép/chặn (tên + SHA-256), nhóm ứng dụng và ngân sách nhóm |
| Website | Bật/tắt theo 6 nhóm, danh sách cho phép/chặn riêng, SafeSearch, danh sách NT6 hiện ở dạng khóa kèm lời giải thích vì sao không xóa được |
| Yêu cầu của con | Hộp thư "Xin thêm giờ" và "Bị chặn nhầm": duyệt, từ chối, **bắt buộc có lời nhắn phản hồi** |
| Báo cáo | Thời lượng theo ngày và theo tuần, top 10 ứng dụng, top 10 tên miền, số lần bị chặn; xuất PDF/CSV |
| Nhiệm vụ thưởng giờ | Giao việc, duyệt, số phút thưởng |
| Nhật ký thay đổi | Ai, lúc nào, IP, giá trị cũ → mới; lọc và phân trang |
| Cài đặt | Đổi mật khẩu, TOTP, tạm nghỉ 2 giờ, **Xóa toàn bộ dữ liệu của con tôi** (xác nhận hai bước) |

Mỗi lần lưu chính sách, hiện xác nhận "Đã lưu — sẽ áp dụng trên máy của con trong vòng 1 phút" và cập nhật khi thiết bị xác nhận đã nhận phiên bản mới.

### 8.3. Phần của trẻ — thân thiện, tôn trọng, không dọa nạt

Viết cho học sinh lớp 1–5: câu ngắn, xưng "em", gọi "bố mẹ", không thuật ngữ, không đổ lỗi. Ví dụ giọng văn:

- Bị chặn ứng dụng: "Trò chơi này đang tạm nghỉ. Bố mẹ đã đặt luật: chỉ chơi game sau 5 giờ chiều."
- Sắp hết giờ: "Còn 5 phút nữa thôi. Em lưu bài lại nhé!"
- Hết giờ: "Hôm nay em đã dùng máy đủ rồi. Hẹn gặp lại ngày mai!"

| Màn hình | Nơi hiển thị | Nội dung |
|---|---|---|
| Biểu tượng khay + menu | Tray (pystray) | Thời gian còn lại, mở các màn hình bên dưới; biểu tượng đổi màu theo trạng thái |
| Thông báo khởi động | Tray | "OGK đang chạy để giúp em dùng máy tính hợp lý" |
| Cảnh báo 10/5/1 phút, ân hạn 60 giây | Cửa sổ customtkinter | Đồng hồ đếm ngược lớn |
| Giải thích khi chặn | Cửa sổ customtkinter | Cái gì bị chặn, vì sao, ai đặt luật; nút "Em nghĩ bị chặn nhầm" |
| Màn hình khóa | Lớp phủ toàn màn hình | Lý do, khi nào dùng lại được, nút "Xin thêm giờ", số khẩn cấp |
| Xin thêm giờ | Cửa sổ customtkinter | Chọn 15/30 phút, chọn lý do có sẵn hoặc viết ngắn; hiện trạng thái và phản hồi của bố mẹ |
| "Ứng dụng này ghi nhận gì về em" | Trang web (vai trò child-view) | Hai cột có hình: "OGK có ghi" (tên ứng dụng, tên trang, thời gian) và "OGK **không** ghi" (tin nhắn, chữ em gõ, hình màn hình, trang cụ thể em xem) |
| "Hôm nay em đã dùng gì" | Trang web | Cùng dữ liệu với báo cáo phụ huynh, trình bày bằng hình và thanh màu |
| "Luật của em và ai đã đổi" | Trang web | Luật hiện tại + nhật ký thay đổi viết dễ hiểu |
| Nhiệm vụ, nhắc nghỉ mắt | Trang web / Tray | Danh sách nhiệm vụ, lời nhắc 20-20-20 |

Tray mở các trang web cho trẻ bằng mã đăng nhập ngắn hạn do service cấp, trẻ không cần mật khẩu.

### 8.4. Tự kiểm tra giao diện bằng ảnh chụp (bắt buộc)

Bạn không nhìn thấy màn hình, nên đọc mã là chưa đủ để biết giao diện có đẹp và đúng không. Phải nhìn ảnh thật:

1. Cài Playwright cho Python làm thư viện **chỉ dùng khi phát triển** (đặt trong `requirements-dev.txt`, không nằm trong sản phẩm). Dùng trình duyệt Edge có sẵn trên máy (`channel="msedge"`) để không phải tải trình duyệt; bật `ignore_https_errors` vì chứng chỉ tự ký.
2. Viết `tools/screenshot_ui.py`: khởi động server với dữ liệu mẫu, đăng nhập, đi qua **mọi màn hình** ở mục 8.2 và các trang web của trẻ ở mục 8.3, chụp toàn trang ở ba bề rộng 360, 768, 1280px, cả chế độ sáng và tối, lưu vào `docs/screenshots/<màn hình>_<bề rộng>.png`. Chụp thêm các trạng thái rỗng, đang tải, lỗi, và hộp thoại xác nhận.
3. **Mở từng ảnh ra xem** và chấm theo danh sách: chữ có bị tràn, cắt hay đè nhau không; dấu tiếng Việt hiển thị đúng không; phân cấp thị giác có rõ không (nhìn 3 giây biết đâu là thông tin chính); khoảng cách có đều không; ở 360px có phải cuộn ngang không; nút có đủ lớn để chạm không; tương phản có đạt không; biểu đồ có đọc được không; lịch 7×48 có dùng được trên điện thoại không; phần của trẻ có thân thiện, không giống bảng giám sát không.
4. Ghi các lỗi tìm thấy vào `docs/screenshots/DANH_GIA.md`, sửa, chụp lại. Lặp **ít nhất hai vòng**, và tiếp tục đến khi không còn lỗi nào ở mức "tràn, cắt, đè, không đọc được, phải cuộn ngang".
5. Trong lúc chụp, thu luôn lỗi console và yêu cầu mạng của trang: không được có lỗi JavaScript và **không được có yêu cầu nào đi ra ngoài máy chủ OGK** (kiểm chứng ràng buộc C3).
6. Giữ bộ ảnh cuối cùng trong repo: dùng lại cho báo cáo và `GiaiThichCode.pdf`.

Các cửa sổ customtkinter của Tray UI không chụp được bằng Playwright. Chạy thử từng cửa sổ để chắc không lỗi, rồi đưa việc xem bằng mắt vào `docs/CHUA_KIEM_CHUNG.md` cho sinh viên. Không thêm bất kỳ chức năng chụp màn hình nào vào gói `ogk_agent`.

---

## 9. CÁC TỆP .BAT

Quy tắc: xuống dòng CRLF; **chỉ dùng ký tự ASCII** trong tệp `.bat` (thông báo tiếng Việt không dấu) để tránh lỗi bảng mã; mỗi tệp tự `cd /d "%~dp0"`; kiểm tra điều kiện trước, báo lỗi rõ và `pause` khi lỗi; chạy lại nhiều lần không hỏng.

| Tệp | Việc làm | Cần Admin |
|---|---|---|
| `setup.bat` | Kiểm tra Python ≥ 3.11; tạo venv; cài thư viện; build dashboard nếu có Node (không có thì dùng `dashboard/dist` đã commit); sinh chứng chỉ; sinh `.env`; chạy migration; nạp dữ liệu mẫu | Không |
| `run_demo.bat` | Gọi `setup.bat` nếu chưa cài; mở server, agent (chế độ dev) và Tray UI trong các cửa sổ riêng; đợi server sẵn sàng rồi mở `https://localhost:8443`; in tài khoản demo | Không |
| `run_server.bat`, `run_agent_dev.bat`, `run_tray.bat` | Chạy riêng từng thành phần | Không |
| `run_tests.bat` | Chạy toàn bộ pytest, lưu kết quả vào `tests/results/` | Không |
| `build_docs.bat` | Dựng lại các tệp PDF/DOCX trong `/docs` | Không |
| `stop_demo.bat` | Dừng các tiến trình demo | Không |
| `install_agent_service.bat` | Tự yêu cầu nâng quyền; cài service; đặt Recovery Options; tạo `C:\ProgramData\OGK` với ACL; đặt DNS card mạng về 127.0.0.1 (lưu cấu hình cũ để khôi phục); đăng ký Tray UI chạy khi đăng nhập; hỏi mã ghép đôi | Có |
| `uninstall_agent.bat` | Gỡ hợp pháp theo F4.5, khôi phục DNS | Có |

Tài khoản demo trong dữ liệu mẫu có mật khẩu ≥ 10 ký tự, ghi trong README; dữ liệu mẫu gồm 1 phụ huynh, 2 trẻ, 2 thiết bị và 14 ngày sự kiện giả lập **có nhãn rõ là dữ liệu mẫu**.

Trình duyệt sẽ cảnh báo chứng chỉ tự ký: README hướng dẫn cách tin cậy CA của phòng lab và cách gỡ sau khi demo.

---

## 10. KIỂM THỬ

- pytest; **tối thiểu 15 unit test và 5 kịch bản tích hợp** (nên vượt mức này). Kết quả lưu ở `tests/results/`; sinh viên tự chụp ảnh màn hình khi chạy `run_tests.bat`.
- Unit test bắt buộc có: khớp tên miền và tên miền con; NT6 luôn thắng luật chặn; ánh xạ SafeSearch; canary DoH trả NXDOMAIN; rút miền cấp hai; ma trận 7×48 ở ranh giới nửa giờ và qua nửa đêm; quota ngày thường/cuối tuần; không đếm khi nhàn rỗi hoặc khóa; mốc cảnh báo 10/5/1 và ân hạn; lùi đồng hồ 3 giờ không làm tăng quota; nhận diện ứng dụng đổi tên bằng SHA-256; kiểm chữ ký chính sách (bị sửa, phiên bản cũ); lược đồ sự kiện không có cột thừa; Argon2id và khóa tạm sau 5 lần sai; mã ghép đôi hết hạn và dùng lại; AES-GCM; idempotency.
- Kịch bản tích hợp bắt buộc có: (1) ghép đôi → nhận chính sách → heartbeat; (2) đổi chính sách trên server → agent áp trong 60 giây; (3) lệnh khẩn qua WebSocket dưới 5 giây; (4) ngoại tuyến → đệm sự kiện → đồng bộ lại không trùng; (5) IDOR giữa hai phụ huynh; (6) xóa toàn bộ dữ liệu trên server và agent; (7) agent từ chối chứng chỉ không khớp; (8) bộ 50 tên miền: chặn ≥ 95% và 0 dương tính giả trên 20 miền giáo dục.
- `tests/data/test_domains.csv`: đúng 50 tên miền theo cơ cấu — giáo dục 20, giải trí phù hợp lứa tuổi 10, mạng xã hội 8, trò chơi trực tuyến 7, điểm cuối DoH 5 — và thêm tệp riêng 10 tên miền mô phỏng cần chặn (trung tính). Nếu đề yêu cầu tổng đúng 50 gồm cả nhóm mô phỏng thì ghi chú cách đếm trong `tests/data/README.md`.
- Test không cần mạng Internet thật: DNS thượng nguồn được giả lập.

---

## 11. TÀI LIỆU PHẢI NỘP (bản nháp)

| Tệp | Nội dung | Ghi chú |
|---|---|---|
| `/README.md` | Cài được trong 15 phút trên máy sạch: yêu cầu, từng bước, tài khoản demo, xử lý sự cố thường gặp, cách gỡ | Giảng viên cài thử theo đúng tệp này; tự dò lại từng lệnh |
| `/agent/HUONG_DAN_CAI_DICH_VU.md` | Cài, kiểm tra, gỡ service | |
| `/docs/BaoCao.docx` | Báo cáo chính 20–30 trang: giới thiệu, yêu cầu, kiến trúc, đặc tả giao thức (P1–P5), thiết kế dữ liệu, hiện thực F1–F5, bảo mật, **khung pháp lý Việt Nam gắn với quyết định thiết kế cụ thể trong mã**, kiểm thử, hạn chế, hướng phát triển; mục phân công và tự đánh giá đóng góp (%) **để trống** | Dựng bằng python-docx |
| `/docs/BaoCaoKyThuatMang.pdf` | Phụ lục M1–M6 (mục 7) | |
| `/docs/PRIVACY.md` + `/docs/PRIVACY_CHO_EM.md` | Bảng trường dữ liệu – mục đích – thời hạn – ai xem được; và phiên bản cho trẻ đọc | Phải khớp 100% với lược đồ thật trong mã |
| `/docs/THREATMODEL.md` | Bảng STRIDE ≥ 8 mối đe dọa (có hai kịch bản bắt buộc ở F5.8) + checklist ASVS, mỗi dòng trỏ tới mã hoặc test tương ứng | |
| `/docs/AI_USAGE.md` | Công cụ, mô hình, phần nào AI sinh; cột "đã kiểm chứng ra sao" để sinh viên điền | Trung thực |
| `/docs/GIAO_THUC.md`, `/docs/QUYET_DINH_THIET_KE.md`, `/docs/TRACEABILITY.md`, `/docs/CHUA_KIEM_CHUNG.md` | Như đã nêu | |
| `/demo/KichBanDemo.md` | Kịch bản quay video 5–7 phút, chia cảnh theo các tiêu chí nghiệm thu, có lời thuyết minh tiếng Việt | Sinh viên tự quay `video.mp4` |

Về pháp lý: đề bài nêu Nghị định 13/2023/NĐ-CP. Khi viện dẫn thêm văn bản khác (Luật Trẻ em 2016, Nghị định 56/2017/NĐ-CP, Luật An ninh mạng 2018, Luật Bảo vệ dữ liệu cá nhân 2025 và văn bản hướng dẫn…), chỉ nêu ở mức bạn chắc chắn và đánh dấu `[SINH VIÊN KIỂM CHỨNG HIỆU LỰC VÀ SỐ ĐIỀU KHOẢN]`. Mỗi viện dẫn phải gắn với một quyết định thiết kế cụ thể (ví dụ: sự đồng ý của cha mẹ ↔ luồng ghép đôi; tối thiểu dữ liệu ↔ lược đồ 7 trường; quyền xóa ↔ nút xóa toàn bộ).

Dựng PDF: viết nội dung nguồn bằng Markdown/HTML trong `docs/src/`, chuyển sang PDF bằng Microsoft Edge không giao diện (`msedge --headless --print-to-pdf`), dự phòng bằng reportlab với phông Windows có dấu tiếng Việt. Mở lại tệp PDF để kiểm tra dấu tiếng Việt và bố cục trước khi coi là xong.

---

## 12. TÀI LIỆU GIẢI THÍCH MÃ: `docs/GiaiThichCode.pdf`

Mục đích: một sinh viên chưa đọc mã, sau khi đọc tài liệu này, hiểu được toàn bộ đồ án và trả lời được vấn đáp. Viết tiếng Việt, dễ hiểu, có ví dụ.

1. **Bức tranh tổng thể:** sơ đồ kiến trúc, một ngày của hệ thống kể bằng lời, sơ đồ luồng dữ liệu.
2. **Bản đồ mã nguồn:** cây thư mục, mỗi tệp một dòng mô tả.
3. **Giải thích từng module, từng hàm/lớp công khai:** mục đích; tham số và giá trị trả về; thuật toán theo từng bước; vì sao làm vậy mà không làm cách khác; đáp ứng mã yêu cầu nào (F1.3, NT4…); trích đoạn mã quan trọng có chú giải từng dòng; bài test tương ứng.
4. **Sáu luồng xuyên suốt, lần theo từng lời gọi hàm:** ghép đôi; heartbeat và đồng bộ chính sách; lệnh khẩn; một truy vấn DNS bị chặn; hết quota → cảnh báo → ân hạn → khóa; ngoại tuyến rồi đồng bộ lại.
5. **Mô hình dữ liệu:** từng bảng, từng cột, quan hệ.
6. **Bảo mật giải thích cho người mới:** Argon2id, phiên và CSRF, TLS và ghim chứng chỉ, token, AES-GCM, DPAPI, chữ ký Ed25519, IDOR — mỗi mục: nó là gì, chống lại cái gì, nằm ở tệp nào.
7. **Ngân hàng câu hỏi vấn đáp:** ít nhất 40 câu kèm gợi ý trả lời, phủ LO1–LO6, gồm các câu phản biện khó (vì sao DNS proxy mà không phải WFP; fail-open hay fail-closed; trẻ vượt rào thế nào; sản phẩm khác stalkerware ở đâu; giới hạn của giải pháp).
8. **Bảng thuật ngữ** Việt – Anh.

Trong mã nguồn: mỗi tệp mở đầu bằng docstring nêu vai trò và mã yêu cầu liên quan; mỗi hàm công khai có docstring tiếng Việt; chú thích giải thích *vì sao*, không lặp lại *cái gì*.

---

## 13. KẾ HOẠCH THỰC HIỆN THEO GIAI ĐOẠN

### Chặng A — Sản phẩm đủ BẮT BUỘC + NÊN CÓ

| GĐ | Nội dung | Điều kiện hoàn thành |
|---|---|---|
| 0 | Kiểm tra môi trường, khung thư mục, `PROGRESS.md`, `CLAUDE.md`, git, `setup.bat` cơ bản | `setup.bat` chạy không lỗi |
| 1 | Server lõi: cấu hình, DB (WAL), mô hình 1:n:m, Alembic, xác thực phụ huynh, phiên, CSRF, rate limit, vai trò, lọc quyền sở hữu, nhật ký kiểm toán, TLS | Test xác thực và IDOR xanh |
| 2 | Chính sách (phiên bản + chữ ký), ghép đôi, token thiết bị, heartbeat, `/policy`, `/events` có idempotency, `/commands`, WebSocket | Test tích hợp 1–3 xanh với agent giả lập |
| 3 | Agent lõi: lớp platform, kho cục bộ, client có ghim chứng chỉ, heartbeat, hàng đợi ngoại tuyến, kiểm chữ ký | Test tích hợp 4 và 7 xanh |
| 4 | F1.1–F1.6: timekeeper, clock_guard, lịch, cảnh báo, ân hạn, khóa, ngân sách theo nhóm ứng dụng | Unit test F1 xanh; quota 3 phút khóa đúng ở chế độ dev |
| 5 | F2.1–F2.7: app controller, DNS proxy, phân loại 200+ mục, SafeSearch, DoH, chống đổi DNS | Test tích hợp 8 xanh; `nslookup -port=5353` trả đúng |
| 6 | Tray UI và các cửa sổ cho trẻ, API cục bộ, cơ chế tự dừng khi không có biểu tượng | Chạy thử từng cửa sổ không lỗi |
| 7 | Dashboard React: hệ thống thiết kế → màn hình phụ huynh → màn hình trẻ → build → **vòng chụp ảnh và sửa theo mục 8.4** | Đủ bộ ảnh ở 3 bề rộng; `DANH_GIA.md` không còn lỗi nghiêm trọng; không có yêu cầu mạng ra ngoài |
| 8 | F3.1–F3.6: báo cáo, biểu đồ, lưu trữ 90 ngày, xóa toàn bộ, xuất PDF/CSV | Test tích hợp 6 xanh |
| 9 | Chế độ service và F4.5: `service.py`, script cài/gỡ, ACL, DNS card mạng, Recovery Options, gỡ hợp pháp | Mã hoàn chỉnh; bước cần Admin ghi vào `CHUA_KIEM_CHUNG.md` |

**CỔNG A — phải đạt đủ mới đi tiếp:**

- [ ] Từ bản sao sạch: `setup.bat` rồi `run_demo.bat` chạy trọn luồng ở mục 14, bước 1.
- [ ] `run_tests.bat` xanh toàn bộ, ≥ 15 unit test và ≥ 5 kịch bản tích hợp.
- [ ] Trong `docs/TRACEABILITY.md`, mọi mã mức BẮT BUỘC và NÊN CÓ đều có tệp, hàm và test.
- [ ] Rà danh mục cấm (mục 14, bước 4) không có vi phạm.
- [ ] `README.md` bản đầu đủ để người khác cài và chạy demo.
- [ ] Commit, gắn thẻ git `cong-a`, cập nhật `PROGRESS.md`.

Nếu một mục chưa đạt thì sửa cho đạt, không chuyển chặng. Từ đây trở đi, sau mỗi thay đổi mã phải chạy lại toàn bộ test; nếu một tính năng mới làm hỏng test cũ mà không sửa được nhanh thì **hoàn tác tính năng mới**.

### Chặng B — Tài liệu trọng tâm chấm điểm

| GĐ | Nội dung | Điều kiện hoàn thành |
|---|---|---|
| 10 | Script đo M4; `BaoCaoKyThuatMang.pdf` (M1–M6); `PRIVACY.md` và bản cho trẻ; `THREATMODEL.md`; `GIAO_THUC.md`; `QUYET_DINH_THIET_KE.md`; `CHUA_KIEM_CHUNG.md`; hoàn thiện `README.md` | Đủ sáu mục M1–M6; PDF mở được, đúng dấu tiếng Việt; PRIVACY khớp lược đồ thật |

**CỔNG B:** các tệp trên tồn tại, đã mở ra kiểm tra, đã commit với thẻ `cong-b`.

### Chặng C — CÓ THÌ TỐT

| GĐ | Nội dung | Điều kiện hoàn thành |
|---|---|---|
| 11 | Theo thứ tự: F4.6 tạm nghỉ của phụ huynh → F3.7 nhắc 20-20-20 → F1.7 thưởng giờ → F2.8 proxy HTTP tùy chọn. TOTP (F5.1) nếu chưa làm ở GĐ 1 | Mỗi mục có test; toàn bộ test cũ vẫn xanh; chụp lại ảnh các màn hình mới theo mục 8.4 |

Làm xong mục nào commit mục đó. Mục nào không kịp hoặc không ổn định thì bỏ, ghi rõ vào `PROGRESS.md` và báo cáo cuối; không để lại mã dở dang trong nhánh chính.

### Chặng D — Hoàn thiện và nghiệm thu

| GĐ | Nội dung | Điều kiện hoàn thành |
|---|---|---|
| 12 | `BaoCao.docx`, `GiaiThichCode.pdf`, `AI_USAGE.md`, `demo/KichBanDemo.md`; cập nhật lại tài liệu chặng B cho khớp với những gì chặng C đã thêm | Mở được, đúng dấu tiếng Việt, nội dung khớp mã hiện tại |
| 13 | Nghiệm thu cuối (mục 14) | Mọi ô trong checklist đã đánh dấu |

---

## 14. NGHIỆM THU CUỐI — tự kiểm trước khi báo xong

1. Từ một bản sao sạch của thư mục: chạy `setup.bat` rồi `run_demo.bat`, đăng nhập bằng tài khoản demo, đi hết luồng: tạo trẻ → tạo mã ghép → agent dev ghép đôi → đặt quota 3 phút → thấy cảnh báo, ân hạn, khóa → trẻ xin thêm giờ → phụ huynh duyệt kèm lời nhắn → mở khóa trong 5 giây.
2. `run_tests.bat` xanh toàn bộ; đếm lại: ≥ 15 unit test, ≥ 5 kịch bản tích hợp.
3. Mở `docs/TRACEABILITY.md` và dò **từng mã**: NT1–NT6, C1–C4, P1–P5, F1.1–F1.7, F2.1–F2.8, F3.1–F3.7, F4.1–F4.6, F5.1–F5.9, M1–M6, từng tệp ở mục 11. Mỗi mã phải có: tệp và hàm hiện thực, bài test hoặc bước kiểm tra thủ công, trạng thái (đã chạy kiểm chứng / cần Admin / cần sinh viên làm). Mã nào trống thì quay lại làm.
4. Rà danh mục cấm: tìm trong toàn bộ mã các dấu hiệu vi phạm (tiêu đề cửa sổ, hook bàn phím, chụp màn hình, URL đầy đủ, yêu cầu mạng tới máy chủ ngoài, tài nguyên CDN trong dashboard) và xác nhận không có.
5. `PRIVACY.md` khớp từng cột với lược đồ thật.
6. `categories.csv` ≥ 200 mục; không tệp dữ liệu nào chứa tên miền người lớn.
7. Không có bí mật hardcode; `.env`, khóa riêng, DB không bị commit.
8. Mọi tệp `.bat` chỉ chứa ASCII, xuống dòng CRLF.
9. Chạy lại `tools/screenshot_ui.py` lần cuối, xem lại bộ ảnh: không còn lỗi nghiêm trọng, không có lỗi console, không có yêu cầu mạng ra ngoài.
10. `docs/CHUA_KIEM_CHUNG.md` đủ chi tiết để phiên `PROMPT_OGK_SERVICE.md` dùng được ngay.

Báo cáo cuối phiên (ngắn gọn, tiếng Việt): đã qua những cổng nào (A, B), mục CÓ THÌ TỐT nào đã làm và mục nào bỏ; cách chạy; những gì đã kiểm chứng bằng chạy thật; những gì cần quyền Admin để kiểm chứng; danh sách việc sinh viên phải tự làm (đo M4, chụp Wireshark, thử bypass, quay video, điền phân công, kiểm chứng viện dẫn pháp lý, xác nhận các quyết định `[NHÓM XÁC NHẬN]`).
