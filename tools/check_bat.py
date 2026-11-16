"""Chuẩn hóa và kiểm tra mọi tệp .bat (mục 9): chỉ ký tự ASCII, xuống dòng CRLF.

Chạy: python tools/check_bat.py [--fix]
- Không có --fix: chỉ báo lỗi (dùng trong test và nghiệm thu).
- Có --fix: đổi LF → CRLF. Ký tự không phải ASCII không tự sửa được, phải sửa tay.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def bat_files() -> list[Path]:
    return sorted(p for p in ROOT.rglob("*.bat") if ".venv" not in p.parts and "node_modules" not in p.parts
                  and ".tools" not in p.parts)


def check(path: Path, fix: bool = False) -> list[str]:
    data = path.read_bytes()
    problems = []
    try:
        data.decode("ascii")
    except UnicodeDecodeError as exc:
        problems.append(f"{path.name}: có ký tự không phải ASCII ở byte {exc.start}")
    normalized = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    if normalized != data:
        if fix:
            path.write_bytes(normalized)
        else:
            problems.append(f"{path.name}: xuống dòng không phải CRLF")
    return problems


if __name__ == "__main__":
    fix = "--fix" in sys.argv
    all_problems = [p for f in bat_files() for p in check(f, fix)]
    for p in all_problems:
        print("LOI:", p)
    print(f"Da kiem tra {len(bat_files())} tep .bat, {len(all_problems)} loi.")
    sys.exit(1 if all_problems else 0)
