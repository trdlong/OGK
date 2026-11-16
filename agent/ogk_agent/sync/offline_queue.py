"""Hàng đợi sự kiện ngoại tuyến và đồng bộ theo lô (P4).

- Mọi sự kiện được ghi vào SQLite cục bộ TRƯỚC (kể cả khi đang có mạng) → không mất khi mất mạng
  hoặc agent bị tắt đột ngột.
- Có mạng: gửi lô tối đa 200 sự kiện. Server trả accepted + duplicate → cả hai đều xóa khỏi hàng
  đợi. Nhờ idempotency key, gửi lại một lô đã gửi (do mất mạng lúc chờ phản hồi) không bị đếm trùng.
"""
from __future__ import annotations

import logging

from ..storage.local_db import LocalStore
from .api_client import ApiClient, ApiError, OfflineError

log = logging.getLogger("ogk.queue")
BATCH_SIZE = 200


def flush_queue(store: LocalStore, api: ApiClient, max_batches: int = 20) -> int:
    """Gửi hết hàng đợi (tối đa max_batches lô). Trả về số sự kiện đã được server nhận/xác nhận."""
    sent = 0
    for _ in range(max_batches):
        batch = store.peek_events(BATCH_SIZE)
        if not batch:
            break
        try:
            res = api.post_events(batch)
        except (OfflineError, ApiError) as exc:
            log.info("Chưa gửi được sự kiện (%s) — giữ trong hàng đợi", exc)
            break
        done = res.get("accepted", []) + res.get("duplicate", []) + res.get("rejected", [])
        store.remove_events(done)
        sent += len(done)
        if len(done) == 0:
            break
    return sent
