"""Kiểm tra tools/dns_config.ps1 (F2.3, F2.7): luật tường lửa chặn DNS công cộng KHÔNG được chặn chính DNS
thượng nguồn của OGK.

Vì sao cần: luật chặn của tường lửa Windows áp cho mọi chương trình (kể cả dịch vụ OGK) và luôn thắng luật cho phép.
Nếu DNS gốc của máy trẻ là 8.8.8.8/1.1.1.1 mà vẫn bị chặn, DNS proxy không hỏi tiếp được → máy mất mạng.
Chạy script thật bằng PowerShell ở chế độ chỉ in (-Upstream, -ShowBlockList) với tệp DNS lưu giả — không cần Admin,
không đụng cấu hình mạng của máy.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "dns_config.ps1"
PUBLIC = {"8.8.8.8", "8.8.4.4", "1.1.1.1", "1.0.0.1", "9.9.9.9", "149.112.112.112", "208.67.222.222",
          "208.67.220.220", "94.140.14.14", "94.140.15.15", "2001:4860:4860::8888", "2001:4860:4860::8844",
          "2606:4700:4700::1111", "2606:4700:4700::1001"}

POWERSHELL = shutil.which("powershell") or shutil.which("pwsh")
pytestmark = pytest.mark.skipif(sys.platform != "win32" or not POWERSHELL, reason="cần PowerShell trên Windows")


def _run(flag: str, backup: Path) -> list[str]:
    out = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT), flag,
                          "-BackupFile", str(backup)], capture_output=True, text=True, timeout=60, check=True)
    line = out.stdout.strip().splitlines()[-1]
    return [x for x in line.split(",") if x]


def _backup(tmp_path: Path, adapters: list[dict]) -> Path:
    p = tmp_path / "dns_backup.json"
    p.write_text(json.dumps(adapters), encoding="utf-8")
    return p


def test_router_dns_keeps_full_block_list(tmp_path):
    b = _backup(tmp_path, [{"ifIndex": 5, "name": "Wi-Fi", "v4": ["192.168.1.1"], "v6": []}])
    assert _run("-Upstream", b) == ["192.168.1.1"]
    assert set(_run("-ShowBlockList", b)) == PUBLIC


def test_public_upstream_is_never_blocked(tmp_path):
    b = _backup(tmp_path, [{"ifIndex": 5, "name": "Wi-Fi", "v4": ["8.8.8.8", "8.8.4.4"], "v6": []},
                           {"ifIndex": 7, "name": "Ethernet", "v4": ["127.0.0.1"], "v6": []}])
    up = _run("-Upstream", b)
    assert up == ["8.8.8.8", "8.8.4.4"]                      # bỏ 127.0.0.1, giữ thứ tự, không trùng
    blocked = set(_run("-ShowBlockList", b))
    assert not blocked & set(up)                               # thượng nguồn của OGK không bị chặn
    assert blocked == PUBLIC - set(up)                         # các DNS công cộng khác vẫn bị chặn


def test_no_backup_defaults_to_cloudflare_and_exempts_it(tmp_path):
    missing = tmp_path / "khong_co.json"
    assert _run("-Upstream", missing) == ["1.1.1.1"]
    assert set(_run("-ShowBlockList", missing)) == PUBLIC - {"1.1.1.1"}


def test_script_is_ascii():
    SCRIPT.read_bytes().decode("ascii")  # quy ước dự án: script chỉ ký tự ASCII để tránh lỗi bảng mã


def _run_raw(args: list[str]) -> str:
    out = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT), *args],
                         capture_output=True, text=True, timeout=60, check=True)
    return out.stdout


def test_backup_records_dhcp_flag(tmp_path):
    """-Backup ghi thêm cờ dhcp4 để -Restore trả card về "tự động" thay vì gán cứng DNS router cũ
    (gán cứng thì mang laptop sang mạng khác — Wi-Fi trường, hotspot — sẽ mất DNS). Chỉ đọc cấu hình, không cần Admin."""
    backup = tmp_path / "sub" / "dns_backup.json"
    _run_raw(["-Backup", "-BackupFile", str(backup)])
    items = json.loads(backup.read_text(encoding="utf-8-sig"))
    assert isinstance(items, list)
    for it in items:
        assert isinstance(it["dhcp4"], bool) and "v4" in it and "ifIndex" in it


def test_existing_backup_is_kept_and_script_continues(tmp_path):
    """Đã có bản lưu thì giữ nguyên (không ghi đè DNS gốc bằng 127.0.0.1) và vẫn chạy bước sau trong cùng lệnh
    (trước đây -Backup thoát sớm nên "-Backup -Set" trong một lần gọi bỏ qua -Set)."""
    backup = _backup(tmp_path, [{"ifIndex": 7, "name": "Wi-Fi", "v4": ["192.168.1.1"], "v6": [], "dhcp4": True}])
    before = backup.read_text(encoding="utf-8")
    out = _run_raw(["-Backup", "-ShowBlockList", "-BackupFile", str(backup)])
    assert "giu nguyen" in out
    assert "8.8.8.8" in out.strip().splitlines()[-1]  # -ShowBlockList vẫn chạy sau -Backup
    assert backup.read_text(encoding="utf-8") == before
