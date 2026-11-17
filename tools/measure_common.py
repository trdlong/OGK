"""Hàm dùng chung cho các công cụ đo M4: thống kê và ghi CSV/bảng tóm tắt."""
from __future__ import annotations

import csv
import platform
import statistics
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "tests" / "results" / "m4"


def percentile(values: list[float], p: float) -> float:
    """Phân vị theo phương pháp nội suy tuyến tính (giống numpy mặc định)."""
    xs = sorted(values)
    if not xs:
        return float("nan")
    k = (len(xs) - 1) * p / 100
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def summarize(values: list[float]) -> dict:
    return {"n": len(values), "mean": statistics.fmean(values) if values else float("nan"),
            "p50": percentile(values, 50), "p95": percentile(values, 95),
            "min": min(values) if values else float("nan"), "max": max(values) if values else float("nan")}


def write_csv(name: str, rows: list[dict]) -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / name
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return path


def environment() -> str:
    """Mô tả điều kiện đo (ghi kèm mọi bảng kết quả)."""
    try:
        import psutil
        ram = f"{psutil.virtual_memory().total / 2**30:.1f} GiB RAM, {psutil.cpu_count(logical=True)} luồng CPU"
    except Exception:
        ram = ""
    return (f"{time.strftime('%Y-%m-%d %H:%M')} · {platform.platform()} · {platform.processor()} · {ram} · "
            f"Python {platform.python_version()} · chế độ dev (không phải service)")


def write_summary(name: str, title: str, table: list[dict], notes: str = "") -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / name
    cols = list(table[0].keys())
    lines = [f"# {title}", "", f"Điều kiện đo: {environment()}", ""]
    if notes:
        lines += [notes, ""]
    lines.append("| " + " | ".join(cols) + " |")
    lines.append("|" + "---|" * len(cols))
    for row in table:
        lines.append("| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in row.values()) + " |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return path
