"""Đối phó DNS-over-HTTPS (F2.6).

Trình duyệt có thể tự gửi truy vấn DNS mã hóa tới máy chủ DoH, đi vòng qua DNS proxy của OGK.
Ba lớp đối phó:
1. Chặn (NXDOMAIN) tên miền của các điểm cuối DoH phổ biến → trình duyệt không kết nối được và
   quay về DNS hệ thống.
2. Trả NXDOMAIN cho miền canary `use-application-dns.net` → Firefox hiểu là "mạng này có lọc", tự
   tắt DoH mặc định.
3. Script `tools/browser_policy.bat` (cần Admin) đặt chính sách tắt DoH cho Chrome/Edge/Firefox.
Giới hạn: DoH cấu hình thủ công tới IP cứng hoặc máy chủ DoH ít phổ biến không chặn được bằng DNS.
"""
from __future__ import annotations

DOH_CANARY = "use-application-dns.net"

DOH_ENDPOINTS: tuple[str, ...] = (
    "dns.google",
    "dns.google.com",
    "cloudflare-dns.com",
    "mozilla.cloudflare-dns.com",
    "chrome.cloudflare-dns.com",
    "one.one.one.one",
    "1dot1dot1dot1.cloudflare-dns.com",
    "dns.quad9.net",
    "dns9.quad9.net",
    "doh.opendns.com",
    "doh.familyshield.opendns.com",
    "dns.adguard.com",
    "dns.adguard-dns.com",
    "doh.cleanbrowsing.org",
    "dns.nextdns.io",
    "doh.mullvad.net",
)
