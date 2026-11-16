"""Nạp bảng phân loại tên miền `server/data/categories.csv` (F2.4).

Sáu nhóm: education (giáo dục), entertainment (giải trí phù hợp lứa tuổi), social (mạng xã hội),
games (trò chơi), inappropriate (không phù hợp lứa tuổi), uncategorized (chưa phân loại — mặc định
cho mọi miền không có trong bảng).

Nhóm "inappropriate" trong bảng chỉ dùng tên miền trung tính dành riêng cho thử nghiệm
(`*.example`, `*.test`, `*.invalid`) theo ràng buộc 1.3 của đề.
"""
from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path

CATEGORIES = ("education", "entertainment", "social", "games", "inappropriate", "uncategorized")

CATEGORY_LABELS_VI = {
    "education": "Giáo dục",
    "entertainment": "Giải trí phù hợp lứa tuổi",
    "social": "Mạng xã hội",
    "games": "Trò chơi",
    "inappropriate": "Không phù hợp lứa tuổi",
    "uncategorized": "Chưa phân loại",
}

CSV_PATH = Path(__file__).resolve().parents[2] / "data" / "categories.csv"


@lru_cache(maxsize=1)
def load_categories(path: Path = CSV_PATH) -> dict[str, str]:
    """Trả về dict tên_miền → nhóm. Bỏ qua dòng trống/dòng chú thích."""
    result: dict[str, str] = {}
    if not path.exists():
        return result
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            domain = (row.get("domain") or "").strip().lower().rstrip(".")
            cat = (row.get("category") or "").strip()
            if domain and not domain.startswith("#") and cat in CATEGORIES:
                result[domain] = cat
    return result
