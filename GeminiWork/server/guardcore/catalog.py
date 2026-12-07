"""NT6 permanent safelist, domain catalog loader, domain normalization, and strict NT2 subject checks."""
from __future__ import annotations

import csv
import ipaddress
import re
from functools import lru_cache
from pathlib import Path

# NT6 permanent un-blockable safety & education anchors
NT6_SAFE_DOMAINS: tuple[str, ...] = (
    "tongdai111.vn",
    "moet.gov.vn",
    "chinhphu.vn",
)

NT6_EMERGENCY_HOTLINES: tuple[tuple[str, str], ...] = (
    ("111", "Tổng đài Quốc gia Bảo vệ Trẻ em"),
    ("112", "Tìm kiếm cứu nạn"),
    ("113", "Cảnh sát phản ứng nhanh"),
    ("114", "Cứu hỏa & cứu hộ"),
    ("115", "Cấp cứu y tế"),
)

CATEGORY_META: dict[str, str] = {
    "education": "Học tập & Tra cứu",
    "entertainment": "Giải trí lành mạnh",
    "social": "Mạng xã hội",
    "games": "Trò chơi trực tuyến",
    "inappropriate": "Không phù hợp lứa tuổi",
    "uncategorized": "Chưa phân loại",
}

CATALOG_FILE = Path(__file__).resolve().parent / "data" / "domain_catalog.csv"

_DOMAIN_RE = re.compile(r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")
_PUNY_RE = re.compile(r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+xn--[a-z0-9-]{2,59}$")
_CTL_RE = re.compile(r"[\x00-\x1f\x7f]")
_DOMAIN_SUBJ_RE = re.compile(r"^[a-z0-9](?:[a-z0-9.-]{0,118}[a-z0-9])?$")
_APP_SUBJ_RE = re.compile(r"^[a-z0-9][a-z0-9 ._+\-()]{0,79}$")
_BAD_SUBJ_TOKENS = ("/", "\\", "?", "://", "#", "@", "<", ">")
_FORMULA_CHARS = ("=", "+", "-", "@", "\t", "\r")


@lru_cache(maxsize=1)
def _raw_catalog() -> dict[str, str]:
    out: dict[str, str] = {}
    if CATALOG_FILE.exists():
        with CATALOG_FILE.open("r", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                d = (row.get("domain") or "").strip().lower()
                c = (row.get("category") or "").strip().lower()
                if d and c in CATEGORY_META:
                    out[d] = c
    return out


def domain_catalog_copy() -> dict[str, str]:
    return dict(_raw_catalog())


def is_nt6_protected(domain: str) -> bool:
    d = domain.strip().lower().rstrip(".")
    return any(d == s or d.endswith("." + s) for s in NT6_SAFE_DOMAINS)


def normalize_domain(raw: str) -> str:
    v = (raw or "").strip().lower()
    for p in ("http://", "https://"):
        if v.startswith(p):
            v = v[len(p):]
    v = v.split("/")[0].split("?")[0].split("#")[0].split(":")[0].rstrip(".")
    if v.startswith("*."):
        v = v[2:]
    if not v:
        raise ValueError(f"Tên miền không hợp lệ: {raw}")
    try:
        ipaddress.ip_address(v)
        raise ValueError(f"Chỉ nhập tên miền, không nhập địa chỉ IP: {raw}")
    except ValueError as exc:
        if "địa chỉ IP" in str(exc):
            raise
    try:
        v = v.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise ValueError(f"Tên miền không hợp lệ: {raw}") from exc
    if not (_DOMAIN_RE.match(v) or _PUNY_RE.match(v)):
        raise ValueError(f"Tên miền không hợp lệ: {raw}")
    return v


def is_safe_nt2_subject(subject: str, event_type: str | None = None) -> bool:
    """Enforce NT2 strictly: ONLY app binary name or 2nd-level domain — NO URLs, titles, formulas, control chars."""
    s = (subject or "").strip().lower()
    if not s or len(s) > 120 or _CTL_RE.search(s):
        return False
    if any(tok in s for tok in _BAD_SUBJ_TOKENS):
        return False
    if event_type in ("domain_query", "blocked_domain"):
        if ":" in s or " " in s or s.startswith(_FORMULA_CHARS):
            return False
        labels = s.split(".")
        return 2 <= len(labels) <= 3 and bool(_DOMAIN_SUBJ_RE.match(s))
    if event_type in ("app_start", "app_stop", "blocked_app"):
        if s.startswith(_FORMULA_CHARS) or ":" in s or " - " in s or len(s) > 80:
            return False
        return bool(_APP_SUBJ_RE.match(s))
    if event_type == "override_granted":
        return bool(re.match(r"^(unlock|\+\d{1,4})$", s))
    if s.startswith(("=", "\t", "\r")) or ":" in s:
        return False
    return bool(_APP_SUBJ_RE.match(s))
