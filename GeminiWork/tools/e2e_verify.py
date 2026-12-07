"""End-to-end live HTTPS + Microsoft Edge Playwright UI & Compliance verifier for OpenGuard Kids Studio v3."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(ROOT / "server"))

from generate_tls import generate_certs  # noqa: E402
from init_env import ensure_env  # noqa: E402
from wait_ready import wait_for_health  # noqa: E402


def _assert_no_overflow(page, label: str) -> None:
    metrics = page.evaluate(
        "() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth })"
    )
    if metrics["sw"] > metrics["cw"] + 2:
        raise AssertionError(
            f"[{label}] Horizontal overflow detected: scrollWidth={metrics['sw']} > clientWidth={metrics['cw']}"
        )


def run_e2e() -> None:
    ensure_env(force=False)
    generate_certs(force=False)

    port = 8447
    base_url = f"https://127.0.0.1:{port}"

    with tempfile.TemporaryDirectory(prefix="ogk_e2e_") as tmp:
        tmp_dir = Path(tmp)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "server")
        env["OGK_HOST"] = "127.0.0.1"
        env["OGK_PORT"] = str(port)
        env["OGK_STORAGE_DIR"] = str(tmp_dir)
        env["OGK_DB_FILE"] = str(tmp_dir / "e2e.db")
        env["OGK_TLS_CERT"] = str(ROOT / "certs" / "server.crt")
        env["OGK_TLS_KEY"] = str(ROOT / "certs" / "server.key")

        subprocess.run([sys.executable, "-m", "guardcore.demo_seed"], env=env, check=True)

        # DEVNULL stdout/stderr prevents Windows 4KB pipe deadlock during HTTPS requests!
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "guardcore.server_app:build_app",
                "--factory",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--ssl-certfile",
                str(ROOT / "certs" / "server.crt"),
                "--ssl-keyfile",
                str(ROOT / "certs" / "server.key"),
                "--log-level",
                "warning",
            ],
            env=env,
            cwd=str(ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            if not wait_for_health(f"{base_url}/api/v2/health", timeout=25.0):
                raise RuntimeError("Live HTTPS server failed to become healthy within 25s")

            from playwright.sync_api import sync_playwright

            console_errors: list[str] = []
            page_errors: list[str] = []
            external_reqs: list[str] = []
            failed_reqs: list[str] = []

            def attach_monitors(pg) -> None:
                def on_req(req):
                    u = urlparse(req.url)
                    if u.scheme in ("http", "https") and u.hostname not in ("127.0.0.1", "localhost"):
                        external_reqs.append(req.url)

                def on_resp(resp):
                    if resp.status >= 400 and "/api/v2/auth/session" not in resp.url:
                        failed_reqs.append(f"{resp.status} {resp.url}")

                pg.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                pg.on("pageerror", lambda e: page_errors.append(str(e)))
                pg.on("request", on_req)
                pg.on("response", on_resp)

            with sync_playwright() as p:
                browser = p.chromium.launch(channel="msedge", headless=True)
                context = browser.new_context(ignore_https_errors=True, viewport={"width": 1280, "height": 860})
                page = context.new_page()
                attach_monitors(page)

                # 1. Auth screen + Parent Demo Login
                page.goto(base_url, wait_until="networkidle")
                _assert_no_overflow(page, "auth-1280")
                page.get_by_role("button", name="Phụ huynh Demo").click()
                page.get_by_role("button", name="Vào không gian gia đình").click()
                page.wait_for_selector(".seg-nav", timeout=10000)
                page.wait_for_load_state("networkidle")

                # 2. All 5 Parent Workspaces at 1280px + interactive core feature checks
                for label in ["Gia đình", "Quy tắc", "Đối thoại", "Thống kê", "Bảo mật"]:
                    page.locator(".seg-nav a", has_text=label).click()
                    page.wait_for_timeout(350)
                    _assert_no_overflow(page, f"desktop-1280-{label}")

                    if label == "Quy tắc":
                        # Switch to Web Filter tab and test Live DNS Policy Simulator (NT6)
                        page.get_by_role("tab", name="Bộ lọc Web & NT6 Shield").click()
                        page.wait_for_timeout(200)
                        page.get_by_role("button", name="Kiểm thử").click()
                        page.wait_for_selector("text=tongdai111.vn → ALLOW", timeout=5000)
                        _assert_no_overflow(page, "desktop-1280-rules-web")

                    if label == "Thống kê":
                        # Verify SHA-256 Audit Ledger Chain live!
                        page.get_by_role("button", name="Xác minh chuỗi băm SHA-256").click()
                        page.wait_for_selector("text=Đã xác minh toàn vẹn", timeout=5000)

                    if label == "Bảo mật":
                        # Verify 100% Offline ISO-18004 SVG QR Code generation for TOTP 2FA!
                        page.locator("#t-pw").fill("GuardParent#2026")
                        page.get_by_role("button", name="Khởi tạo mã QR 2FA").click()
                        page.wait_for_selector("svg[aria-label*='QR']", timeout=5000)

                # 3. Toggle Dark Mode ("Observatory Navy")
                page.locator("button[aria-label='Bật chế độ tối']").click()
                page.wait_for_timeout(200)
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"

                # 4. Responsive Viewports (768px Tablet + 360px Mobile) across all 5 workspaces
                for width, height in [(768, 900), (360, 800)]:
                    page.set_viewport_size({"width": width, "height": height})
                    page.wait_for_timeout(200)
                    nav_sel = ".mobile-dock a" if width < 920 else ".seg-nav a"
                    for label in ["Gia đình", "Quy tắc", "Đối thoại", "Thống kê", "Bảo mật"]:
                        page.locator(nav_sel, has_text=label).click()
                        page.wait_for_timeout(250)
                        _assert_no_overflow(page, f"vp-{width}-{label}")

                # 5. Open Kid Storybook Portal (NT1/NT5) in new tab & test all 5 tabs!
                page.set_viewport_size({"width": 1280, "height": 860})
                page.locator(".seg-nav a", has_text="Gia đình").click()
                page.wait_for_timeout(300)
                with context.expect_page() as popup_info:
                    page.get_by_role("button", name="Góc nhìn của con").first.click()
                kid_page = popup_info.value
                attach_monitors(kid_page)
                kid_page.wait_for_selector("text=Minh bạch hai chiều (NT5)", timeout=10000)
                kid_page.wait_for_load_state("networkidle")

                for ktab in ["Hôm nay & Báo cáo", "Lịch & Luật nhà mình", "Ai vừa đổi luật?", "Nhiệm vụ", "OGK ghi gì về em?"]:
                    kid_page.locator(".sub-pills button", has_text=ktab).click()
                    kid_page.wait_for_timeout(250)
                    _assert_no_overflow(kid_page, f"kid-portal-{ktab}")

                # Sign out from Kid portal (which clears shared context cookie) -> Login as Ops Admin!
                kid_page.get_by_role("button", name="Thoát").click()
                kid_page.wait_for_selector("text=Quản trị Lab (Admin)", timeout=8000)
                kid_page.get_by_role("button", name="Quản trị Lab (Admin)").click()
                kid_page.get_by_role("button", name="Vào không gian gia đình").click()
                kid_page.wait_for_selector("text=Bảng vận hành phòng Lab (Ops Admin)", timeout=8000)
                _assert_no_overflow(kid_page, "ops-admin-1280")

                browser.close()

            if external_reqs:
                raise AssertionError(f"VIOLATION — External 3rd-party requests detected: {external_reqs}")
            if console_errors:
                raise AssertionError(f"Browser console errors: {console_errors}")
            if page_errors:
                raise AssertionError(f"Browser page errors: {page_errors}")
            if failed_reqs:
                raise AssertionError(f"Failed HTTP responses: {failed_reqs}")

            print("==========================================================")
            print(" E2E PLAYWRIGHT VERIFICATION: 100% PASSED!")
            print(" - 5 Parent Workspaces x 3 Viewports (1280/768/360px): OK")
            print(" - Dark Mode, Live DNS Sim, SHA-256 Verify, Offline QR: OK")
            print(" - Kid Storybook Portal (5 tabs) + Ops Admin RBAC: OK")
            print(" - Console errors: 0 | Page errors: 0 | External reqs: 0")
            print(" - Failed HTTP requests: 0 | Layout overflows: 0")
            print("==========================================================")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
            time.sleep(0.3)


if __name__ == "__main__":
    run_e2e()
