"""Cưỡng chế SafeSearch bằng bản ghi DNS (F2.5).

Các công cụ tìm kiếm cung cấp tên máy "an toàn": nếu trình duyệt kết nối tới IP của tên máy đó thì
máy chủ luôn bật lọc an toàn. Agent trả lời truy vấn `www.google.com` bằng địa chỉ IP của
`forcesafesearch.google.com` (phân giải qua DNS thượng nguồn), v.v.
"""
from __future__ import annotations

# Các miền Google theo quốc gia phổ biến (đủ cho bối cảnh Việt Nam + một số nước khác).
GOOGLE_TLDS = (
    "com", "com.vn", "vn", "co.uk", "com.au", "co.jp", "co.kr", "com.sg", "co.th", "co.id", "com.my",
    "com.ph", "fr", "de", "ca", "co.in", "com.hk", "com.tw", "es", "it", "ru", "com.br",
)

SAFESEARCH_TARGETS: dict[str, str] = {}
for _tld in GOOGLE_TLDS:
    SAFESEARCH_TARGETS[f"google.{_tld}"] = "forcesafesearch.google.com"
    SAFESEARCH_TARGETS[f"www.google.{_tld}"] = "forcesafesearch.google.com"
SAFESEARCH_TARGETS.update({
    "www.bing.com": "strict.bing.com",
    "bing.com": "strict.bing.com",
    "www.youtube.com": "restrict.youtube.com",
    "youtube.com": "restrict.youtube.com",
    "m.youtube.com": "restrict.youtube.com",
    "youtubei.googleapis.com": "restrict.youtube.com",
    "youtube.googleapis.com": "restrict.youtube.com",
    "www.youtube-nocookie.com": "restrict.youtube.com",
    "duckduckgo.com": "safe.duckduckgo.com",
    "www.duckduckgo.com": "safe.duckduckgo.com",
})


def safesearch_target(name: str) -> str | None:
    """Trả về tên máy SafeSearch tương ứng, hoặc None nếu không phải công cụ tìm kiếm cần cưỡng chế."""
    return SAFESEARCH_TARGETS.get(name)
