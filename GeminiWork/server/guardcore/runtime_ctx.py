"""Application runtime dependency container."""
from __future__ import annotations

from dataclasses import dataclass

from fastapi import Request

from .crypto_engine import Ed25519Authority, RateLimiter
from .realtime import RealtimeBroker
from .settings import ServerSettings


@dataclass
class CoreRuntime:
    settings: ServerSettings
    signer: Ed25519Authority
    broker: RealtimeBroker
    auth_limiter: RateLimiter
    sensitive_limiter: RateLimiter
    uninstall_limiter: RateLimiter
    global_limiter: RateLimiter


def get_runtime(request: Request) -> CoreRuntime:
    return request.app.state.core
