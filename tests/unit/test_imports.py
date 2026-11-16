"""Mọi module Python của agent, server và công cụ đều import/biên dịch được (bắt lỗi cú pháp sớm)."""
from __future__ import annotations

import importlib
import pkgutil
import py_compile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_all_agent_and_server_modules_import():
    import ogk_agent
    import server.app
    failed = []
    for pkg in (ogk_agent, server.app):
        for mod in pkgutil.walk_packages(pkg.__path__, pkg.__name__ + "."):
            try:
                importlib.import_module(mod.name)
            except Exception as exc:  # noqa: BLE001
                failed.append(f"{mod.name}: {exc!r}")
    assert failed == []


def test_entry_points_and_tools_compile():
    files = [ROOT / "agent/ogk_agent/__main__.py", ROOT / "agent/ogk_agent/tray/__main__.py",
             ROOT / "server/seed.py", ROOT / "server/migrate.py", *sorted((ROOT / "tools").glob("*.py"))]
    for f in files:
        py_compile.compile(str(f), doraise=True)
