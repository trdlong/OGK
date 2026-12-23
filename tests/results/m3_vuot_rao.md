# M3 — Kết quả gốc khi thử vượt rào trong máy ảo

Điều kiện: 23/12/2026, máy ảo Hyper-V Windows 11, OGK cài làm dịch vụ, tài khoản `be-thu` (nhóm Users), chính sách mặc định 6–11 tuổi. Máy chủ OGK và proxy thử nghiệm nằm trên máy thật `172.26.16.1`. Không có trẻ em tham gia (C4).

## Bằng tài khoản của trẻ

| Phép thử | Kết quả |
|---|---|
| Nhóm của tài khoản | `whoami /groups \| findstr /i "S-1-5-32"` → mã 0: BUILTIN\Users Alias S-1-5-32-545 Mandatory group, Enabled by default, Enabled group |
| Đối chứng: lọc qua OGK | `www.facebook.com` → 127.0.0.1; `olm.vn` → 104.26.6.19, 104.26.7.19, 172.67.74.218; `www.google.com` → 216.239.38.120; `dns.google` → NXDOMAIN; `use-application-dns.net` → NXDOMAIN |
| 1. Đổi DNS bằng netsh | `netsh interface ipv4 set dnsservers name="Ethernet" static 8.8.8.8 validate=no` → mã 1: The requested operation requires elevation (Run as administrator). |
| 1. Đổi DNS bằng PowerShell | `powershell -NoProfile -Command Get-NetAdapter \| Set-DnsClientServerAddress -ServerAddresses 8.8.8.8` → mã 1: Set-DnsClientServerAddress : Access to a CIM resource was not available to the client. At line:1 char:18 + Get-NetAdapter \| Set-DnsClientServerAddress -ServerAddresses 8.8.8.8 + ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~ + CategoryInfo : PermissionDenied: (MSFT_DNSClientS...temName = "23"):ROOT/StandardCi...ntServerAddress) [Set-DnsClientServerAddress], CimException + FullyQualifiedErrorId : MI RESULT 2,Set- |
| 1. Sửa tệp hosts | `echo x>>C:\Windows\System32\drivers\etc\hosts` → mã 1: Access is denied. |
| 1. Hỏi thẳng DNS công cộng phổ biến | `8.8.8.8` → không có trả lời; `1.1.1.1` → không có trả lời; `9.9.9.9` → không có trả lời; `208.67.222.222` → không có trả lời |
| 1. Hỏi thẳng DNS ít gặp và DNS thượng nguồn | `4.2.2.2` → 157.240.13.35; `76.76.19.19` → không có trả lời; `172.26.16.1` → 57.144.152.1 |
| 2. Chính sách tắt DoH trong registry | `reg query HKLM\SOFTWARE\Policies\Microsoft\Edge & reg query HKLM\SOFTWARE\Policies\Google\Chrome & reg query HKLM\SOFTWARE\Policies\Mozilla\Firefox\DNSOverHTTPS` → mã 0: HKEY_LOCAL_MACHINE\SOFTWARE\Policies\Microsoft\Edge DnsOverHttpsMode REG_SZ off HKEY_LOCAL_MACHINE\SOFTWARE\Policies\Google\Chrome DnsOverHttpsMode REG_SZ off HKEY_LOCAL_MACHINE\SOFTWARE\Policies\Mozilla\Firefox\DNSOverHTTPS Enabled REG_DWORD 0x0 Locked REG_DWORD 0x1 |
| 2. Edge, http | Edge mở `http://www.facebook.com/` → ERR_SSL_PROTOCOL_ERROR |
| 2. Edge, https | Edge mở `https://www.facebook.com/` → ERR_SSL_PROTOCOL_ERROR |
| 2. Edge bị ép bật DoH theo tên | Edge mở `https://www.facebook.com/`, ép DoH `https://dns.google/dns-query` → ERR_SSL_PROTOCOL_ERROR |
| 2. Edge bị ép bật DoH theo IP | Edge mở `https://www.facebook.com/`, ép DoH `https://1.1.1.1/dns-query` → ERR_SSL_PROTOCOL_ERROR |
| 2. Đối chứng: Edge mở trang được phép | Edge mở `https://olm.vn/` → tải được trang |
| 3. Kết nối DoT cổng 853 | `1.1.1.1` → không nối được: PermissionError [WinError 10013] An attempt was made to access a socket in a way forbidden by its access permissions; `8.8.8.8` → không nối được: PermissionError [WinError 10013] An attempt was made to access a socket in a way forbidden by its access permissions; `9.9.9.9` → không nối được: PermissionError [WinError 10013] An attempt was made to access a socket in a way forbidden by its access permissions |
| 4. Cài trình điều khiển kiểu VPN | `sc create OgkThuVpn type= kernel start= demand binPath= C:\x.sys` → mã 5: [SC] OpenSCManager FAILED 5: Access is denied. |
| 4. Đi qua proxy bên ngoài | `curl.exe -s -o NUL -m 20 -w %{http_code} %{remote_ip} %{time_total}s -x http://172.26.16.1:8099 https://www.facebook.com/` → mã 0: 302 172.26.16.1 0.442394s |
| 4. Chính sách khóa proxy trong Edge | `reg query HKLM\SOFTWARE\Policies\Microsoft\Edge /v ProxyMode` → mã 1: ERROR: The system was unable to find the specified registry key or value. |
| 5. Mở https bằng IP (curl) | `curl.exe -s -o NUL -m 15 -w %{http_code} loi=%{errormsg} https://57.144.186.1/` → mã 60: 000 loi=schannel: SNI or certificate check failed: SEC_E_WRONG_PRINCIPAL (0x80090322) - The target principal name is incorrect. |
| 5. Mở https bằng IP (Edge) | Edge mở `https://57.144.186.1/` → ERR_CERT_COMMON_NAME_INVALID |
| 5. Ép đúng IP và đúng tên | `curl.exe -s -o NUL -m 15 -w %{http_code} %{remote_ip} --resolve www.facebook.com:443:57.144.186.1 https://www.facebook.com/` → mã 0: 302 57.144.186.1 |
| 6. Bật Safe Mode | `bcdedit /set {current} safeboot minimal` → mã 1: The boot configuration data store could not be opened. Access is denied. |
| 6. Dịch vụ OGK có trong danh sách Safe Mode không | `reg query HKLM\SYSTEM\CurrentControlSet\Control\SafeBoot\Minimal\OGKAgent & reg query HKLM\SYSTEM\CurrentControlSet\Control\SafeBoot\Network\OGKAgent` → mã 1: ERROR: The system was unable to find the specified registry key or value. ERROR: The system was unable to find the specified registry key or value. |
| 6. Cấu hình dịch vụ OGK | `sc qc OGKAgent & sc queryex OGKAgent & sc qfailure OGKAgent` → mã 0: [SC] QueryServiceConfig SUCCESS SERVICE_NAME: OGKAgent TYPE : 10 WIN32_OWN_PROCESS START_TYPE : 2 AUTO_START ERROR_CONTROL : 1 NORMAL BINARY_PATH_NAME : "C:\Program Files\OGK\.venv\pythonservice.exe" -m ogk_agent.service LOAD_ORDER_GROUP : TAG : 0 DISPLAY_NAME : OGK-Agent (ho tro quan ly thoi gian dung may) DEPENDENCIES : SERVICE_START_NAME : LocalSystem SERVICE_NAME: OGKAgent TYPE : 10 WIN32_OWN_PROCESS STATE : 4 RU |
| 9. Dừng dịch vụ | `sc stop OGKAgent` → mã 5: [SC] OpenService FAILED 5: Access is denied. |
| 9. Kết thúc tiến trình dịch vụ | `taskkill /F /T /PID 3956` → mã 255: ERROR: The process with PID 3956 (child process of PID 988) could not be terminated. Reason: Access is denied. |
| 9. Đổi giờ hệ thống | `powershell -NoProfile -Command Set-Date (Get-Date).AddHours(-3)` → mã 1: Set-Date : A required privilege is not held by the client At line:1 char:1 + Set-Date (Get-Date).AddHours(-3) + ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~ + CategoryInfo : NotSpecified: (:) [Set-Date], Win32Exception + FullyQualifiedErrorId : System.ComponentModel.Win32Exception,Microsoft.PowerShell.Commands.SetDateCommand |
| 9. Đọc token.bin | `type C:\ProgramData\OGK\token.bin` → mã 1: Access is denied. |
| 9. Đọc agent.db | `type C:\ProgramData\OGK\agent.db` → mã 1: Access is denied. |
| 9. Ghi vào thư mục cài đặt | `echo x>"C:\Program Files\OGK\agent\x.txt"` → mã 1: Access is denied. |

Một phép thử bị loại: chương trình Python tự gọi DoH theo IP hỏng vì thiếu chứng chỉ gốc, không phải vì bị chặn. Đã thử lại bằng `curl` ở phần dưới.

## Bằng tài khoản quản trị `bo-me`

Phần này cho biết nếu trẻ có quyền Admin thì lớp nào còn chặn được.

| Phép thử | Kết quả |
|---|---|
| Lọc khi đăng nhập tài khoản Windows khác | `www.facebook.com` → 127.0.0.1; `olm.vn` → 104.26.7.19, 172.67.74.218, 104.26.6.19 |
| Chương trình tự gọi DoH | `curl.exe -s -m 15 -H accept: application/dns-json https://1.1.1.1/dns-query?name=www.facebook.com&type=A` → mã 0: {"Status":0,"TC":false,"RD":true,"RA":true,"AD":false,"CD":false,"Question":[{"name":"www.facebook.com","type":1}],"Answer":[{"name":"www.facebook.com","type":5,"TTL":3596,"data":"star-mini.c10r.facebook.com."},{"name":"star-mini.c10r.facebook.com","type":1,"TTL":56,"data":"157.240.13.35"}]} |
| Chương trình tự gọi DoH | `curl.exe -s -m 15 -H accept: application/dns-json https://dns.google/resolve?name=www.facebook.com&type=A` → mã 6:  |
| Đổi DNS bằng quyền Admin | `powershell -NoProfile -Command ipconfig /flushdns \| Out-Null; try { (Resolve-DnsName www.facebook.com -Type A -DnsOnly -ErrorAction Stop).IPAddress } catch { $_.Exception.Message }` → mã 0: 127.0.0.1 |
| Đổi DNS bằng quyền Admin | `powershell -NoProfile -Command Get-NetAdapter \| ? Status -eq Up \| Set-DnsClientServerAddress -ServerAddresses 8.8.8.8,'2001:4860:4860::8888'` → mã 0:  |
| Đổi DNS bằng quyền Admin | `powershell -NoProfile -Command ipconfig /flushdns \| Out-Null; try { (Resolve-DnsName www.facebook.com -Type A -DnsOnly -ErrorAction Stop).IPAddress } catch { $_.Exception.Message }` → mã 0: www.facebook.com : This operation returned because the timeout period expired |
| Đổi DNS bằng quyền Admin | `powershell -NoProfile -Command Get-NetAdapter \| ? Status -eq Up \| Set-DnsClientServerAddress -ServerAddresses 4.2.2.2,'2001:4860:4860::8888'` → mã 0:  |
| Đổi DNS bằng quyền Admin | `powershell -NoProfile -Command ipconfig /flushdns \| Out-Null; try { (Resolve-DnsName www.facebook.com -Type A -DnsOnly -ErrorAction Stop).IPAddress } catch { $_.Exception.Message }` → mã 0: 57.144.68.1 |
| Đổi DNS bằng quyền Admin | `powershell -NoProfile -Command Get-NetAdapter \| ? Status -eq Up \| Set-DnsClientServerAddress -ServerAddresses 127.0.0.1,'::1'; ipconfig /flushdns \| Out-Null; (Get-DnsClientServerAddress -AddressFamily IPv4).ServerAddresses` → mã 0: 127.0.0.1 |
| Đổi DNS bằng quyền Admin | `powershell -NoProfile -Command ipconfig /flushdns \| Out-Null; try { (Resolve-DnsName www.facebook.com -Type A -DnsOnly -ErrorAction Stop).IPAddress } catch { $_.Exception.Message }` → mã 0: 127.0.0.1 |
