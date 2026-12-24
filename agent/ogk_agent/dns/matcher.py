"""Quyết định cho phép/chặn một tên miền (F2.3, F2.4, F2.5, F2.6, NT6, NT4).

Thứ tự tra (dừng ở luật đầu tiên khớp):
    0. Chuẩn hóa: chữ thường, bỏ dấu chấm cuối, IDN → punycode.
    1. Miền canary DoH `use-application-dns.net` → NXDOMAIN.
    2. Máy chủ OGK → luôn cho phép (không tự cắt đường đồng bộ).
    3. NT6 — danh sách miễn chặn vĩnh viễn → CHO PHÉP, TRƯỚC MỌI LUẬT CHẶN.
    4. Phụ huynh đang tạm nghỉ (F4.6) → cho phép.
    5. Danh sách cho phép của phụ huynh.
    6. Danh sách chặn của phụ huynh.
    7. Điểm cuối DoH phổ biến → NXDOMAIN.
    8. Nhóm phân loại (6 nhóm) theo chính sách; nhóm "trò chơi" theo ngân sách nhóm.
    9. "Chưa phân loại" theo chính sách (mặc định cho phép — lập luận trong QUYET_DINH_THIET_KE.md).
Cuối cùng, nếu được phép và là công cụ tìm kiếm → trả lời bằng IP SafeSearch.

Khớp theo NHÃN: luật `example.com` khớp `example.com` và `a.b.example.com`, KHÔNG khớp `notexample.com`.
"""
from __future__ import annotations

from collections.abc import Callable, Container
from dataclasses import dataclass

from ..core.policy import Policy
from .categories import CategoryIndex, label_suffixes, registrable_domain
from .doh import DOH_CANARY, DOH_ENDPOINTS
from .safesearch import safesearch_target

CATEGORY_LABELS_VI = {
    "education": "Giáo dục", "entertainment": "Giải trí", "social": "Mạng xã hội", "games": "Trò chơi",
    "inappropriate": "Không phù hợp lứa tuổi", "uncategorized": "Chưa phân loại",
}


# Một dịch vụ dùng nhiều tên miền: bố mẹ chỉ biết tên chính. Chặn youtube.com mà không chặn máy chủ video thì đoạn đang
# phát vẫn chạy tiếp. Tên miền nào bố mẹ đặt riêng trong "Luôn cho phép" thì vẫn được mở.
SAME_SERVICE: dict[str, tuple[str, ...]] = {
    "youtube.com": ("youtu.be", "ytimg.com", "googlevideo.com", "youtube-nocookie.com", "youtubei.googleapis.com",
                    "youtube.googleapis.com"),
    "facebook.com": ("fb.com", "fbcdn.net", "facebook.net", "messenger.com"),
    "instagram.com": ("cdninstagram.com",),
    "tiktok.com": ("tiktokcdn.com", "tiktokv.com"),
}
MAIN_SITE = {extra: main for main, extras in SAME_SERVICE.items() for extra in extras}


@dataclass
class Decision:
    action: str            # allow | block | nxdomain | safesearch
    source: str            # nt6 | server | pause | parent_allow | parent_block | doh | canary | category
    reason: str = ""       # lời giải thích cho trẻ (NT4)
    category: str = ""
    target: str = ""       # tên máy SafeSearch
    site: str = ""         # tên trang để báo cho em và bố mẹ khi bị chặn (googlevideo.com → youtube.com)

    @property
    def blocked(self) -> bool:
        return self.action in ("block", "nxdomain") and self.source not in ("canary", "doh")


def normalize_name(name: str) -> str:
    """Chuẩn hóa tên miền: chữ thường, bỏ dấu chấm cuối, chuyển IDN (tiếng Việt có dấu) sang punycode."""
    n = name.strip().rstrip(".").lower()
    if not n:
        return n
    try:
        n.encode("ascii")
    except UnicodeEncodeError:
        n = n.encode("idna").decode("ascii")
    return n


def matches_any(name: str, rules: Container[str]) -> str | None:
    """Trả về luật khớp (theo hậu tố nhãn) hoặc None."""
    for suffix in label_suffixes(name):
        if suffix in rules:
            return suffix
    return None


class DomainMatcher:
    def __init__(self, policy: Policy, server_hosts: set[str] | None = None,
                 games_exhausted: Callable[[], bool] = lambda: False,
                 paused: Callable[[], bool] = lambda: False,
                 expired_limited: Callable[[], bool] = lambda: False):
        self.server_hosts = {normalize_name(h) for h in (server_hosts or set())}
        self.games_exhausted = games_exhausted
        self.paused = paused
        self.expired_limited = expired_limited
        self.update_policy(policy)

    def update_policy(self, policy: Policy) -> None:
        web = policy.body.get("web", {})
        self.owner = policy.rule_owner
        self.safe = {normalize_name(d) for d in policy.safe_domains()}
        self.allow = {normalize_name(d) for d in web.get("allow", [])}
        # tên miền → luật bố mẹ đã đặt (để lời giải thích nói đúng tên trang bố mẹ chặn)
        chosen = [normalize_name(d) for d in web.get("block", [])]
        self.block = {extra: d for d in chosen for extra in SAME_SERVICE.get(d, ())} | {d: d for d in chosen}
        self.cat_actions: dict[str, str] = dict(web.get("categories", {}))
        self.cat_actions["inappropriate"] = "block"  # luôn chặn, kể cả chính sách thiếu
        self.safesearch = bool(web.get("safesearch", True))
        self.categories = CategoryIndex(policy.body.get("domain_categories", {}))
        self.doh = set(DOH_ENDPOINTS)

    def decide(self, raw_name: str) -> Decision:
        name = normalize_name(raw_name)
        if name == DOH_CANARY or name.endswith("." + DOH_CANARY):
            return Decision("nxdomain", "canary", "Báo cho trình duyệt dùng DNS của hệ thống")
        if name in self.server_hosts:
            return Decision("allow", "server")
        if matches_any(name, self.safe):
            return self._finish(name, Decision("allow", "nt6", "Trang an toàn luôn được mở"))
        if self.paused():
            return Decision("allow", "pause")
        if matches_any(name, self.allow):
            return self._finish(name, Decision("allow", "parent_allow"))
        if rule := matches_any(name, self.block):
            return Decision("block", "parent_block",
                            f"{self.owner} đã chặn trang {self.block[rule]}.", self.categories.category_of(name),
                            site=registrable_domain(self.block[rule]))
        if matches_any(name, self.doh):
            return Decision("nxdomain", "doh", "Chặn DNS mã hóa để bộ lọc hoạt động đúng")
        cat = self.categories.category_of(name)
        if cat == "education" and self.expired_limited():
            return self._finish(name, Decision("allow", "category", "", cat))
        action = self.cat_actions.get(cat, "allow")
        label = CATEGORY_LABELS_VI.get(cat, cat)
        if action == "block":
            return Decision("block", "category", f"Trang thuộc nhóm “{label}”. {self.owner} đã đặt luật chặn nhóm này.", cat,
                            site=self._shown_site(name, cat))
        if action == "budget" and self.games_exhausted():
            return Decision("block", "category",
                            f"Hôm nay em đã dùng hết giờ cho nhóm “{label}”. Luật do {self.owner} đặt.", cat,
                            site=self._shown_site(name, cat))
        return self._finish(name, Decision("allow", "category", "", cat))

    def _shown_site(self, name: str, cat: str) -> str:
        """Máy chủ hình, video của một dịch vụ thì báo tên dịch vụ, nếu chính dịch vụ đó cũng đang bị chặn cùng nhóm."""
        extra = matches_any(name, MAIN_SITE)
        main = MAIN_SITE[extra] if extra else ""
        if main and not matches_any(main, self.allow) and self.categories.category_of(main) == cat:
            return main
        return registrable_domain(name)

    def _finish(self, name: str, d: Decision) -> Decision:
        if d.action == "allow" and self.safesearch:
            target = safesearch_target(name)
            if target:
                return Decision("safesearch", d.source, "Bật tìm kiếm an toàn", d.category, target)
        return d
