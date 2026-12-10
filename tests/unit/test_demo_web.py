"""Kiểm tra công cụ "demo chặn web thật trên một máy" (tools/demo_web.py, demo_web.bat) — phần không cần Admin.

Phần đổi DNS thật cần UAC nên chỉ kiểm: lệnh nâng quyền được dựng đúng (đường dẫn có dấu/khoảng trắng/nháy đơn),
kiểm cổng bận trước khi đổi DNS, dọn thượng nguồn đã lưu, agent nhận --block-port, và các tệp .bat nối đúng nhau
(đang bật demo web thì agent nghe cổng 53; stop_demo trả DNS để máy không mất mạng).
"""
from __future__ import annotations

import base64
import json
import re
import socket
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import demo_web  # noqa: E402


def _inner(cmd: str) -> str:
    enc = re.search(r"-EncodedCommand (\S+)'", cmd).group(1)
    return base64.b64decode(enc).decode("utf-16-le")


def test_elevated_command_quotes_unicode_paths(monkeypatch, tmp_path):
    odd = tmp_path / "HỌC TẬP" / "it's here"
    monkeypatch.setattr(demo_web, "SCRIPT", odd / "dns_config.ps1")
    monkeypatch.setattr(demo_web, "BACKUP", odd / "b.json")
    monkeypatch.setattr(demo_web, "LOG", odd / "l.log")
    cmd = demo_web.elevated_command("-Backup -Set")
    assert "Start-Process powershell -Verb RunAs -Wait -PassThru" in cmd and "exit $p.ExitCode" in cmd
    inner = _inner(cmd)
    assert "'" + str(odd / "dns_config.ps1").replace("'", "''") + "' -Backup -Set -BackupFile" in inner
    assert "it''s here" in inner and "HỌC TẬP" in inner
    assert "exit 1" in inner  # lỗi PowerShell → mã thoát khác 0 → demo_web.bat dừng, không chạy agent


def test_port_check_detects_busy_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    try:
        assert demo_web.port_free(port) is False
    finally:
        s.close()
    assert demo_web.port_free(port) is True


def test_off_forgets_saved_upstream(monkeypatch, tmp_path):
    monkeypatch.setattr(demo_web, "DATA", tmp_path)
    monkeypatch.setattr(demo_web, "UPSTREAM", tmp_path / "demo_web_upstream.txt")
    (tmp_path / "demo_web_upstream.txt").write_text("192.168.1.1", encoding="ascii")
    (tmp_path / "agent_config.json").write_text(json.dumps({"server_url": "https://x.test", "upstream_dns": ["192.168.1.1"]}),
                                                encoding="utf-8")
    demo_web.forget_upstream()
    cfg = json.loads((tmp_path / "agent_config.json").read_text(encoding="utf-8"))
    assert "upstream_dns" not in cfg and cfg["server_url"] == "https://x.test"
    assert not (tmp_path / "demo_web_upstream.txt").exists()


def test_agent_accepts_block_port(tmp_path):
    sys.path.insert(0, str(ROOT / "agent"))
    from ogk_agent.__main__ import build_config
    pin = tmp_path / "pin.txt"
    pin.write_text("a" * 64, encoding="ascii")
    plat = types.SimpleNamespace(name="dev", dns_port=5353, block_port=8081, data_dir=tmp_path)
    args = types.SimpleNamespace(dns_port=53, block_port=80, server=None, pin_file=str(pin), ca_file=None,
                                 upstream="192.168.1.1", http_proxy=False)
    cfg = build_config(args, plat)
    assert (cfg.dns_port, cfg.block_port, cfg.upstream_dns) == (53, 80, ["192.168.1.1"])
    args.block_port = args.dns_port = None
    cfg = build_config(args, plat)
    assert (cfg.dns_port, cfg.block_port) == (5353, 8081)


def test_bat_wiring():
    agent = (ROOT / "run_agent_dev.bat").read_text(encoding="ascii")
    assert "dns_backup_demo.json" in agent and "--dns-port 53 --block-port 80 --upstream" in agent
    assert "%OGK_AGENT_EXTRA% %*" in agent
    assert "demo_web.py off" in (ROOT / "stop_demo.bat").read_text(encoding="ascii")
    bat = (ROOT / "demo_web.bat").read_text(encoding="ascii")
    lines = bat.splitlines()
    on = "\n".join(lines[lines.index(":on"):lines.index(":off")])   # nhãn :on … :off
    off = "\n".join(lines[lines.index(":off"):])
    assert "demo_web.py on" in on and "run_demo.bat" in on and "if errorlevel 1" in on
    assert "demo_web.py off" in off and "stop_demo.py" in off
    assert 'choice /C BT' in bat  # không tham số: hỏi Bật/Tắt
    for gone in ("demo_web_on.bat", "demo_web_off.bat", "trust_lab_ca.bat", "untrust_lab_ca.bat"):
        assert not (ROOT / gone).exists()  # gọn thư mục gốc
    assert (ROOT / "tools" / "trust_lab_ca.bat").exists() and (ROOT / "tools" / "untrust_lab_ca.bat").exists()
    assert '"..\\certs\\ca.crt"' in (ROOT / "tools" / "trust_lab_ca.bat").read_text(encoding="ascii")
