# OGK — Ứng dụng hỗ trợ quản lý việc sử dụng máy tính của trẻ em

> *"Công cụ đồng hành, không phải phần mềm theo dõi lén"*

OGK gồm ba phần:

| Thành phần | Vai trò | Công nghệ |
|---|---|---|
| **OGK-Server** | Tài khoản phụ huynh, ghép đôi thiết bị, phát hành chính sách có chữ ký, nhận sự kiện, báo cáo, nhật ký kiểm toán | Python, FastAPI, Uvicorn (TLS), SQLite + SQLAlchemy + Alembic |
| **OGK-Agent** | Chạy trên máy của trẻ: đếm giờ, khóa máy, lọc web bằng DNS cục bộ, chặn ứng dụng, biểu tượng khay cho trẻ | Python, pywin32, psutil, dnslib, pystray, customtkinter |
| **Dashboard** | Giao diện phụ huynh (dùng tốt trên điện thoại) + trang minh bạch cho trẻ | React + TypeScript (Vite), Recharts |

OGK **chỉ ghi**: tên ứng dụng, tên miền cấp hai, thời lượng, thời điểm. OGK **không** đọc tin nhắn, chữ gõ, không chụp màn hình, không ghi địa chỉ trang cụ thể. Trẻ luôn thấy biểu tượng OGK và xem được cùng báo cáo với phụ huynh. Chi tiết: [`docs/PRIVACY.md`](docs/PRIVACY.md).

---

## 1. Yêu cầu

- Windows 10/11 x64.
- **Python 3.11 trở lên** (đã thử với 3.14). Khi cài từ python.org, tick *"Add python.exe to PATH"*.
- Kết nối Internet **lần cài đầu** để tải thư viện Python (pip). Sau đó hệ thống chạy hoàn toàn trong mạng nội bộ.
- Node.js LTS là **không bắt buộc**: bản build dashboard đã có sẵn trong `dashboard/dist`. Nếu máy có Node (hoặc thư mục `.tools\node`), `setup.bat` sẽ build lại.
- Không cần quyền Administrator cho chế độ demo.

## 2. Cài và chạy demo (khoảng 10–15 phút)

1. Giải nén/clone thư mục dự án vào máy (nên dùng đường dẫn không quá dài).
2. Nhấp đúp **`setup.bat`**. Script sẽ: kiểm tra Python → tạo `.venv` → cài thư viện → build dashboard (nếu có Node) → sinh chứng chỉ TLS phòng lab → sinh `.env` chứa khóa dữ liệu ngẫu nhiên → tạo CSDL → nạp **dữ liệu mẫu**. Chạy lại nhiều lần không hỏng.
3. Nhấp đúp **`run_demo.bat`**. Ba thành phần mở trong các cửa sổ riêng (Server, Agent dev, biểu tượng khay) và trình duyệt mở `https://localhost:8443`.
4. Trình duyệt cảnh báo chứng chỉ tự ký → xem mục 4, hoặc bấm *Nâng cao → Tiếp tục*.
5. Đăng nhập bằng tài khoản demo:

   | Email | Mật khẩu |
   |---|---|
   | `demo@ogk.lab` | `OgkDemo@2026` |

   Dữ liệu mẫu gồm 1 phụ huynh, 2 trẻ, 2 thiết bị mẫu và 14 ngày sự kiện giả lập — tất cả gắn nhãn **"(dữ liệu mẫu)"**, không phải dữ liệu thật.

### Luồng demo đầy đủ (đúng mục 14 của đề)

1. Dashboard → **Trẻ và thiết bị** → **Thêm trẻ**.
2. **Tạo mã ghép đôi**: đọc nội dung đồng ý, tick đồng ý, nhập lại mật khẩu → mã 8 ký tự hiện to, đếm ngược 10 phút.
3. Nhập mã vào cửa sổ **"OGK Agent (dev)"** (hoặc cửa sổ "Nhập mã ghép đôi" của biểu tượng khay).
4. **Thời gian** → đặt hạn mức 3 phút → **Lưu**. Thông báo "Đã lưu — sẽ áp dụng trên máy của con trong vòng 1 phút", rồi "Máy của con đã nhận luật mới".
5. Trên máy: cảnh báo còn 1 phút → hết giờ → cửa sổ đếm ngược 60 giây "Em lưu bài lại nhé" → **màn hình khóa** (có số khẩn cấp 111–115).
6. Trên màn hình khóa bấm **Xin bố mẹ thêm giờ**.
7. Dashboard → **Yêu cầu của con** → **Đồng ý**, nhập lời nhắn → máy mở khóa trong vài giây và hiện lời nhắn cho trẻ.

> **Màn hình của trẻ:** ở chế độ dev, cửa sổ **"OGK — Màn hình của em (giả lập máy của trẻ)"** tự mở ở mép phải màn hình (mở lại bằng cách nhấp biểu tượng mặt trời ở khay). Đặt dashboard bên trái, cửa sổ này bên phải: bấm Khóa/Cộng giờ/Duyệt trên dashboard là bên trẻ đổi ngay; trẻ bấm "Xin bố mẹ thêm giờ" là dashboard hiện yêu cầu.
>
> **Demo trên một máy:** ở chế độ dev, "máy của trẻ" chính là máy bạn đang dùng. Vì vậy màn hình khóa hiện thành **cửa sổ "giả lập máy của trẻ"** (đóng/thu nhỏ được) thay vì phủ toàn màn hình — để bạn vẫn chuyển sang dashboard bấm **Mở khóa** hoặc duyệt **Xin thêm giờ**. Trên máy thật của trẻ (chế độ service) màn hình khóa phủ toàn màn hình. Muốn quay video với màn hình khóa toàn màn hình ở chế độ dev: chạy `set OGK_TRAY_FULLSCREEN=1` rồi `run_tray.bat` (thoát bằng cách bấm Mở khóa trên dashboard từ điện thoại, hoặc Ctrl+Alt+Del → Task Manager → kết thúc `pythonw.exe`, rồi `stop_demo.bat`).
>
> Kiểm tra tự động cùng luồng này (không cần bấm chuột): `.venv\Scripts\python tools\e2e_demo_check.py` → kết quả ở `tests/results/e2e_demo.txt`.

Dừng demo: **`stop_demo.bat`**.

## 3. Các tệp .bat

| Tệp | Việc làm | Cần Admin |
|---|---|---|
| `setup.bat` | Cài đặt môi trường, chứng chỉ, `.env`, CSDL, dữ liệu mẫu | Không |
| `run_demo.bat` | Chạy toàn bộ hệ thống (agent chế độ dev, DNS ở cổng 5353) | Không |
| `run_server.bat` / `run_agent_dev.bat` / `run_tray.bat` | Chạy riêng từng thành phần | Không |
| `run_tests.bat` | Chạy toàn bộ pytest, lưu kết quả vào `tests/results/` | Không |
| `build_docs.bat` | Dựng lại PDF/DOCX trong `docs/` | Không |
| `stop_demo.bat` | Dừng mọi tiến trình demo OGK của thư mục này (kể cả tiến trình còn sót từ lần trước); nếu đang bật demo web thì trả DNS về như cũ | Không |
| `demo_web.bat` | **Demo chặn web thật trên một máy**: chạy rồi bấm **B** (bật) — tạm trỏ DNS card mạng về OGK (agent dev nghe cổng 53) và mở `run_demo.bat`; vào facebook.com bị chặn, olm.vn vào bình thường. Xong demo chạy lại, bấm **T** (tắt) để trả DNS và tường lửa về như cũ. Cũng dùng được `demo_web.bat on` / `off` | **Có** (chỉ bước đổi DNS) |
| `tools\trust_lab_ca.bat` / `tools\untrust_lab_ca.bat` | Tin cậy / gỡ CA phòng lab cho tài khoản hiện tại (hết cảnh báo "not private") | Không |
| `install_agent_service.bat` | Cài agent làm Windows Service trên máy của trẻ (xem `agent/HUONG_DAN_CAI_DICH_VU.md`) | **Có** |
| `uninstall_agent.bat` | Gỡ hợp pháp (cần mật khẩu phụ huynh), khôi phục DNS | **Có** |

## 4. Tin cậy CA của phòng lab (bỏ cảnh báo chứng chỉ)

`setup.bat` sinh một CA tự ký riêng cho máy này tại `certs\ca.crt` (khóa riêng `certs\ca.key` **không bao giờ** được chia sẻ hay commit).

- **Cách nhanh nhất:** nhấp đúp **`tools\trust_lab_ca.bat`** (một lần, không cần Admin; Windows hỏi xác nhận → Yes), đóng hết cửa sổ trình duyệt rồi mở lại. Gỡ: **`tools\untrust_lab_ca.bat`**.
- **Hoặc làm tay (chỉ tài khoản hiện tại, không cần Admin):** nhấp đúp `certs\ca.crt` → *Install Certificate* → *Current User* → *Place all certificates in the following store* → **Trusted Root Certification Authorities** → Finish. Đóng hẳn trình duyệt rồi mở lại.
- **Điện thoại trong cùng mạng:** chứng chỉ máy chủ có sẵn IP LAN của máy. Mở `https://<IP-LAN>:8443`, chấp nhận cảnh báo (hoặc cài `ca.crt` vào điện thoại).
- **Gỡ sau khi demo:** `certmgr.msc` → *Trusted Root Certification Authorities → Certificates* → xóa mục **OGK Lab CA**.

## 5. Tài khoản cho trẻ (bắt buộc khi dùng thật)

Tài khoản Windows của trẻ **phải là tài khoản chuẩn (Standard User)**, không thuộc nhóm Administrators — nếu không, trẻ có thể dừng dịch vụ hoặc đổi DNS. Cách tạo: *Settings → Accounts → Family & other users → Add account* → sau khi tạo, *Change account type* → **Standard User**. OGK ghi cảnh báo vào nhật ký nếu phát hiện tài khoản đang đăng nhập là Administrator.

Phạm vi sử dụng hợp pháp: OGK chỉ dành cho **cha mẹ/người giám hộ hợp pháp** quản lý máy tính của **con mình chưa thành niên**, với sự đồng ý được ghi nhận khi ghép đôi và trẻ được biết. Không dùng OGK để theo dõi người lớn hay cài lên máy của người khác.

## 6. Kiểm thử

```bash
run_tests.bat
```

Hoặc trực tiếp: `.venv\Scripts\python -m pytest -v`. Không cần Internet, không cần Admin (DNS thượng nguồn được giả lập). Kết quả: `tests/results/pytest_output.txt`, `junit.xml`, `summary.txt`, `domain_filter_results.csv`.

## 7. Xử lý sự cố thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `setup.bat` báo không tìm thấy Python | Cài Python 3.11+ từ python.org, tick "Add to PATH", mở lại cửa sổ |
| Lỗi khi `pip install` | Kiểm tra mạng/proxy rồi chạy lại `setup.bat` |
| Cổng 8443 đang bị chiếm | `netstat -ano | findstr :8443` → dừng tiến trình đó, hoặc đổi `OGK_PORT` trong `.env` |
| Agent báo "Không mở được cổng DNS 5353" | Bình thường trên Windows 10/11: cổng 5353 thuộc dịch vụ mDNS. Agent tự chuyển sang cổng **15353**; kiểm tra bằng `.venv\Scripts\python tools\dns_dev_check.py` (mong đợi `www.facebook.com -> 127.0.0.1`) |
| Trình duyệt báo "Your connection is not private" | Bình thường với chứng chỉ tự ký: bấm *Advanced → Proceed*, hoặc chạy `tools\trust_lab_ca.bat` một lần (mục 4) |
| Hiện hai cửa sổ "Nhập mã ghép đôi" / hai biểu tượng | Do tiến trình Tray cũ còn sót: chạy `stop_demo.bat` rồi `run_demo.bat` (bản mới tự dọn và chỉ cho một Tray chạy) |
| Agent báo "Pin không khớp" | Chứng chỉ máy chủ đã được sinh lại. Chạy lại `run_agent_dev.bat` (đọc `certs\server_pin.txt` mới); với bản service phải chép `certs\server_pin.txt` mới và ghép đôi lại |
| Biểu tượng khay không hiện | Chạy `run_tray.bat`. Agent tự thử mở lại Tray sau 15 giây; nếu 60 giây vẫn không có biểu tượng, agent **tự dừng** (thiết kế chống lạm dụng F5.9) |
| Dashboard trống/ lỗi 503 | Chưa có bản build: cài Node.js LTS rồi chạy lại `setup.bat` |

## 8. Gỡ bỏ

- **Bản demo:** `stop_demo.bat`, sau đó xóa thư mục dự án. Gỡ CA phòng lab như mục 4.
- **Bản service trên máy của trẻ:** chạy `uninstall_agent.bat` (cần mật khẩu phụ huynh). Script ghi sự kiện gỡ vào nhật ký, thu hồi token, gỡ dịch vụ, khôi phục DNS card mạng và chính sách trình duyệt.

## 9. Tài liệu

| Tệp | Nội dung |
|---|---|
| `docs/BaoCao.docx` | Báo cáo chính |
| `docs/BaoCaoKyThuatMang.pdf` | Báo cáo kỹ thuật hệ thống và mạng (M1–M6) |
| `docs/GiaiThichCode.pdf` | Giải thích từng tệp, từng hàm, ngân hàng câu hỏi vấn đáp |
| `docs/PRIVACY.md`, `docs/PRIVACY_CHO_EM.md` | Quyền riêng tư cho phụ huynh và cho trẻ |
| `docs/THREATMODEL.md` | Mô hình mối đe dọa STRIDE + ASVS |
| `docs/GIAO_THUC.md` | Đặc tả giao thức P1–P5 |
| `docs/QUYET_DINH_THIET_KE.md` | Các quyết định thiết kế và lập luận |
| `docs/TRACEABILITY.md` | Đối chiếu yêu cầu ↔ mã ↔ test |
| `docs/CHUA_KIEM_CHUNG.md` | Những gì cần quyền Admin/thao tác tay để kiểm chứng |
| `docs/AI_USAGE.md` | Khai báo sử dụng AI |
| `demo/KichBanDemo.md` | Kịch bản quay video demo |
