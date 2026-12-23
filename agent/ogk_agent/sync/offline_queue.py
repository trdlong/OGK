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


def _send(api: ApiClient, batch: list[dict]) -> list[str]:
    """Gửi một lô, trả về khóa của các sự kiện đã xử lý xong.

    Server từ chối CẢ LÔ (400/413/422) khi có một sự kiện sai định dạng. Giữ nguyên lô thì lần nào cũng bị từ chối và
    mọi sự kiện sau đó kẹt mãi → chia đôi để tìm đúng sự kiện hỏng rồi bỏ riêng nó.
    """
    try:
        res = api.post_events(batch)
        return res.get("accepted", []) + res.get("duplicate", []) + res.get("rejected", [])
    except ApiError as exc:
        if exc.status not in (400, 413, 422):
            raise
        if len(batch) == 1:
            log.warning("Bỏ một sự kiện %s sai định dạng: %s", batch[0].get("type"), exc.detail)
            return [batch[0]["idem_key"]]
    mid = len(batch) // 2
    return _send(api, batch[:mid]) + _send(api, batch[mid:])


def flush_queue(store: LocalStore, api: ApiClient, max_batches: int = 20) -> int:
    """Gửi hết hàng đợi (tối đa max_batches lô). Trả về số sự kiện đã được server nhận/xác nhận."""
    sent = 0
    for _ in range(max_batches):
        batch = store.peek_events(BATCH_SIZE)
        if not batch:
            break
        try:
            done = _send(api, batch)
        except (OfflineError, ApiError) as exc:
            log.info("Chưa gửi được sự kiện (%s) — giữ trong hàng đợi", exc)
            break
        store.remove_events(done)
        sent += len(done)
        if len(done) == 0:
            break
    return sent
