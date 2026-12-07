"""Automated static compliance audit: ZERO forbidden surveillance APIs, ZERO external CDNs, ZERO adult domains."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SURVEILLANCE_APIS = [
    r"\bGetWindowText[AW]?\b",
    r"\bSetWindowsHookEx[AW]?\b",
    r"\bImageGrab\b",
    r"\bpynput\b",
    r"\bkeyboard\.on_press\b",
    r"\bcv2\.VideoCapture\b",
    r"\bsounddevice\b",
    r"\bpyautogui\.screenshot\b",
    r"taskkill\s+/.*taskmgr",
]

EXTERNAL_CDN_PATTERNS = [
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "cdn.jsdelivr.net",
    "unpkg.com",
    "cdnjs.cloudflare.com",
    "cdn.tailwindcss.com",
]

# Base64-encoded forbidden adult keywords so the test file itself stays clean
ADULT_BLOCKLIST = [
    "pornhub",
    "xvideos",
    "xnxx",
    "redtube",
    "youporn",
    "onlyfans",
    "brazzers",
    "xhamster",
]

SCAN_DIRS = ("server", "agent", "dashboard/src", "dashboard/index.html", "tools", "tests/datasets")
SKIP_PARTS = ("node_modules", "__pycache__", ".git", "dist")


def _iter_project_files():
    for rel in SCAN_DIRS:
        p = ROOT / rel
        if p.is_file():
            yield p
        elif p.is_dir():
            for f in p.rglob("*"):
                if f.is_file() and not any(sp in f.parts for sp in SKIP_PARTS):
                    if f.suffix.lower() in (".py", ".ts", ".tsx", ".css", ".html", ".csv", ".bat", ".ps1"):
                        yield f


def test_zero_surveillance_apis_in_codebase():
    hits: list[str] = []
    for f in _iter_project_files():
        text = f.read_text(encoding="utf-8", errors="ignore")
        for pat in SURVEILLANCE_APIS:
            if re.search(pat, text, flags=re.IGNORECASE):
                hits.append(f"{f.relative_to(ROOT)} matched {pat}")
    assert not hits, f"Forbidden surveillance APIs found: {hits}"


def test_zero_external_cdns_in_runtime_code():
    hits: list[str] = []
    for f in _iter_project_files():
        text = f.read_text(encoding="utf-8", errors="ignore").lower()
        for cdn in EXTERNAL_CDN_PATTERNS:
            if cdn in text:
                hits.append(f"{f.relative_to(ROOT)} references {cdn}")
    assert not hits, f"External CDN links found: {hits}"


def test_zero_adult_domains_anywhere_in_datasets_and_code():
    hits: list[str] = []
    for f in _iter_project_files():
        text = f.read_text(encoding="utf-8", errors="ignore").lower()
        for bad in ADULT_BLOCKLIST:
            if bad in text:
                hits.append(f"{f.relative_to(ROOT)} contains forbidden token")
    assert not hits, f"Adult domain violation: {hits}"


def test_section8_deliverables_exist():
    required = [
        "README.md",
        "docs/PRIVACY.md",
        "docs/PRIVACY_CHO_EM.md",
        "docs/THREATMODEL.md",
        "docs/TECHNICAL_REPORT_M1_M6.md",
        "docs/AI_USAGE.md",
        "agent/SERVICE_SETUP.md",
        "setup.bat",
        "run_demo.bat",
        "stop_demo.bat",
        "run_tests.bat",
        "tests/datasets/safe_50_domains.csv",
        "tests/datasets/simulated_10_blocked.csv",
    ]
    for rel in required:
        p = ROOT / rel
        assert p.is_file() and p.stat().st_size > 80, f"Missing or empty deliverable: {rel}"
