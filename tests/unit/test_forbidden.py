"""Rà danh mục cấm tự động (mục 1.1, mục 14 bước 4): không có API đọc tiêu đề cửa sổ, hook bàn phím,
chụp màn hình, clipboard, vô hiệu Task Manager; dashboard không tải tài nguyên ngoài; không commit bí mật; tools/ cũng được soát (trừ công cụ chụp ảnh tài liệu đã khai báo)."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FORBIDDEN_AGENT = re.compile(
    r"GetWindowText|SetWindowsHookEx|WH_KEYBOARD|pynput|keyboard\.on_|ImageGrab|PrintWindow|BitBlt|"
    r"GetClipboardData|OpenClipboard|pyperclip|DisableTaskMgr|DisableLockWorkstation|SW_HIDE|"
    r"CREATE_NO_WINDOW.*service|HideProcess", re.I)


def _files(base: str, exts: tuple[str, ...]):
    for p in (ROOT / base).rglob("*"):
        if p.suffix in exts and "node_modules" not in p.parts and "__pycache__" not in p.parts:
            yield p


def test_agent_and_server_have_no_surveillance_apis():
    hits = []
    for p in list(_files("agent", (".py",))) + list(_files("server", (".py",))):
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if FORBIDDEN_AGENT.search(line) and not line.lstrip().startswith("#"):
                hits.append(f"{p.relative_to(ROOT)}:{i}: {line.strip()}")
    assert hits == []


# Công cụ phát triển được phép dùng API trong danh sách trên, kèm lý do. Không nằm trong sản phẩm, agent/server
# không import. screenshot_tray.py chỉ chụp vùng cửa sổ MẪU của chính OGK (dữ liệu giả) để làm ảnh tài liệu mục 8.4.
TOOLS_ALLOWED = {"tools/screenshot_tray.py": {"ImageGrab"}}


def test_tools_have_no_surveillance_apis_except_documented_dev_tool():
    # tools/ chứa trình dựng tài liệu có NHẮC tên các API này trong văn bản → soát mã thật bằng AST
    # (tên được import, gọi hoặc truy cập thuộc tính), không soát chuỗi.
    import ast
    hits = []
    for p in _files("tools", (".py",)):
        rel = p.relative_to(ROOT).as_posix()
        allowed = TOOLS_ALLOWED.get(rel, set())
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            names = []
            if isinstance(node, ast.Name):
                names = [node.id]
            elif isinstance(node, ast.Attribute):
                names = [node.attr]
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in node.names] + ([node.module] if getattr(node, "module", None) else [])
            for n in names:
                m = FORBIDDEN_AGENT.search(n)
                if m and m.group(0) not in allowed:
                    hits.append(f"{rel}:{getattr(node, 'lineno', '?')}: {n}")
    assert hits == []
    # Sản phẩm không được dùng tới công cụ chụp ảnh tài liệu.
    for p in list(_files("agent", (".py",))) + list(_files("server", (".py",))):
        assert "screenshot_tray" not in p.read_text(encoding="utf-8"), p


def test_dashboard_has_no_external_resources():
    pattern = re.compile(r"""(?:src|href)\s*=\s*["']https?://|@import\s+url\(\s*["']?https?://|fonts\.googleapis|cdn\.""", re.I)
    hits = []
    for p in list(_files("dashboard/src", (".ts", ".tsx", ".css"))) + [ROOT / "dashboard/index.html"]:
        if pattern.search(p.read_text(encoding="utf-8")):
            hits.append(str(p.relative_to(ROOT)))
    dist = ROOT / "dashboard/dist"
    for p in [dist / "index.html", *dist.glob("assets/*.css")]:
        if p.exists() and re.search(r"url\(\s*[\"']?https?://|<script[^>]+src=[\"']https?://", p.read_text(encoding="utf-8")):
            hits.append(str(p.relative_to(ROOT)))
    assert hits == []


def test_no_secrets_committed():
    try:
        files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        return  # không phải bản git (ví dụ bản nén nộp bài)
    bad = [f for f in files if re.search(r"(^|/)\.env$|\.key$|\.pem$|\.db$|server_pin\.txt$|token\.bin$", f)]
    assert bad == []
