"""Tra nhóm phân loại của tên miền theo bảng trong chính sách (F2.4) và rút tên miền cấp hai.

- Bảng phân loại do server gửi trong chính sách đã ký (`domain_categories`), gốc từ
  server/data/categories.csv.
- Tra theo hậu tố nhãn: `m.facebook.com` → thử `m.facebook.com`, rồi `facebook.com`.
- Tên miền cấp hai (miền đăng ký được) dùng danh sách hậu tố công khai (Public Suffix List) đóng gói
  sẵn trong tldextract; TẮT tải từ mạng (ràng buộc C3).
"""
from __future__ import annotations

from functools import lru_cache

import tldextract

# suffix_list_urls=() và cache_dir=None → chỉ dùng bản snapshot đi kèm thư viện, không gọi mạng.
_EXTRACT = tldextract.TLDExtract(cache_dir=None, suffix_list_urls=(), fallback_to_snapshot=True)


def label_suffixes(name: str):
    """Sinh các hậu tố theo nhãn: a.b.example.com → a.b.example.com, b.example.com, example.com, com."""
    parts = name.split(".")
    for i in range(len(parts)):
        yield ".".join(parts[i:])


@lru_cache(maxsize=4096)
def registrable_domain(name: str) -> str:
    """Tên miền cấp hai/miền đăng ký được: 'a.b.hcmus.edu.vn' → 'hcmus.edu.vn'."""
    r = _EXTRACT(name)
    top = r.top_domain_under_public_suffix
    return top or name


class CategoryIndex:
    def __init__(self, mapping: dict[str, str] | None = None):
        self.mapping = {k.lower().rstrip("."): v for k, v in (mapping or {}).items()}

    def category_of(self, name: str) -> str:
        """Nhóm của tên miền (khớp hậu tố dài nhất), mặc định 'uncategorized'."""
        for suffix in label_suffixes(name):
            cat = self.mapping.get(suffix)
            if cat:
                return cat
        return "uncategorized"
