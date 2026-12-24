# OGK — Ứng dụng hỗ trợ quản lý việc sử dụng máy tính của trẻ em

> *"Công cụ đồng hành, không phải phần mềm theo dõi lén"*

OGK gồm ba phần:

| Thành phần | Vai trò | Công nghệ |
|---|---|---|
| **OGK-Server** | Tài khoản phụ huynh, ghép đôi thiết bị, phát hành chính sách có chữ ký, nhận sự kiện, báo cáo, nhật ký kiểm toán | Python, FastAPI, Uvicorn (TLS), SQLite + SQLAlchemy + Alembic |
| **OGK-Agent** | Chạy trên máy của trẻ: đếm giờ, khóa máy, lọc web bằng DNS cục bộ, chặn ứng dụng, biểu tượng khay cho trẻ | Python, pywin32, psutil, dnslib, pystray, customtkinter |
| **Dashboard** | Giao diện phụ huynh (dùng tốt trên điện thoại) + trang minh bạch cho trẻ | React + TypeScript (Vite), Recharts |

OGK **chỉ ghi**: tên ứng dụng, tên miền cấp hai, thời lượng, thời điểm. OGK **không** đọc tin nhắn, chữ gõ, không chụp màn hình, không ghi địa chỉ trang cụ thể. Trẻ luôn thấy biểu tượng OGK và xem được cùng báo cáo với phụ huynh. Chi tiết: [`docs/PRIVACY.md`](docs/PRIVACY.md).

**Cấu trúc thư mục**

| Thư mục | Nội dung |
|---|---|
| [`agent/`](agent) | OGK-Agent chạy trên máy của trẻ: đếm giờ, khóa máy, lọc DNS, chặn ứng dụng, biểu tượng khay |
| [`server/`](server) | OGK-Server: API, cơ sở dữ liệu, bảo mật, danh mục tên miền |
| [`dashboard/`](dashboard) | Giao diện web; `dashboard/dist` là bản đã build sẵn |
| [`tests/`](tests) | Kiểm thử unit và tích hợp; kết quả và số đo ở `tests/results` |
| [`docs/`](docs) | Báo cáo và tài liệu (danh sách ở mục 10) |
| [`tools/`](tools) | Script phụ: sinh chứng chỉ, cài dịch vụ, đo đạc, dựng tài liệu |
| [`assets/`](assets) | Logo, biểu tượng và phông chữ |
| [`certs/`](certs) | Nơi `setup.bat` sinh chứng chỉ TLS; khóa riêng không đưa lên GitHub |

## 1. Yêu cầu

- Windows 10/11 x64.
- **Python 3.11 trở lên** (đã thử với 3.14). Khi cài từ python.org, tick *"Add python.exe to PATH"*.
- Kết nối Internet **lần cài đầu** để tải thư viện Python (pip). Sau đó hệ thống chạy hoàn toàn trong mạng nội bộ.
- Node.js LTS là **không bắt buộc**: bản build dashboard đã có sẵn trong `dashboard/dist`. Nếu máy có Node (hoặc thư mục `.tools\node`), `setup.bat` sẽ build lại.
- Không cần quyền Administrator cho chế độ demo.

## 2. Cài đặt (làm một lần, khoảng 10 phút)

1. Giải nén hoặc clone thư mục dự án (nên để đường dẫn ngắn).
2. Nhấp đúp **`setup.bat`**. Script tự làm hết: tạo môi trường Python, cài thư viện, sinh chứng chỉ, tạo cơ sở dữ liệu và nạp **dữ liệu mẫu**. Chạy lại nhiều lần cũng không hỏng.
3. *(Nên làm)* Nhấp đúp **`tools\trust_lab_ca.bat`**, bấm **Yes** — trình duyệt sẽ không còn báo "kết nối không riêng tư" (xem mục 5).

Tài khoản phụ huynh để đăng nhập dashboard:

| Email | Mật khẩu |
|---|---|
| `demo@ogk.lab` | `OgkDemo@2026` |

> **Dữ liệu mẫu là gì?** Hai trẻ **"Na (dữ liệu mẫu)"** và **"Bin (dữ liệu mẫu)"** với 14 ngày số liệu giả, chỉ để biểu đồ không trống khi mới cài. Muốn thấy **số liệu thật** của máy đang demo, hãy **thêm một trẻ mới** và ghép đôi máy với trẻ đó (bước 1–3 ở mục 3.5).

## 3. Chạy demo — chọn MỘT trong bốn cách

| | Cách | Chạy tệp nào | Xem được gì |
|---|---|---|---|
| **A** | Một máy, cơ bản | `run_demo.bat` | Ghép đôi, đặt giờ, cảnh báo, khóa máy, xin thêm giờ, chặn ứng dụng, báo cáo. **Không** chặn được trang web thật trên trình duyệt |
| **B** | Một máy + chặn web thật *(nên dùng)* | `demo_web.bat` → bấm **B** | Tất cả như A, **cộng** vào facebook.com bị chặn, báo cáo có các trang web đã vào |
| **C** | Hai máy (máy bố mẹ + máy của con) | Xem mục 3.3 | Giống dùng thật nhất |
| **D** | Máy thật (bố mẹ) + máy ảo (của con) | Xem mục 3.4 | Như C nhưng chỉ cần một laptop; chặn web, khóa máy chỉ xảy ra trong máy ảo |

Dừng demo (cách A, B, C): **`stop_demo.bat`**.

### 3.1. Cách A — một máy, cơ bản

Nhấp đúp **`run_demo.bat`**. Sẽ mở:

- cửa sổ **OGK Server** và **OGK Agent (dev)** (để chạy, không cần đụng vào);
- **biểu tượng OGK** ở khay góc phải dưới;
- cửa sổ **"Màn hình của em (giả lập máy của trẻ)"** ở mép phải — đây là thứ trẻ nhìn thấy;
- trình duyệt mở dashboard `https://localhost:8443` — đây là phần của bố mẹ.

Đặt dashboard bên trái, "Màn hình của em" bên phải: bấm Khóa / Cộng giờ / Duyệt ở dashboard là bên trẻ đổi ngay.

> Vì sao cách A không chặn được web thật? Ở chế độ này bộ lọc DNS của OGK chạy ở cổng riêng (5353) để không phải đổi cài đặt mạng của máy, nên trình duyệt không đi qua nó. Kiểm tra bộ lọc vẫn chạy: `.venv\Scripts\python tools\dns_dev_check.py` (mong đợi `www.facebook.com -> 127.0.0.1`).

### 3.2. Cách B — một máy + chặn web thật

1. Nhấp đúp **`demo_web.bat`** → bấm **B** (Bật) → Windows hỏi quyền Administrator → **Yes**.
   Script trỏ DNS của máy về OGK rồi tự mở mọi thứ như cách A.
2. **Đóng hết trình duyệt rồi mở lại**, sau đó thử:
   - `https://www.facebook.com` → không vào được, OGK hiện cửa sổ giải thích lý do và ai đặt luật;
   - `https://olm.vn` → vào bình thường; vài phút sau trang này hiện trong **Báo cáo**.
3. **Xong demo:** chạy lại **`demo_web.bat`** → bấm **T** (Tắt) để trả DNS về như cũ. (`stop_demo.bat` cũng tự trả DNS.)

> ⚠️ Khi demo web đang bật mà agent đã tắt, máy sẽ không vào được mạng — chỉ cần chạy `demo_web.bat` → **T**.

**Dùng điện thoại làm "máy của bố mẹ"** (giống thực tế hơn — laptop chỉ đóng vai máy của con):

1. Điện thoại và laptop bắt **cùng một Wi-Fi**. Trên laptop chạy `ipconfig` để xem địa chỉ IPv4 (ví dụ `192.168.1.103`).
2. Trên điện thoại mở `https://192.168.1.103:8443` → gặp cảnh báo chứng chỉ thì chọn *Hiển thị chi tiết → truy cập trang web này* → đăng nhập tài khoản demo.
3. Đóng trình duyệt dashboard trên laptop (laptop giờ là máy của con; mọi ứng dụng mở trên laptop đều được tính là con đang dùng).

### 3.3. Cách C — hai máy

| Máy bố mẹ (chạy server) | Máy của con |
|---|---|
| 1. `setup.bat` | 1. Chép thư mục dự án sang, chạy `setup.bat` |
| 2. `ipconfig` → lấy IP, ví dụ `192.168.1.10` | 2. Chép đè **`certs\server_pin.txt`** và **`certs\ca.crt`** từ máy bố mẹ sang (làm **sau** bước 3 bên trái; **không** chép tệp `.key`) |
| 3. `.venv\Scripts\python tools\gen_certs.py --force --host 192.168.1.10` | 3. `run_agent_dev.bat --server https://192.168.1.10:8443` rồi `run_tray.bat` |
| 4. `run_server.bat` (Windows hỏi tường lửa → **Allow**) | *(hoặc cài như máy thật: `install_agent_service.bat`, xem `agent/HUONG_DAN_CAI_DICH_VU.md`)* |
| 5. Mở `https://localhost:8443`, đăng nhập, tạo mã ghép đôi | 4. Nhập mã ghép đôi |

Không cùng Wi-Fi được (Wi-Fi trường thường chặn máy nói chuyện với nhau)? Cho cả hai máy bắt **hotspot của một điện thoại**.

### 3.4. Cách D — máy thật + máy ảo

Giống cách C nhưng "máy của con" là một máy ảo Windows chạy trên chính laptop. Ưu điểm: cài được OGK **như máy thật** (dịch vụ, chặn web, khóa toàn màn hình) mà mọi thứ chỉ xảy ra **trong máy ảo** — máy thật vẫn vào mạng bình thường. Khi quay video, đặt cửa sổ máy ảo cạnh dashboard (hoặc mỗi bên một màn hình).

**Chuẩn bị (một lần)**

- Bật **Hyper-V** (có sẵn trên Windows 10/11 Pro): *Turn Windows features on or off* → tick **Hyper-V** → khởi động lại. Không nên dùng VirtualBox khi Hyper-V/VBS đang bật vì sẽ rất chậm.
- Tạo máy ảo Windows 10/11 (Hyper-V Manager → *New* → *Virtual Machine*, Generation 2; Windows 11 cần bật **TPM** ở *Settings → Security*). Cấp khoảng **4 GB RAM**, ổ đĩa động; card mạng chọn **Default Switch** (không phụ thuộc Wi-Fi nên Wi-Fi trường chặn cũng không sao).
- Trong máy ảo: cài Python 3.11+ (tick *Add to PATH* và cài cho *All users*), tạo thêm tài khoản Windows chuẩn `be-thu` để giả lập tài khoản của con.

**Chạy**

| Máy thật (bố mẹ, chạy server) | Máy ảo (của con) |
|---|---|
| 1. `ipconfig` → lấy IPv4 của dòng **vEthernet (Default Switch)**, ví dụ `172.20.112.1` | 1. Chép dự án vào đường dẫn **không dấu**, ví dụ `C:\OGK-src` (đường dẫn có dấu có thể làm lỗi bước cài dịch vụ), chạy `setup.bat` |
| 2. `.venv\Scripts\python tools\gen_certs.py --force --host 172.20.112.1` | 2. Chép đè **`certs\server_pin.txt`** và **`certs\ca.crt`** từ máy thật sang (làm **sau** bước 2 bên trái; **không** chép tệp `.key`) |
| 3. `run_server.bat` — Windows hỏi tường lửa → tick **cả ô Public** (card Default Switch thuộc mạng Public) → **Allow** | 3. **Tạo checkpoint** cho máy ảo (Hyper-V Manager → *Checkpoint*) để quay hỏng thì khôi phục |
| 4. Mở `https://localhost:8443`, đăng nhập, tạo mã ghép đôi | 4. `install_agent_service.bat` → nhập `https://172.20.112.1:8443` và mã ghép đôi *(bản nhẹ: `run_agent_dev.bat --server https://172.20.112.1:8443` rồi `run_tray.bat`)* |

Sau đó làm theo mục 3.5, và trong máy ảo thử thêm `https://www.facebook.com` (bị chặn) và `https://olm.vn` (vào được).

- Khi máy ảo khóa toàn màn hình, bấm **Ctrl+Alt+←** để đưa chuột về máy thật.
- IP của Default Switch có thể **đổi sau khi máy thật khởi động lại**. Nên chuẩn bị và quay trong cùng một lần mở máy. Nếu IP đổi: làm lại bước 1–3 bên trái, khôi phục checkpoint của máy ảo rồi làm lại bước 2 và 4 bên phải.

### 3.5. Các bước demo (dùng cho cả bốn cách)

1. Dashboard → **Trẻ và thiết bị** → **Thêm trẻ** (ví dụ "Bé Thử").
2. **Tạo mã ghép đôi**: đọc nội dung đồng ý, tick, nhập lại mật khẩu → mã 8 ký tự.
3. Nhập mã vào cửa sổ **OGK** trên máy của con. *(Máy đã ghép với trẻ mẫu? Ở dashboard gỡ thiết bị khỏi trẻ đó trước — máy sẽ tự quay về màn hình nhập mã.)*
4. **Thời gian** → đặt **3 phút** → **Lưu** → dashboard báo "Máy của con đã nhận luật mới".
5. Máy của con: cảnh báo còn 1 phút → 60 giây để lưu bài → **màn hình khóa** (luôn có số khẩn cấp 111–115).
6. Trên màn hình khóa bấm **Xin bố mẹ thêm giờ** → dashboard → **Yêu cầu của con** → **Đồng ý** → máy mở khóa sau vài giây.
7. Dùng máy của con vài phút (mở Paint, vào vài trang web) → dashboard → **Báo cáo** (tải lại trang) để xem ứng dụng và trang web kèm số phút.

> **Màn hình khóa ở demo một máy** là một cửa sổ (đóng/thu nhỏ được) để bạn vẫn quay lại dashboard bấm Mở khóa. Muốn khóa **toàn màn hình** như máy thật (ví dụ khi quay video, mở khóa bằng điện thoại): mở cửa sổ cmd, gõ `set OGK_TRAY_FULLSCREEN=1` rồi chạy `run_demo.bat` (hoặc `demo_web.bat on`) **trong chính cửa sổ đó**.
>
> Kiểm tra tự động cùng luồng này, không cần bấm chuột: `.venv\Scripts\python tools\e2e_demo_check.py` → kết quả ở `tests/results/e2e_demo.txt`.

## 4. Các tệp .bat

**Hay dùng**

| Tệp | Dùng khi nào | Cần Admin |
|---|---|---|
| `setup.bat` | Cài đặt lần đầu | Không |
| `run_demo.bat` | Demo cách A (một máy, cơ bản) | Không |
| `demo_web.bat` | Demo cách B: bấm **B** để bật, **T** để tắt (hoặc `demo_web.bat on` / `off`) | **Có** — chỉ lúc đổi DNS |
| `stop_demo.bat` | Dừng demo (nếu đang bật demo web thì trả DNS về như cũ) | Không |
| `run_tests.bat` | Chạy toàn bộ kiểm thử | Không |

**Ít dùng**

| Tệp | Dùng khi nào | Cần Admin |
|---|---|---|
| `run_server.bat`, `run_agent_dev.bat`, `run_tray.bat` | Chạy riêng từng phần (demo cách C, D) | Không |
| `install_agent_service.bat` | Cài OGK lên máy thật của trẻ (chạy nền như dịch vụ Windows) | **Có** |
| `uninstall_agent.bat` | Gỡ OGK khỏi máy của trẻ (cần mật khẩu phụ huynh), trả DNS về như cũ | **Có** |
| `build_docs.bat` | Dựng lại PDF/DOCX trong `docs/` | Không |
| `tools\trust_lab_ca.bat`, `tools\untrust_lab_ca.bat` | Bật / tắt tin cậy chứng chỉ phòng lab (mục 5) | Không |

## 5. Tin cậy CA của phòng lab (bỏ cảnh báo chứng chỉ)

`setup.bat` sinh một CA tự ký riêng cho máy này tại `certs\ca.crt` (khóa riêng `certs\ca.key` **không bao giờ** được chia sẻ hay commit).

- **Cách nhanh nhất:** nhấp đúp **`tools\trust_lab_ca.bat`** (một lần, không cần Admin; Windows hỏi xác nhận → Yes), đóng hết cửa sổ trình duyệt rồi mở lại. Gỡ: **`tools\untrust_lab_ca.bat`**.
- **Hoặc làm tay (chỉ tài khoản hiện tại, không cần Admin):** nhấp đúp `certs\ca.crt` → *Install Certificate* → *Current User* → *Place all certificates in the following store* → **Trusted Root Certification Authorities** → Finish. Đóng hẳn trình duyệt rồi mở lại.
- **Điện thoại trong cùng mạng:** chứng chỉ máy chủ có sẵn IP LAN của máy. Mở `https://<IP-LAN>:8443`, chấp nhận cảnh báo (hoặc cài `ca.crt` vào điện thoại).
- **Gỡ sau khi demo:** `certmgr.msc` → *Trusted Root Certification Authorities → Certificates* → xóa mục **OGK Lab CA**.

## 6. Tài khoản cho trẻ (bắt buộc khi dùng thật)

Tài khoản Windows của trẻ **phải là tài khoản chuẩn (Standard User)**, không thuộc nhóm Administrators — nếu không, trẻ có thể dừng dịch vụ hoặc đổi DNS. Cách tạo: *Settings → Accounts → Family & other users → Add account* → sau khi tạo, *Change account type* → **Standard User**. OGK ghi cảnh báo vào nhật ký nếu phát hiện tài khoản đang đăng nhập là Administrator.

Phạm vi sử dụng hợp pháp: OGK chỉ dành cho **cha mẹ/người giám hộ hợp pháp** quản lý máy tính của **con mình chưa thành niên**, với sự đồng ý được ghi nhận khi ghép đôi và trẻ được biết. Không dùng OGK để theo dõi người lớn hay cài lên máy của người khác.

## 7. Kiểm thử

Nhấp đúp **`run_tests.bat`** (khoảng 2 phút), hoặc chạy trực tiếp `.venv\Scripts\python -m pytest -v`. Bộ kiểm thử có **188 bài** (117 unit + 71 tích hợp), lần chạy ngày 24/12/2026 đạt 188/188: [ảnh kết quả](tests/results/run_tests_window.png).

Không cần Internet, không cần Admin (DNS thượng nguồn được giả lập). Kết quả: `tests/results/pytest_output.txt`, `junit.xml`, `summary.txt`, `domain_filter_results.csv`.

## 8. Xử lý sự cố thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `setup.bat` báo không tìm thấy Python | Cài Python 3.11+ từ python.org, tick "Add to PATH", mở lại cửa sổ |
| Lỗi khi `pip install` | Kiểm tra mạng/proxy rồi chạy lại `setup.bat` |
| Cổng 8443 đang bị chiếm | `netstat -ano \| findstr :8443` để xem chương trình nào đang giữ cổng, tắt chương trình đó rồi chạy lại. Các tệp `.bat` demo dùng cố định cổng 8443 |
| Agent báo "Không mở được cổng DNS 5353" | Bình thường trên Windows 10/11: cổng 5353 thuộc dịch vụ mDNS. Agent tự chuyển sang cổng **15353**; kiểm tra bằng `.venv\Scripts\python tools\dns_dev_check.py` (mong đợi `www.facebook.com -> 127.0.0.1`) |
| Trình duyệt báo "Your connection is not private" | Bình thường với chứng chỉ tự ký: bấm *Advanced → Proceed*, hoặc chạy `tools\trust_lab_ca.bat` một lần (mục 5) |
| Hiện hai cửa sổ "Nhập mã ghép đôi" / hai biểu tượng | Do tiến trình Tray cũ còn sót: chạy `stop_demo.bat` rồi `run_demo.bat` (bản mới tự dọn và chỉ cho một Tray chạy) |
| Agent báo "Pin không khớp" | Chứng chỉ máy chủ đã được sinh lại. Chạy lại `run_agent_dev.bat` (đọc `certs\server_pin.txt` mới); với bản service phải chép `certs\server_pin.txt` mới và ghép đôi lại |
| Biểu tượng khay không hiện | Bấm mũi tên **^** ở khay xem biểu tượng có bị Windows ẩn vào đó không. Chờ khoảng 15 giây, agent tự mở lại Tray; bản demo có thể chạy `run_tray.bat`. Máy đã ghép đôi mà 60 giây vẫn không có biểu tượng thì agent **tự dừng** (thiết kế chống lạm dụng F5.9), bản dịch vụ tự chạy lại sau 1 phút |
| Bật demo web xong máy không vào được mạng | Agent chưa chạy hoặc đã tắt: chạy `demo_web.bat` → **T** để trả DNS về như cũ |
| Máy ảo không kết nối được server | Kiểm tra IP của **vEthernet (Default Switch)** còn đúng (`ipconfig`), chứng chỉ đã sinh lại với IP đó và đã chép sang máy ảo, tường lửa cho phép mạng **Public** |
| Điện thoại không mở được dashboard | Kiểm tra cùng Wi-Fi, đúng IP (`ipconfig`), laptop không bật VPN; Wi-Fi trường có thể chặn — dùng hotspot điện thoại |
| Dashboard trống/ lỗi 503 | Chưa có bản build: cài Node.js LTS rồi chạy lại `setup.bat` |

## 9. Gỡ bỏ

- **Bản demo:** `stop_demo.bat`, sau đó xóa thư mục dự án. Gỡ CA phòng lab như mục 5.
- **Bản service trên máy của trẻ:** chạy `uninstall_agent.bat` (cần mật khẩu phụ huynh). Script ghi sự kiện gỡ vào nhật ký, thu hồi token, gỡ dịch vụ, khôi phục DNS card mạng và chính sách trình duyệt.

## 10. Tài liệu

| Tệp | Nội dung |
|---|---|
| `docs/BaoCao.docx` | Báo cáo chính |
| `docs/BaoCaoKyThuatMang.pdf` | Báo cáo kỹ thuật hệ thống và mạng (M1–M6) |
| `docs/PRIVACY.md`, `docs/PRIVACY_CHO_EM.md` | Quyền riêng tư cho phụ huynh và cho trẻ |
| `docs/THREATMODEL.md` | Mô hình mối đe dọa STRIDE + ASVS |
| `docs/GIAO_THUC.md` | Đặc tả giao thức P1–P5 |
| `docs/QUYET_DINH_THIET_KE.md` | Các quyết định thiết kế và lập luận |
| `docs/TRACEABILITY.md` | Đối chiếu yêu cầu ↔ mã ↔ test |
| `agent/HUONG_DAN_CAI_DICH_VU.md` | Hướng dẫn cài OGK-Agent làm dịch vụ trên máy của trẻ |
| `docs/CHUA_KIEM_CHUNG.md` | Những gì cần quyền Admin/thao tác tay để kiểm chứng |
| `docs/AI_USAGE.md` | Khai báo sử dụng AI |
