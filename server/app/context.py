"""Đối tượng ngữ cảnh dùng chung của server: cấu hình, bộ ký chính sách, hub WebSocket, rate limit.

Tạo một lần trong create_app() và gắn vào app.state.ctx; các router lấy qua get_ctx().
"""
from __future__ import annotations

from dataclasses import dataclass

from fastapi import Request

from .config import Settings
from .security.ratelimit import SlidingWindowLimiter
from .security.signing import PolicySigner
from .services.ws_hub import WebSocketHub


@dataclass
class AppContext:
    settings: Settings
    signer: PolicySigner
    hub: WebSocketHub
    auth_limiter: SlidingWindowLimiter
    global_limiter: SlidingWindowLimiter


def get_ctx(request: Request) -> AppContext:
    return request.app.state.ctx
