"""Tự kiểm tra giao diện bằng ảnh chụp (mục 8.4) — CÔNG CỤ PHÁT TRIỂN, không nằm trong sản phẩm.

- Khởi động OGK-Server trong tiến trình với DB tạm + dữ liệu mẫu (không đụng DB thật).
- Dùng Playwright điều khiển Microsoft Edge có sẵn (channel="msedge"), bỏ qua lỗi chứng chỉ tự ký.
- Đi qua mọi màn hình phụ huynh (mục 8.2) và trang của trẻ (8.3) ở 3 bề rộng 360/768/1280, sáng và tối,
  chụp toàn trang vào docs/screenshots/<màn hình>_<bề rộng>[_dark].png.
- Chụp thêm trạng thái rỗng, đang tải, lỗi, hộp thoại xác nhận.
- Thu lỗi console và MỌI yêu cầu mạng; báo lỗi nếu có yêu cầu ra ngoài máy chủ OGK (kiểm chứng C3).
  Kết quả ghi vào docs/screenshots/_report.json.

Chạy: .venv\\Scripts\\python tools\\screenshot_ui.py [--widths 360,768,1280] [--no-dark]
Cần: pip install -r requirements-dev.txt (playwright) — KHÔNG cần tải trình duyệt vì dùng Edge của Windows.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
import secrets
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs" / "screenshots"

PARENT_PAGES = [
    ("overview", "/"), ("children", "/children"), ("time", "/time"), ("apps", "/apps"), ("web", "/web"),
    ("requests", "/requests"), ("reports", "/reports"), ("tasks", "/tasks"), ("audit", "/audit"),
    ("settings", "/settings"),
]
CHILD_PAGES = [("child_today", "today"), ("child_rules", "rules"), ("child_tasks", "tasks"), ("child_privacy", "privacy")]


def start_server(tmp: Path):
    import uvicorn

    os.environ.setdefault("OGK_DATA_KEY", base64.b64encode(secrets.token_bytes(32)).decode())
    from server.app.config import Settings
    from server.app.main import create_app

    s = Settings(data_key=base64.b64decode(os.environ["OGK_DATA_KEY"]))
    s.db_path = tmp / "ui.db"
    s.instance_dir = tmp
    s.rate_limit_auth_per_min = 10000
    s.rate_limit_global_per_min = 100000
    app = create_app(s)
    from server.app.db import new_session
    from server.seed import seed
    with new_session() as db:
        seed(db, app.state.ctx.signer)
    port = 18443
    cfg = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning",
                         ssl_certfile=str(ROOT / "certs" / "server.crt"), ssl_keyfile=str(ROOT / "certs" / "server.key"))
    server = uvicorn.Server(cfg)
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    return server, f"https://localhost:{port}"


def child_code() -> str:
    """Tạo mã đăng nhập child-view trực tiếp trong DB tạm (thay cho Tray)."""
    from server.app.db import new_session
    from server.app.models import Child, ChildLoginCode
    from server.app.models.core import utcnow
    from server.app.security.crypto import sha256_hex
    code = secrets.token_urlsafe(24)
    with new_session() as db:
        child = db.query(Child).order_by(Child.id).first()
        db.add(ChildLoginCode(code_hash=sha256_hex(code), child_id=child.id,
                              expires_at=utcnow() + dt.timedelta(minutes=2)))
        db.commit()
    return code


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--widths", default="360,768,1280")
    ap.add_argument("--no-dark", action="store_true")
    args = ap.parse_args()
    widths = [int(w) for w in args.widths.split(",")]
    from playwright.sync_api import sync_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="ogk_ui_"))
    server, base = start_server(tmp)
    origin = urlparse(base).netloc
    report = {"console_errors": [], "external_requests": [], "shots": [], "horizontal_overflow": []}
    state = {"injecting": False}

    def attach(page, label):
        def on_console(m):
            # Lỗi 500 do công cụ CỐ Ý giả lập để chụp trạng thái lỗi thì không tính
            if m.type == "error" and not (state.get("injecting") and "500" in m.text):
                report["console_errors"].append(f"{label}: {m.text}")
        page.on("console", on_console)
        page.on("pageerror", lambda e: report["console_errors"].append(f"{label}: {e}"))

        def on_req(req):
            host = urlparse(req.url).netloc
            if req.url.startswith(("data:", "blob:")):
                return
            if host != origin:
                report["external_requests"].append(f"{label}: {req.url}")
        page.on("request", on_req)

    def shot(page, name, width, dark, full_page=True):
        # Đưa con trỏ chuột về (0, 0) để không vô tình kích hoạt tooltip nổi che biểu đồ (VD: reports_1280)
        page.mouse.move(0, 0)
        if full_page:
            # Ảnh toàn trang: cho thanh điều hướng dưới và thanh Lưu "đứng yên" ở cuối trang, tránh bị vẽ chồng giữa ảnh.
            page.add_style_tag(content=".bottomnav,.savebar{position:static!important}")
        page.wait_for_timeout(350)
        fname = f"{name}_{width}{'_dark' if dark else ''}.png"
        page.screenshot(path=str(OUT / fname), full_page=full_page)
        overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        if overflow > 1:
            report["horizontal_overflow"].append(f"{fname}: {overflow}px")
        report["shots"].append(fname)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        for dark in ([False] if args.no_dark else [False, True]):
            for width in widths:
                ctx = browser.new_context(viewport={"width": width, "height": 800}, ignore_https_errors=True,
                                          color_scheme="dark" if dark else "light", locale="vi-VN",
                                          device_scale_factor=1)
                page = ctx.new_page()
                attach(page, f"{width}{'d' if dark else ''}")
                page.goto(base + "/#/")
                page.wait_for_selector("#email")
                if width == 360 and not dark:
                    shot(page, "login", width, dark)
                page.fill("#email", "demo@ogk.lab")
                page.fill("#password", "OgkDemo@2026")
                page.click("button[type=submit]")
                page.wait_for_selector(".child-card")
                for name, path in PARENT_PAGES:
                    page.goto(base + "/#" + path)
                    page.wait_for_load_state("networkidle")
                    page.wait_for_timeout(500)
                    shot(page, name, width, dark)
                if not dark:
                    # Hộp thoại xác nhận và các trạng thái đặc biệt
                    page.goto(base + "/#/children")
                    page.wait_for_selector("text=Tạo mã ghép đôi")
                    page.click("text=Tạo mã ghép đôi >> nth=0")
                    page.wait_for_selector(".modal")
                    shot(page, "dialog_pairing_consent", width, dark, full_page=False)
                    page.check(".modal input[type=checkbox]")
                    page.fill("#pair-pw", "OgkDemo@2026")
                    page.click(".modal button[type=submit]")
                    page.wait_for_selector(".pair-code")
                    shot(page, "dialog_pairing_code", width, dark, full_page=False)
                    page.keyboard.press("Escape")
                    page.click("button[aria-label^='Xóa hồ sơ'] >> nth=0")
                    page.wait_for_selector(".modal")
                    shot(page, "dialog_delete_child", width, dark, full_page=False)
                    page.keyboard.press("Escape")
                    page.goto(base + "/#/settings")
                    page.click("text=Xóa toàn bộ dữ liệu của con tôi")
                    page.wait_for_selector(".modal")
                    shot(page, "dialog_wipe_confirm", width, dark, full_page=False)
                    page.keyboard.press("Escape")
                    page.goto(base + "/#/requests")
                    page.wait_for_selector("text=Đồng ý")
                    page.click(".list button:has-text('Đồng ý') >> nth=0")
                    page.wait_for_selector(".modal")
                    shot(page, "dialog_request_decision", width, dark, full_page=False)
                    page.keyboard.press("Escape")
                    # Đang tải: làm chậm API báo cáo
                    page.route("**/report?days=7", lambda r: (time.sleep(2.5), r.continue_()))
                    page.goto(base + "/#/audit")
                    page.goto(base + "/#/reports")
                    page.wait_for_timeout(400)
                    page.screenshot(path=str(OUT / f"state_loading_{width}.png"), full_page=True)
                    report["shots"].append(f"state_loading_{width}.png")
                    page.unroute("**/report?days=7")
                    # Lỗi: chặn API báo cáo
                    state["injecting"] = True
                    page.route("**/report?days=7", lambda r: r.fulfill(status=500, body='{"detail":"Máy chủ đang bảo trì"}',
                                                                       content_type="application/json"))
                    page.goto(base + "/#/audit")
                    page.goto(base + "/#/reports")
                    page.wait_for_selector("text=Chưa tải được dữ liệu")
                    shot(page, "state_error", width, dark)
                    page.unroute("**/report?days=7")
                    state["injecting"] = False
                ctx.close()

                # Trang của trẻ
                kctx = browser.new_context(viewport={"width": width, "height": 800}, ignore_https_errors=True,
                                           color_scheme="dark" if dark else "light", locale="vi-VN")
                kpage = kctx.new_page()
                attach(kpage, f"kid{width}{'d' if dark else ''}")
                kpage.goto(f"{base}/#/child/login?next=today&code={child_code()}")
                kpage.wait_for_selector(".kid-nav")
                for name, sub in CHILD_PAGES:
                    kpage.goto(f"{base}/#/child/{sub}")
                    kpage.wait_for_load_state("networkidle")
                    kpage.wait_for_timeout(400)
                    shot(kpage, name, width, dark)
                kctx.close()

            # Trạng thái rỗng: tài khoản mới chưa có trẻ
            if not dark:
                ectx = browser.new_context(viewport={"width": 360, "height": 800}, ignore_https_errors=True, locale="vi-VN")
                ep = ectx.new_page()
                attach(ep, "empty")
                ep.goto(base + "/#/")
                ep.click("text=Tạo tài khoản")
                ep.fill("#email", f"moi{secrets.token_hex(3)}@example.com")
                ep.fill("#password", "MatKhauMoi@2026")
                shot(ep, "register_strength", 360, False)
                ep.click("button[type=submit]")
                ep.wait_for_selector("text=Chưa có hồ sơ trẻ nào")
                shot(ep, "state_empty_overview", 360, False)
                ep.goto(base + "/#/reports")
                ep.wait_for_timeout(500)
                shot(ep, "state_empty_reports", 360, False)
                ectx.close()
        browser.close()
    server.should_exit = True
    (OUT / "_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Đã chụp {len(report['shots'])} ảnh vào {OUT}")
    print(f"Lỗi console: {len(report['console_errors'])} | Yêu cầu ra ngoài: {len(report['external_requests'])} | "
          f"Cuộn ngang: {len(report['horizontal_overflow'])}")
    for k in ("console_errors", "external_requests", "horizontal_overflow"):
        for line in report[k][:20]:
            print(f"  [{k}] {line}")
    return 1 if report["external_requests"] or report["console_errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
