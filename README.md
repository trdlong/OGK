# OGK: ứng dụng hỗ trợ quản lý việc sử dụng máy tính của trẻ em

> *"Công cụ đồng hành, không phải phần mềm theo dõi lén"*

OGK (OpenGuard Kids) giúp bố mẹ đặt giờ dùng máy, lọc trang web và ứng dụng trên máy Windows của con. Con luôn thấy biểu tượng OGK, biết vì sao bị chặn, xin thêm giờ được và xem cùng báo cáo với bố mẹ.

## Chạy nhanh trong 15 phút

| Bước | Làm gì | Thời gian |
|:---:|---|:---:|
| 1 | Cài [Python 3.11 trở lên](https://www.python.org/downloads/), nhớ tick *Add python.exe to PATH*. Đã có thì bỏ qua | 3 phút |
| 2 | Tải dự án về, nhấp đúp **`setup.bat`** và chờ dòng `CAI DAT XONG` (cần Internet) | 1–5 phút |
| 3 | Nhấp đúp **`run_demo.bat`**, trình duyệt tự mở `https://localhost:8443`. Gặp cảnh báo chứng chỉ thì bấm *Advanced, Proceed* | 1 phút |
| 4 | Đăng nhập, làm theo [7 bước demo](#35-các-bước-demo) | 5–6 phút |

| Email | Mật khẩu |
|---|---|
| `demo@ogk.lab` | `OgkDemo@2026` |

Các bước này không cần quyền Administrator. Đo ngày 25/12/2026 trên laptop của nhóm, từ bản tải mới và không dùng bộ nhớ đệm: `setup.bat` chạy hết 69 giây. Mạng chậm thì bước 2 lâu hơn.

Dừng demo bằng **`stop_demo.bat`**. Chạy kiểm thử bằng **`run_tests.bat`**: 203/203 bài đạt ([ảnh kết quả](tests/results/run_tests_window.png)).

## Mục lục

| Giới thiệu | Sử dụng | Tra cứu |
|---|---|---|
| [Giao diện](#giao-diện) | [1. Yêu cầu](#1-yêu-cầu) | [6. Tài khoản cho trẻ](#6-tài-khoản-cho-trẻ) |
| [Chức năng](#chức-năng) | [2. Cài đặt](#2-cài-đặt) | [7. Kiểm thử](#7-kiểm-thử) |
| [Kiến trúc](#kiến-trúc) | [3. Chạy demo](#3-chạy-demo) | [8. Xử lý sự cố](#8-xử-lý-sự-cố) |
| [Cấu trúc thư mục](#cấu-trúc-thư-mục) | [4. Các tệp .bat](#4-các-tệp-bat) | [9. Gỡ bỏ](#9-gỡ-bỏ) |
| | [5. Tin cậy chứng chỉ](#5-tin-cậy-chứng-chỉ) | [10. Tài liệu](#10-tài-liệu) |

## Giao diện

| Trang quản lý của bố mẹ | Màn hình của con | Màn hình khóa |
|:---:|:---:|:---:|
| <img src="docs/screenshots/overview_1280.png" alt="Trang Tổng quan của bố mẹ" width="430"> | <img src="docs/screenshots/tray/home_active.png" alt="Màn hình của em" width="165"> | <img src="docs/screenshots/tray/lock_demo.png" alt="Màn hình khóa có số khẩn cấp" width="290"> |

## Chức năng

| Nhóm | OGK làm được gì |
|---|---|
| **Thời gian** | Số phút mỗi ngày, lịch theo khung giờ, nhắc trước khi hết giờ, 60 giây lưu bài, chống lùi đồng hồ |
| **Trang web và ứng dụng** | Chặn theo nhóm hoặc theo địa chỉ, tìm kiếm an toàn, nhận ra ứng dụng đã đổi tên bằng SHA-256 |
| **Báo cáo** | Thời gian dùng, ứng dụng và trang dùng nhiều, xuất PDF hoặc CSV, tự xóa sau 90 ngày |
| **Điều khiển từ xa** | Khóa, mở khóa, cho thêm giờ; mất mạng thì luật vẫn áp dụng |
| **Bảo mật** | HTTPS có ghim chứng chỉ, luật có chữ ký số, mật khẩu băm Argon2id, xác thực hai yếu tố |

**Về việc dùng máy**, OGK chỉ ghi tên ứng dụng, tên trang web, thời điểm và thời gian dùng. OGK **không** đọc tin nhắn, không ghi phím gõ, không chụp màn hình và không ghi địa chỉ trang cụ thể. Danh sách đầy đủ mọi dữ liệu được lưu nằm ở [`docs/PRIVACY.md`](docs/PRIVACY.md).

## Kiến trúc

| Thành phần | Việc phải làm | Công nghệ |
|---|---|---|
| **OGK-Server** | Giữ tài khoản, luật và số liệu; ký luật rồi gửi xuống máy con | Python, FastAPI, SQLite |
| **OGK-Agent** | Chạy trên máy của con: đếm giờ, khóa máy, lọc web, chặn ứng dụng | Python, pywin32, dnslib, customtkinter |
| **Dashboard** | Trang quản lý của bố mẹ (dùng được trên điện thoại) và trang của con | React, TypeScript, Vite |

<details>
<summary><b>Xem sơ đồ kiến trúc</b></summary>

![Sơ đồ kiến trúc OGK](docs/src/img/kien_truc.png)

</details>

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| [`agent/`](agent) | OGK-Agent chạy trên máy của con |
| [`server/`](server) | OGK-Server: API, cơ sở dữ liệu, bảo mật, danh mục tên miền |
| [`dashboard/`](dashboard) | Giao diện web; `dashboard/dist` là bản đã build sẵn |
| [`tests/`](tests) | Kiểm thử; kết quả và số đo ở `tests/results` |
| [`docs/`](docs) | Báo cáo và tài liệu |
| [`tools/`](tools) | Script phụ: sinh chứng chỉ, đo đạc, dựng tài liệu |
| [`assets/`](assets) | Logo, biểu tượng, phông chữ |
| [`certs/`](certs) | Nơi `setup.bat` sinh chứng chỉ; khóa riêng không đưa lên GitHub |

## 1. Yêu cầu

- Windows 10/11 x64.
- Python 3.11 trở lên (đã thử với 3.14).
- Internet ở lần cài đầu để tải thư viện. Sau đó OGK chạy trong mạng nội bộ.
- Không cần quyền Administrator khi chạy demo cách A.
- Không bắt buộc có Node.js, vì giao diện đã build sẵn. Máy có Node thì `setup.bat` tự build lại.

## 2. Cài đặt

1. Giải nén hoặc clone dự án vào một đường dẫn ngắn.
2. Nhấp đúp **`setup.bat`**. Script tạo môi trường Python, cài thư viện, sinh chứng chỉ, tạo cơ sở dữ liệu và nạp dữ liệu mẫu. Chạy lại nhiều lần cũng không hỏng.
3. *(Nên làm)* Nhấp đúp **`tools\trust_lab_ca.bat`**, bấm **Yes** để trình duyệt không còn báo "kết nối không riêng tư".

> **Dữ liệu mẫu** gồm hai trẻ "Na" và "Bin" với 14 ngày số liệu giả, để biểu đồ không trống. Muốn xem số liệu thật thì thêm một trẻ mới rồi ghép đôi.

## 3. Chạy demo

Chọn **một** trong bốn cách:

| Cách | Cần gì | Chạy tệp nào | Khác nhau ở đâu |
|:---:|---|---|---|
| **A** | Một máy | `run_demo.bat` | Dễ nhất. Không chặn được trang web trên trình duyệt |
| **B** | Một máy, có quyền Admin | `demo_web.bat`, bấm **B** | Như A, thêm chặn trang web thật |
| **C** | Hai máy cùng mạng | [Xem cách C](#33-cách-c-hai-máy) | Giống dùng thật nhất |
| **D** | Một laptop và một máy ảo | [Xem cách D](#34-cách-d-máy-thật-và-máy-ảo) | Như C nhưng chỉ cần một laptop |

### 3.1. Cách A: một máy

Nhấp đúp **`run_demo.bat`**. Các cửa sổ sau tự mở:

- **OGK Server** và **OGK Agent (dev)**: để chạy, không cần đụng vào.
- **Trình duyệt** ở `https://localhost:8443`: phần của bố mẹ.
- **Màn hình của em** ở mép phải và **biểu tượng OGK** ở khay: phần của con.

Đặt trình duyệt bên trái, Màn hình của em bên phải để thấy hai bên đổi cùng lúc.

### 3.2. Cách B: một máy, chặn web thật

1. Nhấp đúp **`demo_web.bat`**, bấm **B**, rồi bấm **Yes** khi Windows hỏi quyền.
2. Đóng hết trình duyệt rồi mở lại. `https://www.facebook.com` bị chặn và có cửa sổ giải thích, còn `https://olm.vn` vào bình thường.
3. Xong thì chạy lại **`demo_web.bat`**, bấm **T** để trả DNS về như cũ.

> **Lưu ý:** đang bật cách B mà tắt agent thì máy không vào được mạng. Chạy `demo_web.bat`, bấm **T** là hết.

<details>
<summary><b>Dùng điện thoại làm máy của bố mẹ</b></summary>

1. Cho điện thoại và laptop bắt cùng một Wi-Fi. Trên laptop chạy `ipconfig` để xem IPv4, ví dụ `192.168.1.103`.
2. Trên điện thoại mở `https://192.168.1.103:8443`, chấp nhận cảnh báo chứng chỉ rồi đăng nhập.
3. Đóng trang quản lý trên laptop, vì lúc này laptop đóng vai máy của con.

</details>

### 3.3. Cách C: hai máy

<details>
<summary><b>Xem các bước</b></summary>

**Máy của bố mẹ**

1. Chạy `setup.bat`.
2. Chạy `ipconfig` để lấy IP, ví dụ `192.168.1.10`.
3. Sinh chứng chỉ cho IP đó:
   ```
   .venv\Scripts\python tools\gen_certs.py --force --host 192.168.1.10
   ```
4. Chạy `run_server.bat`. Windows hỏi tường lửa thì bấm **Allow**.
5. Mở `https://localhost:8443`, đăng nhập và tạo mã ghép đôi.

**Máy của con**

1. Chép thư mục dự án sang, chạy `setup.bat`.
2. Chép đè `certs\server_pin.txt` và `certs\ca.crt` từ máy bố mẹ, sau khi bên đó đã làm xong bước 3. **Không** chép tệp `.key`.
3. Chạy hai lệnh:
   ```
   run_agent_dev.bat --server https://192.168.1.10:8443
   run_tray.bat
   ```
4. Nhập mã ghép đôi.

Muốn cài như máy thật thì dùng `install_agent_service.bat` thay cho bước 3, theo [hướng dẫn cài dịch vụ](agent/HUONG_DAN_CAI_DICH_VU.md).

Wi-Fi trường thường không cho hai máy thấy nhau. Khi đó cho cả hai bắt hotspot của một điện thoại.

</details>

### 3.4. Cách D: máy thật và máy ảo

Máy của con là một máy ảo Windows trên chính laptop. OGK được cài như máy thật, còn việc chặn web và khóa máy chỉ xảy ra trong máy ảo.

<details>
<summary><b>Chuẩn bị máy ảo (một lần)</b></summary>

1. Bật Hyper-V (có trên Windows 10/11 Pro): *Turn Windows features on or off*, tick **Hyper-V**, khởi động lại.
2. Tạo máy ảo Windows 10/11: Generation 2, khoảng 4 GB RAM, card mạng **Default Switch**. Windows 11 cần bật TPM ở *Settings, Security*.
3. Trong máy ảo, cài Python 3.11 trở lên cho *All users*, tick *Add to PATH*.
4. Tạo thêm tài khoản Windows chuẩn `be-thu` để làm tài khoản của con.

</details>

<details>
<summary><b>Các bước chạy</b></summary>

**Máy thật (bố mẹ)**

1. Chạy `ipconfig`, lấy IPv4 của dòng **vEthernet (Default Switch)**, ví dụ `172.20.112.1`.
2. Sinh chứng chỉ cho IP đó:
   ```
   .venv\Scripts\python tools\gen_certs.py --force --host 172.20.112.1
   ```
3. Chạy `run_server.bat`. Windows hỏi tường lửa thì tick **cả ô Public** rồi bấm **Allow**.
4. Mở `https://localhost:8443`, đăng nhập và tạo mã ghép đôi.

**Máy ảo (con)**

1. Chép dự án vào đường dẫn không dấu, ví dụ `C:\OGK-src`, rồi chạy `setup.bat`.
2. Chép đè `certs\server_pin.txt` và `certs\ca.crt` từ máy thật, sau khi bên đó đã làm xong bước 2. **Không** chép tệp `.key`.
3. Tạo checkpoint trong Hyper-V Manager, để hỏng thì khôi phục.
4. Chạy `install_agent_service.bat`, nhập `https://172.20.112.1:8443` và mã ghép đôi.

**Cần nhớ**

- Chuột kẹt trong máy ảo thì bấm **Ctrl+Alt+←**.
- IP của Default Switch có thể đổi sau khi khởi động lại laptop. Nếu đổi, làm lại bước 1–3 trên máy thật, khôi phục checkpoint, rồi làm lại bước 2 và 4 trong máy ảo.

</details>

### 3.5. Các bước demo

Dùng cho cả bốn cách:

| Bước | Máy bố mẹ | Máy con |
|:---:|---|---|
| 1 | **Trẻ và thiết bị**, bấm **Thêm trẻ** | |
| 2 | **Tạo mã ghép đôi**: đọc, tick đồng ý, nhập mật khẩu | Nhập mã 8 ký tự |
| 3 | **Thời gian**: đặt 3 phút, bấm **Lưu thay đổi** | Nhận luật mới ngay |
| 4 | | Nhắc sắp hết giờ, đếm ngược 60 giây, rồi **khóa** |
| 5 | | Bấm **Xin bố mẹ thêm giờ** |
| 6 | Bấm **Đồng ý**, gửi lời nhắn | Tự mở khóa, hiện lời nhắn |
| 7 | Tải lại trang **Báo cáo** | Dùng vài ứng dụng, vào vài trang web |

Máy đã ghép với trẻ mẫu thì gỡ thiết bị khỏi trẻ đó trước, máy sẽ tự hiện lại cửa sổ nhập mã.

<details>
<summary><b>Khóa toàn màn hình và kiểm tra tự động</b></summary>

- Khi demo một máy, màn hình khóa chỉ là một cửa sổ để bạn còn bấm được trang quản lý. Muốn khóa toàn màn hình, mở cmd trong thư mục dự án rồi chạy:
  ```
  set OGK_TRAY_FULLSCREEN=1
  run_demo.bat
  ```
- Chạy cùng luồng này không cần bấm chuột, kết quả ở `tests/results/e2e_demo.txt`:
  ```
  .venv\Scripts\python tools\e2e_demo_check.py
  ```

</details>

## 4. Các tệp .bat

| Tệp | Dùng để làm gì | Cần Admin |
|---|---|:---:|
| **`setup.bat`** | Cài đặt lần đầu | |
| **`run_demo.bat`** | Demo cách A | |
| **`demo_web.bat`** | Demo cách B: **B** để bật, **T** để tắt | Có |
| **`stop_demo.bat`** | Dừng demo, trả DNS về như cũ | |
| **`run_tests.bat`** | Chạy toàn bộ kiểm thử | |
| `run_server.bat`, `run_agent_dev.bat`, `run_tray.bat` | Chạy riêng từng phần (cách C, D) | |
| `install_agent_service.bat` | Cài OGK lên máy của con như một dịch vụ Windows | Có |
| `uninstall_agent.bat` | Gỡ OGK khỏi máy của con, cần mật khẩu phụ huynh | Có |
| `tools\trust_lab_ca.bat`, `tools\untrust_lab_ca.bat` | Bật hoặc tắt tin cậy chứng chỉ | |
| `build_docs.bat` | Dựng lại PDF và DOCX trong `docs/` | |

## 5. Tin cậy chứng chỉ

OGK dùng chứng chỉ tự cấp, do `setup.bat` sinh riêng cho từng máy, nên trình duyệt sẽ cảnh báo cho tới khi được tin cậy.

| Việc | Cách làm |
|---|---|
| Bỏ cảnh báo | Nhấp đúp `tools\trust_lab_ca.bat`, bấm **Yes**, đóng hết trình duyệt rồi mở lại |
| Trên điện thoại | Mở `https://<IP của laptop>:8443`, chấp nhận cảnh báo |
| Gỡ sau khi demo | Nhấp đúp `tools\untrust_lab_ca.bat` |

Không chia sẻ hay đưa lên mạng tệp `certs\ca.key`.

<details>
<summary><b>Cài bằng tay nếu tệp .bat không chạy</b></summary>

1. Nhấp đúp `certs\ca.crt`, chọn *Install Certificate*, *Current User*.
2. Chọn *Place all certificates in the following store*, rồi **Trusted Root Certification Authorities**, bấm Finish.
3. Muốn gỡ: mở `certmgr.msc`, vào *Trusted Root Certification Authorities, Certificates*, xóa **OGK Lab CA**.

</details>

## 6. Tài khoản cho trẻ

Khi dùng thật, tài khoản Windows của con **phải là tài khoản chuẩn (Standard User)**. Nếu con dùng tài khoản quản trị, con có thể tắt OGK hoặc đổi DNS. OGK sẽ ghi cảnh báo vào nhật ký khi gặp trường hợp này.

Cách tạo: *Settings, Accounts, Family & other users, Add account*, sau đó *Change account type* thành **Standard User**.

> **Phạm vi sử dụng:** OGK chỉ dành cho cha mẹ hoặc người giám hộ hợp pháp quản lý máy của con chưa thành niên, và con phải được biết. Không dùng OGK để theo dõi người lớn hay cài lên máy của người khác.

## 7. Kiểm thử

Nhấp đúp **`run_tests.bat`** (khoảng 2 phút, không cần Internet, không cần Admin).

| Loại | Số bài | Kết quả ngày 25/12/2026 |
|---|:---:|:---:|
| Đơn vị | 126 | Đạt 126 |
| Tích hợp | 77 | Đạt 77 |
| **Tổng** | **203** | **Đạt 203** |

Kết quả chi tiết ở [`tests/results/`](tests/results): [tóm tắt](tests/results/summary.txt), [ảnh cửa sổ](tests/results/run_tests_window.png), [bộ 50 tên miền](tests/results/domain_filter_results.csv) và số đo hiệu năng trong `m4/`.

## 8. Xử lý sự cố

**Cài đặt và khởi động**

| Hiện tượng | Cách xử lý |
|---|---|
| `setup.bat` không tìm thấy Python | Cài Python 3.11 trở lên, tick *Add to PATH*, mở lại cửa sổ |
| Lỗi khi `pip install` | Kiểm tra mạng rồi chạy lại `setup.bat` |
| Cổng 8443 đang bị chiếm | Chạy `netstat -ano \| findstr :8443`, tắt chương trình đang giữ cổng |
| Trang quản lý trống hoặc lỗi 503 | Chưa có bản build: cài Node.js LTS rồi chạy lại `setup.bat` |
| Trình duyệt báo "Your connection is not private" | Bấm *Advanced, Proceed*, hoặc làm theo [mục 5](#5-tin-cậy-chứng-chỉ) |

**Kết nối giữa hai máy**

| Hiện tượng | Cách xử lý |
|---|---|
| Agent báo "Pin không khớp" | Chứng chỉ đã sinh lại: chép `certs\server_pin.txt` mới sang máy con. Bản dịch vụ phải ghép đôi lại |
| Máy ảo không thấy máy chủ | Kiểm tra IP của vEthernet (Default Switch), chứng chỉ đúng IP đó, tường lửa cho phép mạng Public |
| Điện thoại không mở được trang quản lý | Kiểm tra cùng Wi-Fi, đúng IP, laptop không bật VPN. Wi-Fi trường chặn thì dùng hotspot |

**Trên máy của con**

| Hiện tượng | Cách xử lý |
|---|---|
| Không thấy biểu tượng OGK | Bấm mũi tên **^** ở khay, chờ 15 giây để agent tự mở lại. Bản demo có thể chạy `run_tray.bat` |
| OGK tự dừng | Máy đã ghép đôi mà 60 giây không có biểu tượng thì OGK cố ý dừng, để không bao giờ chạy ẩn. Bản dịch vụ tự chạy lại sau 1 phút |
| Có hai biểu tượng hoặc hai cửa sổ nhập mã | Chạy `stop_demo.bat` rồi `run_demo.bat` |
| Bật cách B xong máy không vào được mạng | Chạy `demo_web.bat`, bấm **T** |
| Agent báo "Không mở được cổng DNS 5353" | Bình thường: agent tự chuyển sang cổng 15353. Kiểm tra bằng `.venv\Scripts\python tools\dns_dev_check.py` |

## 9. Gỡ bỏ

- **Bản demo:** chạy `stop_demo.bat` và `tools\untrust_lab_ca.bat`, rồi xóa thư mục dự án.
- **Trên máy của con:** chạy `uninstall_agent.bat` và nhập mật khẩu phụ huynh. Script gỡ dịch vụ, trả lại DNS và ghi việc gỡ vào nhật ký.

## 10. Tài liệu

| Nhóm | Tài liệu |
|---|---|
| **Báo cáo** | [Báo cáo đồ án](docs/BaoCao.docx) · [Báo cáo kỹ thuật mạng M1–M6](docs/BaoCaoKyThuatMang.pdf) |
| **Quyền riêng tư** | [Bản cho phụ huynh](docs/PRIVACY.md) · [Bản cho trẻ](docs/PRIVACY_CHO_EM.md) |
| **Bảo mật** | [Mô hình mối đe dọa](docs/THREATMODEL.md) |
| **Kỹ thuật** | [Giao thức P1–P5](docs/GIAO_THUC.md) · [Quyết định thiết kế](docs/QUYET_DINH_THIET_KE.md) · [Cài dịch vụ trên máy con](agent/HUONG_DAN_CAI_DICH_VU.md) |
| **Đối chiếu** | [Yêu cầu, mã nguồn và bài kiểm thử](docs/TRACEABILITY.md) · [Những gì chưa kiểm chứng](docs/CHUA_KIEM_CHUNG.md) |
| **AI** | [Khai báo sử dụng AI](docs/AI_USAGE.md) |
