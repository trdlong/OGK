"""Điểm vào OGK-Server: tạo ứng dụng FastAPI, gắn middleware bảo mật, router và bản build dashboard.

Middleware (theo thứ tự xử lý một request):
1. Giới hạn kích thước request (chống gửi thân request khổng lồ).
2. Rate limit toàn cục theo IP.
3. CSRF: mọi POST/PUT/PATCH/DELETE dùng cookie phiên phải gửi header X-CSRF-Token khớp với phiên
   (F5.2). Endpoint của thiết bị dùng Bearer token nên không cần.
4. Header bảo mật: CSP chỉ cho tải tài nguyên từ chính máy chủ (C3), nosniff, Referrer-Policy…

Chạy: python -m server.app.main  (hoặc run_server.bat) → https://localhost:8443
"""
from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import Settings, get_settings
from .context import AppContext
from .db import init_engine, new_session
from .jobs.retention import purge_expired, retention_loop
from .routers import auth, child, device, parent
from .security.crypto import constant_time_equals, set_data_key
from .security.deps import client_ip, load_session, session_token
from .security.ratelimit import SlidingWindowLimiter
from .security.signing import PolicySigner
from .services.ws_hub import WebSocketHub

log = logging.getLogger("ogk.server")
API_PREFIX = "/api/v1"
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
# Endpoint không cần CSRF: chưa có phiên (đăng nhập/đăng ký) hoặc xác thực bằng Bearer token.
CSRF_EXEMPT = (f"{API_PREFIX}/auth/login", f"{API_PREFIX}/auth/register", f"{API_PREFIX}/child/login",
               f"{API_PREFIX}/enroll", f"{API_PREFIX}/device/")

CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
       "font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; "
       "object-src 'none'")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    set_data_key(settings.data_key)
    from server.migrate import upgrade as run_migrations

    run_migrations(settings.db_path)  # Alembic: tạo/nâng cấp lược đồ
    init_engine(settings.db_path)
    ctx = AppContext(
        settings=settings,
        signer=PolicySigner(settings.instance_dir / "policy_signing_key.pem"),
        hub=WebSocketHub(),
        auth_limiter=SlidingWindowLimiter(settings.rate_limit_auth_per_min, 60),
        global_limiter=SlidingWindowLimiter(settings.rate_limit_global_per_min, 60),
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        ctx.hub.bind_loop(asyncio.get_running_loop())
        with new_session() as db:
            purge_expired(db, settings.retention_days)
        task = asyncio.create_task(retention_loop(settings.retention_days))
        yield
        task.cancel()

    app = FastAPI(title="OGK-Server", version="1.0.0", lifespan=lifespan,
                  openapi_url=f"{API_PREFIX}/openapi.json", docs_url=f"{API_PREFIX}/docs", redoc_url=None)
    app.state.ctx = ctx

    @app.middleware("http")
    async def security_middleware(request: Request, call_next):
        path = request.url.path
        # 1. Kích thước request
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > settings.max_body_bytes:
            return JSONResponse({"detail": "Dữ liệu gửi lên quá lớn."}, status_code=413)
        # 2. Rate limit toàn cục
        if path.startswith(API_PREFIX) and not ctx.global_limiter.allow(client_ip(request)):
            return JSONResponse({"detail": "Quá nhiều yêu cầu, vui lòng thử lại sau."}, status_code=429)
        # 3. CSRF cho thao tác ghi dùng cookie phiên
        if (request.method in UNSAFE_METHODS and path.startswith(API_PREFIX)
                and not any(path.startswith(p) for p in CSRF_EXEMPT)):
            token = session_token(request)  # cùng cách chọn cookie với current_principal
            header = request.headers.get("x-csrf-token", "")
            with new_session() as db:
                ws = load_session(db, token)
                ok = ws is not None and bool(header) and constant_time_equals(header, ws.csrf_token)
            if not ok:
                status = 401 if ws is None else 403
                msg = "Phiên đăng nhập không hợp lệ." if ws is None else "Thiếu hoặc sai mã CSRF."
                return JSONResponse({"detail": msg}, status_code=status)
        response = await call_next(request)
        # 4. Header bảo mật
        response.headers["Content-Security-Policy"] = CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
        if path.startswith(API_PREFIX):
            response.headers["Cache-Control"] = "no-store"
        return response

    for r in (auth.router, parent.router, device.router, child.router):
        app.include_router(r, prefix=API_PREFIX)

    @app.exception_handler(OverflowError)
    async def number_too_big(request: Request, exc: OverflowError):
        """Mã số vượt 64 bit (gõ bừa trên URL): SQLite không nhận → báo lỗi dữ liệu thay vì lỗi 500."""
        return JSONResponse({"detail": "Số quá lớn."}, status_code=422)

    @app.get(f"{API_PREFIX}/health")
    def health():
        return {"status": "ok"}

    _mount_dashboard(app, settings.dashboard_dist)
    return app


def _mount_dashboard(app: FastAPI, dist: Path) -> None:
    """Phục vụ bản build React tĩnh; mọi đường dẫn không phải API trả index.html (SPA)."""
    index = dist / "index.html"
    if (dist / "assets").exists():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        if full_path.startswith("api/"):
            return JSONResponse({"detail": "Không tìm thấy."}, status_code=404)
        candidate = (dist / full_path).resolve()
        if full_path and candidate.is_file() and dist.resolve() in candidate.parents:
            return FileResponse(candidate)
        if index.exists():
            return FileResponse(index)
        return JSONResponse({"detail": "Chưa có bản build dashboard. Chạy setup.bat."}, status_code=503)


class _ProactorResetFilter(logging.Filter):
    """Ẩn traceback 'ConnectionResetError [WinError 10054]' của asyncio trên Windows.

    Vì sao: vòng lặp Proactor của Windows in cả traceback mỗi khi máy khách đóng TLS đột ngột (agent đóng kết nối
    sau mỗi yêu cầu, trình duyệt đóng tab). Đây không phải lỗi của server nhưng làm cửa sổ demo trông như hỏng.
    Chỉ bỏ đúng loại này; mọi lỗi khác vẫn được ghi.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        exc = record.exc_info[1] if record.exc_info else None
        return not (isinstance(exc, ConnectionResetError) and "_call_connection_lost" in record.getMessage())


def run() -> None:
    """Chạy Uvicorn với TLS. Python ≥3.10 mặc định chỉ cho TLS ≥ 1.2 với PROTOCOL_TLS_SERVER."""
    import uvicorn

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    logging.getLogger("asyncio").addFilter(_ProactorResetFilter())
    settings = get_settings()
    if not settings.cert_file.exists():
        raise SystemExit("Chưa có chứng chỉ TLS. Hãy chạy setup.bat (tools/gen_certs.py).")
    app = create_app(settings)
    settings.instance_dir.mkdir(parents=True, exist_ok=True)
    (settings.instance_dir / "server.pid").write_text(str(os.getpid()))  # cho stop_demo.bat
    uvicorn.run(app, host=settings.host, port=settings.port, ssl_certfile=str(settings.cert_file),
                ssl_keyfile=str(settings.key_file), log_level="info", proxy_headers=False)


if __name__ == "__main__":
    run()
