"""Entry point for visible Tray companion UI (`python -m guardagent.tray_ui --dev`)."""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from .companion import TrayCompanion


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", action="store_true")
    ap.add_argument("--ipc-port", type=int, default=47931)
    args = ap.parse_args()
    state_dir = (
        Path(".agent_state")
        if args.dev
        else Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / "OpenGuardKids"
    )
    TrayCompanion(state_dir, args.ipc_port).run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
