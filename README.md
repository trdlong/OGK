# OGK (OpenGuard Kids)

Hệ thống hỗ trợ phụ huynh quản lý việc sử dụng máy tính Windows của trẻ em, được xây dựng theo nguyên tắc minh bạch: trẻ biết hệ thống đang hoạt động, xem được chính sách áp dụng và lý do bị chặn.

## Mục lục

- [OGK (OpenGuard Kids)](#ogk-openguard-kids)
  - [Mục lục](#mục-lục)
  - [1. Tổng quan](#1-tổng-quan)
    - [1.1. Kiến trúc](#11-kiến-trúc)
    - [1.2. Chức năng](#12-chức-năng)
    - [1.3. Giới hạn thu thập dữ liệu](#13-giới-hạn-thu-thập-dữ-liệu)
  - [2. Yêu cầu và cài đặt](#2-yêu-cầu-và-cài-đặt)
  - [3. Cài đặt nhanh trên một máy](#3-cài-đặt-nhanh-trên-một-máy)
  - [4. Triển khai đầy đủ trên máy thật và máy ảo](#4-triển-khai-đầy-đủ-trên-máy-thật-và-máy-ảo)
    - [4.1. Mô hình](#41-mô-hình)
    - [4.2. Chuẩn bị máy ảo](#42-chuẩn-bị-máy-ảo)
    - [4.3. Cấu hình máy chủ trên máy thật](#43-cấu-hình-máy-chủ-trên-máy-thật)
    - [4.4. Cài đặt agent trên máy ảo](#44-cài-đặt-agent-trên-máy-ảo)
    - [4.5. Kiểm tra kết quả triển khai](#45-kiểm-tra-kết-quả-triển-khai)
    - [4.6. Triển khai trên hai máy vật lý](#46-triển-khai-trên-hai-máy-vật-lý)
  - [5. Sử dụng các chức năng](#5-sử-dụng-các-chức-năng)
  - [6. Cấu trúc dự án](#6-cấu-trúc-dự-án)
  - [7. Kiểm thử](#7-kiểm-thử)
  - [8. Xử lý sự cố](#8-xử-lý-sự-cố)
  - [9. Phạm vi sử dụng và gỡ cài đặt](#9-phạm-vi-sử-dụng-và-gỡ-cài-đặt)
    - [Phạm vi sử dụng](#phạm-vi-sử-dụng)
    - [Tài khoản cho trẻ](#tài-khoản-cho-trẻ)
    - [Gỡ cài đặt](#gỡ-cài-đặt)
  - [10. Tài liệu](#10-tài-liệu)

## 1. Tổng quan

### 1.1. Kiến trúc

| Thành phần | Chức năng | Công nghệ |
|---|---|---|
| OGK-Agent | Dịch vụ Windows trên máy của trẻ: tính thời gian, khóa máy, lọc tên miền, chặn ứng dụng | Python, pywin32, dnslib, customtkinter |
| OGK-Server | Quản lý tài khoản và thiết bị, ký và phân phối chính sách, tổng hợp số liệu | Python, FastAPI, SQLite |
| Dashboard | Giao diện web dành cho phụ huynh và trang minh bạch dành cho trẻ | React, TypeScript, Vite |

Agent và máy chủ trao đổi dữ liệu qua HTTPS và WebSocket bảo mật, có ghim chứng chỉ. Chính sách được ký số Ed25519 và lưu trên máy của trẻ để tiếp tục có hiệu lực khi mất kết nối.

![Kiến trúc hệ thống OGK](docs/src/img/kien_truc.png)

Hình 1. Kiến trúc hệ thống.

### 1.2. Chức năng

| Nhóm | Mô tả |
|---|---|
| Thời gian sử dụng | Hạn mức theo ngày, lịch theo khung giờ, cảnh báo trước khi khóa, phát hiện thay đổi đồng hồ hệ thống |
| Tên miền | Lọc bằng DNS cục bộ theo nhóm hoặc theo tên miền, bắt buộc tìm kiếm an toàn |
| Ứng dụng | Chặn theo tên hoặc theo nhóm, nhận diện tệp đã đổi tên bằng SHA-256 |
| Báo cáo | Thời gian sử dụng, ứng dụng và tên miền truy cập nhiều nhất, xuất PDF và CSV |
| Điều khiển từ xa | Khóa, mở khóa, cấp thêm thời gian |
| Minh bạch với trẻ | Hiển thị chính sách và lý do bị chặn, yêu cầu thêm giờ, báo chặn nhầm |
| Bảo mật | Mật khẩu băm Argon2id, xác thực hai yếu tố, mã hóa dữ liệu nhạy cảm bằng AES-256-GCM |

### 1.3. Giới hạn thu thập dữ liệu

Hệ thống không thu thập nội dung tin nhắn, thao tác bàn phím, ảnh chụp màn hình và địa chỉ URL đầy đủ. Danh mục dữ liệu, mục đích và thời hạn lưu trữ được trình bày tại [PRIVACY.md](docs/PRIVACY.md).

## 2. Yêu cầu và cài đặt

Yêu cầu: Windows 10 hoặc 11 (64 bit), Python 3.11 trở lên, kết nối Internet khi cài đặt.

1. Cài đặt [Python](https://www.python.org/downloads/) với tùy chọn "Add python.exe to PATH".
2. Tải mã nguồn (trên GitHub: "Code", "Download ZIP") và giải nén.
3. Chạy `setup.bat`. Tệp này tạo môi trường Python, cài thư viện, sinh chứng chỉ TLS và khởi tạo cơ sở dữ liệu. Quá trình hoàn tất khi cửa sổ lệnh hiển thị "CAI DAT XONG".

Tài khoản phụ huynh dùng để đăng nhập dashboard:

```
Email:     demo@ogk.lab
Mật khẩu:  OgkDemo@2026
```

Hệ thống hỗ trợ hai cách triển khai:

| Tiêu chí | Một máy (mục 3) | Máy thật và máy ảo (mục 4) |
|---|---|---|
| Hình thức chạy agent | Tiến trình thường | Dịch vụ Windows |
| Lọc tên miền trên trình duyệt | Không | Có |
| Khóa toàn màn hình | Không, hiển thị dạng cửa sổ | Có |
| Phân quyền giữa phụ huynh và trẻ | Không | Có |
| Quyền Administrator | Không cần | Cần trên máy ảo |
| Chuẩn bị trước | Không | Máy ảo Windows có hai tài khoản |

## 3. Cài đặt nhanh trên một máy

Cách này không yêu cầu quyền Administrator và phù hợp để cài đặt, sử dụng thử trong thời gian ngắn. Trình duyệt đóng vai trò máy của phụ huynh, cửa sổ "Màn hình của em" đóng vai trò máy của trẻ.

1. Hoàn thành mục 2.
2. Chạy `run_demo.bat`. Máy chủ, agent, dashboard và giao diện của trẻ được khởi động tự động. Hai cửa sổ lệnh "OGK Server" và "OGK Agent (dev)" cần được duy trì trong quá trình sử dụng.
3. Trình duyệt mở https://localhost:8443. Tại cảnh báo chứng chỉ tự ký, chọn "Advanced", "Proceed", sau đó đăng nhập bằng tài khoản ở mục 2.
4. Tại trang "Trẻ và thiết bị", chọn "Thêm trẻ", sau đó chọn "Tạo mã ghép đôi".
5. Trên cửa sổ "Màn hình của em", chọn "Nhập mã ghép đôi" và nhập mã.
6. Sử dụng các chức năng theo mục 5. Khi kết thúc, chạy `stop_demo.bat`.

Cấu hình DNS của máy được giữ nguyên nên bộ lọc tên miền không áp dụng cho trình duyệt. Để lọc trực tiếp trên trình duyệt, sử dụng cách triển khai ở mục 4. Có thể kiểm tra riêng bộ lọc bằng lệnh sau khi hệ thống đã dừng:

```
.venv\Scripts\python tools\dns_dev_check.py
```

Kết quả: `www.facebook.com` trả về `127.0.0.1` (bị chặn), `olm.vn` trả về địa chỉ thật (được phép).

## 4. Triển khai đầy đủ trên máy thật và máy ảo

Cách triển khai này phản ánh đúng điều kiện sử dụng thực tế: máy của phụ huynh và máy của trẻ là hai máy riêng biệt, kết nối qua mạng. Máy ảo Windows cần được chuẩn bị trước theo mục 4.2; thời gian chuẩn bị không thuộc thời gian cài đặt OGK.

### 4.1. Mô hình

```
        MÁY THẬT (phụ huynh)                      MÁY ẢO (trẻ)
┌──────────────────────────────┐        ┌──────────────────────────────┐
│ OGK-Server, cổng 8443        │ HTTPS  │ OGK-Agent (dịch vụ Windows)  │
│ Dashboard trên trình duyệt   │<──────>│ Giao diện của trẻ            │
└──────────────────────────────┘        └──────────────────────────────┘
          Mạng ảo Hyper-V "Default Switch"
```

Máy ảo có hai tài khoản Windows, tương ứng với hai mức quyền:

| Tài khoản | Loại | Người dùng | Mục đích |
|---|---|---|---|
| `bo-me` | Administrator | Phụ huynh | Cài đặt và gỡ OGK-Agent |
| `tre-em` | Standard User | Trẻ | Sử dụng máy hằng ngày, chịu tác động của chính sách |

Việc tách hai tài khoản là điều kiện bảo mật của hệ thống. Tài khoản chuẩn không có quyền dừng dịch vụ, thay đổi DNS hoặc sửa tệp của OGK. Nếu trẻ sử dụng tài khoản Administrator, các biện pháp kiểm soát có thể bị vô hiệu hóa. Tên tài khoản có thể đặt tùy ý.

### 4.2. Chuẩn bị máy ảo

1. Trên máy thật, bật Hyper-V tại "Turn Windows features on or off" và khởi động lại. Hyper-V có trên Windows bản Pro, Enterprise và Education.
2. Trong Hyper-V Manager, tạo máy ảo Generation 2, bộ nhớ tối thiểu 4 GB, card mạng "Default Switch", cài đặt Windows 10 hoặc 11. Windows 11 yêu cầu bật TPM trong phần "Security" của máy ảo.
3. Khi cài đặt Windows, tạo tài khoản `bo-me` có quyền Administrator.
4. Tại "Settings", "Accounts", "Other users", tạo thêm tài khoản `tre-em`, loại Standard User.
5. Đăng nhập `bo-me`, cài đặt Python cho tất cả người dùng.
6. Tạo checkpoint để có thể khôi phục trạng thái ban đầu.

### 4.3. Cấu hình máy chủ trên máy thật

1. Hoàn thành mục 2.
2. Chạy `ipconfig` và ghi lại địa chỉ IPv4 của "vEthernet (Default Switch)", ví dụ 172.20.112.1.
3. Tại thư mục dự án, sinh chứng chỉ TLS cho địa chỉ này:

   ```
   .venv\Scripts\python tools\gen_certs.py --force --host 172.20.112.1
   ```

4. Chạy `run_server.bat`. Khi Windows Firewall yêu cầu, cho phép truy cập trên mạng Private và Public.
5. Truy cập https://localhost:8443. Tại cảnh báo chứng chỉ tự ký, chọn "Advanced", "Proceed", sau đó đăng nhập.
6. Tại trang "Trẻ và thiết bị", chọn "Thêm trẻ", sau đó chọn "Tạo mã ghép đôi". Hệ thống cấp mã 8 ký tự, có hiệu lực trong 10 phút.

### 4.4. Cài đặt agent trên máy ảo

Thực hiện bằng tài khoản `bo-me`:

1. Sao chép mã nguồn vào đường dẫn không dấu, ví dụ `C:\OGK-src`, và chạy `setup.bat`.
2. Sao chép hai tệp `certs\server_pin.txt` và `certs\ca.crt` từ máy thật vào thư mục `certs`, ghi đè tệp cùng tên. Hai tệp này giúp agent xác thực đúng máy chủ. Không sao chép các tệp `.key` vì đây là khóa riêng của máy chủ.
3. Chạy `install_agent_service.bat` và chấp nhận yêu cầu cấp quyền.
4. Nhập địa chỉ máy chủ, ví dụ `https://172.20.112.1:8443`, và mã ghép đôi.

Sau khi cài đặt, đăng xuất `bo-me` và đăng nhập `tre-em`. Biểu tượng OGK xuất hiện tại khay hệ thống.

### 4.5. Kiểm tra kết quả triển khai

| Nội dung | Cách kiểm tra | Kết quả mong đợi |
|---|---|---|
| Dịch vụ | Chạy `sc query OGKAgent` trên máy ảo | Trạng thái `RUNNING` |
| Kết nối | Trang "Tổng quan" trên dashboard | Thiết bị trực tuyến |
| Tên miền bị chặn | Chạy `nslookup www.facebook.com` trên máy ảo | Trả về `127.0.0.1` |
| Tên miền được phép | Truy cập https://olm.vn trên máy ảo | Trang hiển thị bình thường |
| Phân quyền | Thay đổi DNS bằng tài khoản `tre-em` | Windows yêu cầu mật khẩu Administrator |

### 4.6. Triển khai trên hai máy vật lý

Quy trình tương tự mục 4.3 và 4.4, thay địa chỉ của "Default Switch" bằng địa chỉ IPv4 của máy phụ huynh trong mạng nội bộ. Hai máy phải thuộc cùng một mạng cho phép kết nối trực tiếp giữa các thiết bị.

## 5. Sử dụng các chức năng

<p align="center">
  <img src="docs/screenshots/overview_1280.png" alt="Dashboard của phụ huynh" height="260">
  <img src="docs/screenshots/tray/home_active.png" alt="Giao diện trên máy của trẻ" height="260">
</p>

Hình 2. Dashboard của phụ huynh (trái) và giao diện trên máy của trẻ (phải).

Ở các trang "Thời gian", "Ứng dụng", "Website", "Báo cáo" và "Nhiệm vụ thưởng giờ", chọn hồ sơ của trẻ ở góc trên bên phải trước khi thao tác. Thay đổi chính sách có hiệu lực sau khi chọn "Lưu thay đổi".

| Chức năng | Trang | Cách sử dụng |
|---|---|---|
| Hạn mức thời gian | Thời gian | Đặt số phút tại "Ngày thường" và "Cuối tuần". Khi hết hạn mức, máy của trẻ đếm ngược 60 giây rồi khóa. |
| Lịch sử dụng | Thời gian | Chọn các khung giờ được phép tại "Lịch tuần". Máy của trẻ bị khóa ngoài các khung giờ này. |
| Chặn ứng dụng | Ứng dụng | Tại "Luôn chặn", nhập tên tệp chạy, ví dụ `notepad.exe`, và chọn "Thêm". Ứng dụng bị đóng khi khởi chạy. |
| Lọc tên miền | Website | Chọn "Cho phép" hoặc "Chặn" cho từng nhóm, hoặc thêm tên miền vào "Luôn chặn". |
| Điều khiển từ xa | Tổng quan | Chọn "Khóa máy", "Mở khóa" hoặc "+15 phút". |
| Yêu cầu thêm giờ | Yêu cầu của con | Trẻ chọn "Xin bố mẹ thêm giờ". Phụ huynh chọn "Đồng ý" hoặc "Từ chối" và nhập lời nhắn. |
| Nhiệm vụ thưởng giờ | Nhiệm vụ thưởng giờ | Giao nhiệm vụ kèm số phút thưởng, duyệt sau khi trẻ báo hoàn thành. |
| Báo cáo | Báo cáo | Xem số liệu theo ngày hoặc theo tuần, xuất PDF hoặc CSV. |
| Nhật ký | Nhật ký thay đổi | Xem lịch sử thay đổi chính sách, yêu cầu và sự cố. |
| Xác thực hai yếu tố | Cài đặt | Chọn "Bật xác thực hai yếu tố", nhập khóa được cấp vào ứng dụng xác thực và xác nhận mã 6 số. |

Hai hồ sơ mẫu "Na" và "Bin" có sẵn số liệu giả lập để xem báo cáo.

## 6. Cấu trúc dự án

```
OGK/
├── agent/ogk_agent/        OGK-Agent (Python)
│   ├── core/               Chính sách, tính thời gian, khóa máy
│   ├── apps/               Nhận diện và chặn ứng dụng
│   ├── dns/                Lọc tên miền
│   ├── sync/               Đồng bộ với máy chủ
│   ├── storage/            Lưu trữ cục bộ
│   ├── ipc/                Giao tiếp giữa dịch vụ và giao diện
│   ├── tray/               Giao diện trên máy của trẻ
│   └── platform/           Chế độ phát triển và dịch vụ Windows
├── server/                 OGK-Server (FastAPI, SQLite)
│   ├── app/routers/        API
│   ├── app/models/         Bảng dữ liệu
│   ├── app/services/       Nghiệp vụ
│   ├── app/security/       Mật khẩu, mã hóa, chữ ký số
│   ├── app/jobs/           Xóa dữ liệu quá 90 ngày
│   └── alembic/            Quản lý phiên bản cơ sở dữ liệu
├── dashboard/              Dashboard (React, TypeScript)
│   ├── src/                Mã nguồn
│   └── dist/               Bản build
├── tests/                  Kiểm thử
│   ├── unit/               Kiểm thử đơn vị
│   ├── integration/        Kiểm thử tích hợp
│   └── results/            Kết quả và số liệu đo
├── docs/                   Báo cáo và tài liệu
├── tools/                  Công cụ hỗ trợ
├── assets/                 Logo, phông chữ
├── certs/                  Chứng chỉ TLS do setup.bat sinh
└── *.bat                   Tệp cài đặt, khởi chạy và kiểm thử
```

## 7. Kiểm thử

Chạy `run_tests.bat`. Bộ kiểm thử không yêu cầu kết nối Internet và quyền Administrator.

| Loại | Số lượng | Đạt |
|---|---|---|
| Kiểm thử đơn vị | 126 | 126 |
| Kiểm thử tích hợp | 77 | 77 |
| Tổng | 203 | 203 |

Minh chứng: [ảnh kết quả](tests/results/run_tests_window.png), [số liệu đo](tests/results).

## 8. Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| `setup.bat` không tìm thấy Python | Cài lại Python với tùy chọn "Add python.exe to PATH" |
| Lỗi khi cài thư viện | Kiểm tra kết nối Internet, chạy lại `setup.bat` |
| Cổng 8443 đã được sử dụng | Chạy `netstat -ano \| findstr :8443` để xác định và dừng tiến trình chiếm cổng |
| Trình duyệt cảnh báo chứng chỉ | Chọn "Proceed" hoặc chạy `tools\trust_lab_ca.bat`; hoàn tác bằng `tools\untrust_lab_ca.bat` |
| Không hiển thị giao diện của trẻ | Kiểm tra khay hệ thống hoặc chạy `run_tray.bat` |
| Thiết bị đã ghép đôi với hồ sơ khác | Gỡ thiết bị tại trang "Trẻ và thiết bị", sau đó ghép đôi lại |
| Lỗi "Pin không khớp" | Sao chép lại `certs\server_pin.txt`, cài đặt agent và ghép đôi lại |
| Máy của trẻ không kết nối được máy chủ | Kiểm tra địa chỉ IP, chứng chỉ và tường lửa. Địa chỉ của "Default Switch" có thể thay đổi sau khi khởi động lại; khi đó thực hiện lại mục 4.3 và 4.4 |

## 9. Phạm vi sử dụng và gỡ cài đặt

### Phạm vi sử dụng

OGK chỉ dành cho cha mẹ hoặc người giám hộ hợp pháp của trẻ chưa thành niên, và trẻ phải được thông báo. Không cài đặt OGK trên thiết bị của người khác.

### Tài khoản cho trẻ

Tài khoản Windows của trẻ phải là tài khoản chuẩn (Standard User), theo lý do trình bày tại mục 4.1.

### Gỡ cài đặt

- Trên máy của trẻ: đăng nhập tài khoản Administrator, chạy `uninstall_agent.bat` và nhập mật khẩu dashboard của phụ huynh. Cấu hình DNS và tường lửa được khôi phục.
- Trên máy của phụ huynh, hoặc khi triển khai trên một máy: chạy `stop_demo.bat`, sau đó xóa thư mục dự án.

## 10. Tài liệu

- [Báo cáo đồ án](docs/BaoCao.docx)
- [Báo cáo kỹ thuật mạng](docs/BaoCaoKyThuatMang.pdf)
- [Hướng dẫn cài dịch vụ Windows](agent/HUONG_DAN_CAI_DICH_VU.md)
- [Quyền riêng tư, bản dành cho phụ huynh](docs/PRIVACY.md)
- [Quyền riêng tư, bản dành cho trẻ](docs/PRIVACY_CHO_EM.md)
- [Mô hình đe dọa](docs/THREATMODEL.md)
- [Nhật ký sử dụng AI](docs/AI_USAGE.md)
