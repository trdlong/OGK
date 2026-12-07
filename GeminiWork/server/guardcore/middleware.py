"""Pure ASGI security middleware: chunked-safe body limiter, rate limiting, CSRF guard, strict offline CSP."""
from __future__ import annotations

from fastapi.responses import JSONResponse

from .crypto_engine import RateLimiter, safe_equals, sha256_hex
from .database import get_database
from .schema_models import WebToken, utc_now

COOKIE_NAME = "ogk_v3_sid"
API_ROOT = "/api/v2"
WRITE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})

# Strictly offline CSP — zero external scripts, fonts, images, or frames
STRICT_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "object-src 'none'"
)

CSRF_EXEMPT_EXACT = frozenset({
    f"{API_ROOT}/auth/login",
    f"{API_ROOT}/auth/register",
    f"{API_ROOT}/kid/login",
})
CSRF_EXEMPT_PREFIX = f"{API_ROOT}/agent/"


def _security_headers_list(path: str) -> list[tuple[bytes, bytes]]:
    hdrs = [
        (b"content-security-policy", STRICT_CSP.encode("latin-1")),
        (b"x-content-type-options", b"nosniff"),
        (b"referrer-policy", b"no-referrer"),
        (b"x-frame-options", b"DENY"),
        (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
        (b"strict-transport-security", b"max-age=31536000"),
    ]
    if path.startswith(API_ROOT) and not path.endswith("/stream"):
        hdrs.append((b"cache-control", b"no-store"))
    return hdrs


def _json_error(status: int, detail: str, path: str) -> JSONResponse:
    resp = JSONResponse({"detail": detail}, status_code=status)
    for k, v in _security_headers_list(path):
        resp.headers[k.decode("latin-1")] = v.decode("latin-1")
    return resp


class GuardAsgiMiddleware:
    """Single clean pure-ASGI middleware handling body cap, rate limit, CSRF, and headers without SSE blocking."""

    def __init__(self, app, *, max_body_bytes: int, global_limiter: RateLimiter):
        self.app = app
        self.max_body_bytes = max_body_bytes
        self.global_limiter = global_limiter

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        method = scope.get("method", "GET").upper()
        client = scope.get("client")
        ip = client[0] if client else ""
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", ())}

        # 1. Global per-IP rate limit
        if path.startswith(API_ROOT) and not self.global_limiter.check(ip):
            await _json_error(429, "Bạn thao tác quá nhanh. Vui lòng thử lại sau một phút.", path)(scope, receive, send)
            return

        # 2. Content-Length fast check
        if "content-length" in headers:
            try:
                if int(headers["content-length"]) > self.max_body_bytes:
                    await _json_error(413, "Kích thước dữ liệu gửi lên vượt quá giới hạn.", path)(scope, receive, send)
                    return
            except ValueError:
                pass

        # 3. Synchronizer CSRF protection for cookie-authenticated writes
        if (
            method in WRITE_METHODS
            and path.startswith(API_ROOT)
            and path not in CSRF_EXEMPT_EXACT
            and not path.startswith(CSRF_EXEMPT_PREFIX)
        ):
            csrf_hdr = headers.get("x-csrf-token", "")
            raw_cookie = headers.get("cookie", "")
            sid = None
            for part in raw_cookie.split(";"):
                k, _, v = part.strip().partition("=")
                if k.strip() == COOKIE_NAME:
                    sid = v.strip()
                    break
            valid_session = False
            csrf_ok = False
            if sid:
                with get_database().session() as db:
                    from sqlalchemy import select

                    tok = db.scalar(select(WebToken).where(WebToken.token_digest == sha256_hex(sid)))
                    if tok and not tok.revoked and tok.expires_at >= utc_now():
                        valid_session = True
                        csrf_ok = bool(csrf_hdr) and safe_equals(csrf_hdr, tok.csrf_secret)
            if not valid_session:
                await _json_error(401, "Phiên đăng nhập không hợp lệ hoặc đã hết hạn.", path)(scope, receive, send)
                return
            if not csrf_ok:
                await _json_error(403, "Thiếu hoặc sai mã bảo vệ CSRF.", path)(scope, receive, send)
                return

        # 4. Streamed body cap for chunked transfer encodings on write requests
        replay_receive = receive
        if method not in ("GET", "HEAD", "OPTIONS"):
            chunks: list[bytes] = []
            total = 0
            while True:
                msg = await receive()
                if msg["type"] == "http.disconnect":
                    return
                if msg["type"] == "http.request":
                    part = msg.get("body", b"")
                    total += len(part)
                    if total > self.max_body_bytes:
                        await _json_error(413, "Kích thước dữ liệu gửi lên vượt quá giới hạn.", path)(scope, receive, send)
                        return
                    if part:
                        chunks.append(part)
                    if not msg.get("more_body", False):
                        break
            full = b"".join(chunks)
            dispatched = False

            async def _replay():
                nonlocal dispatched
                if not dispatched:
                    dispatched = True
                    return {"type": "http.request", "body": full, "more_body": False}
                return await receive()

            replay_receive = _replay

        # 5. Inject security headers on response start
        async def _send_secured(message):
            if message["type"] == "http.response.start":
                hdrs = list(message.get("headers", []))
                present = {k.lower() for k, _ in hdrs}
                for k, v in _security_headers_list(path):
                    if k not in present:
                        hdrs.append((k, v))
                message = {**message, "headers": hdrs}
            await send(message)

        await self.app(scope, replay_receive, _send_secured)
