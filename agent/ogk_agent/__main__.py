"""Điểm vào OGK-Agent.

    python -m ogk_agent --console [--server URL] [--pin-file certs\\server_pin.txt] [--data-dir .devdata]
        Chạy chế độ dev trong cửa sổ console (không cần Admin). Nếu chưa ghép đôi sẽ hỏi mã.
    python -m ogk_agent pair <MÃ> [...]
        Ghép đôi rồi thoát (script cài service dùng lệnh này).
    python -m ogk_agent uninstall [--data-dir ...]
        Gỡ hợp pháp (F4.5): hỏi mật khẩu phụ huynh, xác minh với server (hoặc bản băm cục bộ khi
        ngoại tuyến), ghi sự kiện gỡ, thu hồi token. Mã thoát 0 = được phép gỡ.
    python -m ogk_agent --service
        Do Windows SCM gọi (xem service.py).
"""
from __future__ import annotations

import argparse
import getpass
import logging
import logging.handlers
import sys
from pathlib import Path


def _setup_logging(data_dir: Path) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(sys.stdout),
                                  logging.handlers.RotatingFileHandler(data_dir / "agent.log", maxBytes=1_000_000, backupCount=3,
                                                           encoding="utf-8")])


def build_config(args, platform):
    from .config import AgentConfig

    cfg = AgentConfig.load(platform.data_dir)
    cfg.mode = platform.name
    cfg.dns_port = platform.dns_port if args.dns_port is None else args.dns_port
    cfg.block_port = platform.block_port if getattr(args, "block_port", None) is None else args.block_port
    if args.server:
        cfg.server_url = args.server.rstrip("/")
    if args.pin_file:
        cfg.pin_sha256 = Path(args.pin_file).read_text(encoding="ascii").strip()
    if args.ca_file:
        cfg.ca_file = str(Path(args.ca_file).resolve())
    if args.upstream:
        cfg.upstream_dns = args.upstream.split(",")
    if getattr(args, "http_proxy", False):
        cfg.enable_http_proxy = True
    if not cfg.pin_sha256:
        raise SystemExit("Chưa cấu hình pin chứng chỉ máy chủ. Dùng --pin-file certs\\server_pin.txt")
    cfg.save()
    return cfg


def make_platform(args):
    if args.service:
        from .platform.windows_impl import WindowsServicePlatform
        return WindowsServicePlatform()
    from .platform.dev_impl import DevPlatform
    return DevPlatform(Path(args.data_dir), launch_tray_enabled=not args.no_tray_launch)


def cmd_uninstall(runtime) -> int:
    """F4.5: xác minh mật khẩu phụ huynh rồi mới cho gỡ."""
    from argon2 import PasswordHasher
    from argon2.exceptions import VerifyMismatchError

    from .sync.api_client import ApiError, OfflineError

    print("GỠ CÀI ĐẶT OGK — cần mật khẩu của bố/mẹ.")
    pw = getpass.getpass("Mật khẩu phụ huynh: ")
    if not runtime.paired:
        print("Máy chưa ghép đôi — cho phép gỡ.")
        return 0
    try:
        runtime.api.uninstall(pw)
        print("Máy chủ đã xác nhận. Đã ghi sự kiện gỡ cài đặt và thu hồi token thiết bị.")
    except ApiError as exc:
        print(f"Không được phép gỡ: {exc.detail}")
        return 2
    except OfflineError:
        verifier = runtime.store.get("uninstall_verifier")
        try:
            PasswordHasher().verify(verifier, pw)
        except (VerifyMismatchError, Exception):
            print("Mật khẩu không đúng (đang ngoại tuyến, đối chiếu bản băm cục bộ).")
            return 2
        runtime.add_incident({"type": "uninstall", "offline": True})
        print("Ngoại tuyến: mật khẩu đúng theo bản băm cục bộ. Sự kiện gỡ sẽ được báo khi có mạng (nếu còn).")
    runtime.api.forget_tokens()
    runtime.store.set("uninstalled", True)
    return 0


def _console_pair(runtime, code: str | None, device_name: str) -> None:
    """Hỏi mã ghép đôi trong cửa sổ console cho đến khi ghép xong (hoặc Tray đã ghép giúp)."""
    import time
    time.sleep(1.5)
    while not runtime.paired:
        if not code:
            print("\nMáy chưa ghép đôi. Bố/mẹ tạo mã trên dashboard (Trẻ và thiết bị → Tạo mã ghép đôi).")
            try:
                code = input("Nhập mã ghép đôi 8 ký tự (hoặc nhập trên cửa sổ OGK của Tray): ").strip()
            except EOFError:
                return
        if runtime.paired:
            return
        try:
            runtime.pair(code, device_name)
            print("Ghép đôi thành công! OGK bắt đầu áp dụng luật của bố mẹ.")
        except Exception as exc:
            print(f"Không ghép đôi được: {getattr(exc, 'detail', exc)}")
        code = None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ogk_agent", description="OGK-Agent")
    ap.add_argument("command", nargs="?", choices=["run", "pair", "uninstall", "status"], default="run")
    ap.add_argument("code", nargs="?")
    ap.add_argument("--console", action="store_true", help="chạy chế độ dev (mặc định)")
    ap.add_argument("--service", action="store_true", help="dùng nền tảng service (ProgramData, cổng 53)")
    ap.add_argument("--server")
    ap.add_argument("--pin-file")
    ap.add_argument("--ca-file")
    ap.add_argument("--data-dir", default=".devdata")
    ap.add_argument("--dns-port", type=int)
    ap.add_argument("--block-port", type=int, help="cổng trang giải thích (dev mặc định 8081; demo_web.bat dùng 80)")
    ap.add_argument("--upstream", help="DNS thượng nguồn, phân tách bằng dấu phẩy")
    ap.add_argument("--no-tray-launch", action="store_true")
    ap.add_argument("--http-proxy", action="store_true", help="bật proxy HTTP tùy chọn 127.0.0.1:8899 (F2.8)")
    ap.add_argument("--device-name", default="Máy tính của con")
    args = ap.parse_args(argv)

    platform = make_platform(args)
    _setup_logging(platform.data_dir)
    cfg = build_config(args, platform)

    from .runtime import AgentRuntime
    runtime = AgentRuntime(cfg, platform)

    if args.command == "uninstall":
        return cmd_uninstall(runtime)
    if args.command == "status":
        print(runtime.status_dict())
        return 0
    if args.command == "pair":
        try:
            runtime.pair(args.code or input("Nhập mã ghép đôi 8 ký tự: ").strip(), args.device_name)
            print("Ghép đôi thành công!")
            return 0
        except Exception as exc:
            print(f"Không ghép đôi được: {getattr(exc, 'detail', exc)}")
            return 2
    if not runtime.paired:
        # Chưa ghép đôi: agent vẫn chạy (để Tray hiện cửa sổ nhập mã); đồng thời cho nhập mã ở console.
        import threading
        threading.Thread(target=_console_pair, args=(runtime, args.code, args.device_name), daemon=True).start()
    import os
    (platform.data_dir / "agent.pid").write_text(str(os.getpid()))  # cho stop_demo.bat
    return runtime.run()


if __name__ == "__main__":
    sys.exit(main())
