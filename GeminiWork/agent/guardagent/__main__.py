"""CLI entry point for GuardAgent (--dev, --pair, --verify-uninstall)."""
from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from pathlib import Path

from passlib.hash import argon2

from .daemon import GuardDaemon
from .settings import AgentSettings


def main() -> int:
    ap = argparse.ArgumentParser(prog="guardagent")
    ap.add_argument("--dev", action="store_true")
    ap.add_argument("--server", default="https://127.0.0.1:8443")
    ap.add_argument("--ca-file", default="")
    ap.add_argument("--pin", default="")
    ap.add_argument("--pair", default="")
    ap.add_argument("--verify-uninstall", default="")
    ap.add_argument("--no-tray-required", action="store_true")
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    state_dir = (
        Path(".agent_state")
        if args.dev
        else Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / "OpenGuardKids"
    )
    cfg = AgentSettings.load(state_dir)
    cfg.mode = "dev" if args.dev else "service"
    if args.server:
        cfg.server_url = args.server
    if args.ca_file:
        cfg.ca_bundle = args.ca_file
    if args.pin:
        cfg.spki_pin = args.pin
    cfg.save()

    daemon = GuardDaemon(cfg, require_tray=not args.no_tray_required)

    if args.verify_uninstall:
        if daemon.uplink.verify_uninstall(args.verify_uninstall):
            return 0
        # Offline fallback against cached Argon2id verifier
        if daemon.uplink.uninstall_verifier and argon2.verify(args.verify_uninstall, daemon.uplink.uninstall_verifier):
            return 0
        return 1

    if args.pair:
        daemon.pair_with_code(args.pair)
        print("Paired successfully! device_id =", daemon.uplink.device_id)
        return 0

    daemon.start()
    print(f"GuardAgent running in {cfg.mode} mode (IPC 127.0.0.1:{cfg.ipc_port}, DNS 127.0.0.1:{cfg.dns_port})")
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        daemon.stop()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
