"""Đếm số unit test và kịch bản tích hợp đã chạy từ tests/results/junit.xml (mục 10, nghiệm thu)."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    path = ROOT / "tests" / "results" / "junit.xml"
    if not path.exists():
        print("Chua co junit.xml")
        return
    unit = integ = failed = 0
    for case in ET.parse(path).getroot().iter("testcase"):
        cls = case.get("classname", "")
        bad = case.find("failure") is not None or case.find("error") is not None
        failed += bad
        if ".integration." in cls or cls.startswith("tests.integration"):
            integ += 1
        else:
            unit += 1
    summary = f"Unit test: {unit} | Kich ban tich hop: {integ} | That bai: {failed}"
    print(summary)
    (ROOT / "tests" / "results" / "summary.txt").write_text(summary + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
