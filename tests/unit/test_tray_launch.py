"""Dịch vụ mở lại Tray bằng đúng pythonw.exe (F5.9, NT1).

Lỗi thật phát hiện khi đo trên máy ảo 23/12/2026: dịch vụ chạy bằng `.venv\\pythonservice.exe`, bản cũ tìm pythonw.exe
ngay cạnh nó, không thấy nên gọi nhầm pythonservice.exe -> con tắt biểu tượng thì Tray không hiện lại.
"""
from pathlib import Path

import pytest

from ogk_agent.platform.windows_impl import tray_python


def _touch(p: Path) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"")
    return p


def test_service_layout_uses_pythonw_from_scripts(tmp_path):
    service = _touch(tmp_path / ".venv" / "pythonservice.exe")
    pythonw = _touch(tmp_path / ".venv" / "Scripts" / "pythonw.exe")
    assert tray_python(tmp_path / "agent", service) == pythonw


def test_falls_back_to_pythonw_next_to_python(tmp_path):
    python = _touch(tmp_path / "Python" / "python.exe")
    pythonw = _touch(tmp_path / "Python" / "pythonw.exe")
    assert tray_python(tmp_path / "noi_khac" / "agent", python) == pythonw


def test_never_starts_the_service_program_as_tray(tmp_path):
    with pytest.raises(FileNotFoundError):
        tray_python(tmp_path / "agent", _touch(tmp_path / ".venv" / "pythonservice.exe"))
