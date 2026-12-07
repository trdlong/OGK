"""FastAPI application factory & TLS Uvicorn entry point for guardcore."""
from __future__ import annotations

import asyncio
import logging
import os
import ssl
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import VERSION
from .crypto_engine import Ed25519Authority, RateLimiter, configure_aes_key
from .database import bind_database, get_database
from .domains import accounts, agent_gateway, analytics, dialogue, families, kid_portal, ops_admin, policies
from .middleware import API_ROOT, GuardAsgiMiddleware
from .realtime import RealtimeBroker
from .retention import purge_old_records, retention_worker
from .runtime_ctx import CoreRuntime
from .settings import ServerSettings, load_settings


def _initial_purge(retention_days: int, tz_offset_min: int) -> None:
    with get_database().session() as db:
        purge_old_records(db, retention_days, tz_offset_min)


def build_app(settings: ServerSettings | None = None) -> FastAPI:
    cfg = settings or load_settings()
    configure_aes_key(cfg.master_key)
    bind_database(cfg.db_file)

    core = CoreRuntime(
        settings=cfg,
        signer=Ed25519Authority(cfg.storage_dir / "policy_ed25519.pem"),
        broker=RealtimeBroker(),
        auth_limiter=RateLimiter(cfg.auth_rpm, 60.0),
        sensitive_limiter=RateLimiter(cfg.sensitive_rpm, 60.0),
        uninstall_limiter=RateLimiter(5, 300.0),
        global_limiter=RateLimiter(cfg.global_rpm, 60.0),
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        core.broker.attach_loop(asyncio.get_running_loop())
        await asyncio.to_thread(_initial_purge, cfg.retention_days, cfg.tz_offset_min)
        worker = asyncio.create_task(retention_worker(cfg.retention_days, cfg.tz_offset_min))
        try:
            yield
        finally:
            worker.cancel()
            try:
                await worker
            except asyncio.CancelledError:
                pass

    app = FastAPI(
        title="OpenGuard Kids — GuardCore API",
        version=VERSION,
        lifespan=lifespan,
        openapi_url=f"{API_ROOT}/openapi.json",
        docs_url=None,
        redoc_url=None,
    )
    app.state.core = core
    app.add_middleware(GuardAsgiMiddleware, max_body_bytes=cfg.max_body_bytes, global_limiter=core.global_limiter)

    for r in (
        accounts.router,
        families.router,
        policies.router,
        dialogue.router,
        analytics.router,
        agent_gateway.router,
        kid_portal.router,
        ops_admin.router,
    ):
        app.include_router(r, prefix=API_ROOT)

    @app.get(f"{API_ROOT}/health")
    def health():
        return {
            "ok": True,
            "service": "OpenGuard Kids GuardCore",
            "version": VERSION,
            "policy_public_key": core.signer.public_key_b64(),
        }

    _mount_spa(app, cfg.frontend_dist)
    return app


def _mount_spa(app: FastAPI, dist: Path) -> None:
    index_html = dist / "index.html"
    if (dist / "assets").exists():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path == "api" or full_path.startswith("api/"):
            return JSONResponse({"detail": "Không tìm thấy tài nguyên."}, status_code=404)
        cand = (dist / full_path).resolve()
        if full_path and cand.is_file() and dist.resolve() in cand.parents:
            return FileResponse(cand)
        if index_html.exists():
            return FileResponse(index_html)
        return JSONResponse({"detail": "Chưa biên dịch giao diện. Hãy chạy setup.bat."}, status_code=503)


def main() -> None:
    import uvicorn

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    cfg = load_settings()
    if not cfg.tls_cert.exists() or not cfg.tls_key.exists():
        raise SystemExit("Thiếu chứng chỉ TLS. Hãy chạy setup.bat hoặc python tools/generate_tls.py.")
    app = build_app(cfg)
    cfg.storage_dir.mkdir(parents=True, exist_ok=True)
    pid_file = cfg.storage_dir / "guardcore.pid"
    pid_file.write_text(str(os.getpid()), encoding="ascii")
    try:
        uvicorn.run(
            app,
            host=cfg.host,
            port=cfg.port,
            ssl_certfile=str(cfg.tls_cert),
            ssl_keyfile=str(cfg.tls_key),
            ssl_version=ssl.PROTOCOL_TLS_SERVER,
            proxy_headers=False,
        )
    finally:
        pid_file.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
