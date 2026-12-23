"""Ngắt trang đang mở khi trang đó vừa bị chặn (F2.3, F4.2).

Vì sao cần: lọc DNS chỉ chặn được lần HỎI ĐỊA CHỈ. Con đang xem YouTube mà bố mẹ bấm chặn thì trình duyệt vẫn dùng
tiếp kết nối đã mở, có khi cả tiếng. Ở đây OGK nhớ (chỉ trong RAM) các địa chỉ mình vừa trả lời cho từng tên miền;
khi tên miền chuyển sang "bị chặn" thì đóng các kết nối TCP đang mở tới những địa chỉ đó. Trình duyệt nối lại sẽ phải
hỏi địa chỉ, và lần này bị chặn như thường.

Địa chỉ dùng chung: nhiều trang có thể nằm sau một địa chỉ (CDN, máy chủ tìm kiếm an toàn của Google phục vụ cả Google
lẫn YouTube). Đóng liên tục thì trang được phép cũng hỏng, nên:
- Địa chỉ CHỈ thuộc trang bị chặn: đóng mỗi khi thấy.
- Địa chỉ dùng chung với trang được phép: đóng lúc vừa chặn, rồi đóng lần nữa sau khi bộ nhớ địa chỉ của trình duyệt
  (tối đa 60 giây, xem CLIENT_TTL_MAX) đã hết. Trang được phép tự nối lại ngay, con không nhận ra.

Không đọc nội dung kết nối; chỉ so địa chỉ IP. Trình duyệt dùng QUIC (UDP) thì không đóng được kiểu này, nên ở chế độ
service tường lửa chặn UDP 443 để trình duyệt quay về TCP (platform.block_quic).
"""
from __future__ import annotations

import logging
import threading
import time
from collections import OrderedDict
from collections.abc import Callable

log = logging.getLogger("ogk.dns")

MAX_NAMES = 2000
MAX_IPS_PER_NAME = 32
RECUT_AFTER_SEC = 63  # hơn CLIENT_TTL_MAX một chút
WATCH_SEC = 300  # sau 5 phút không còn trình duyệt nào giữ địa chỉ cũ → thôi theo dõi, đỡ tốn CPU


class ConnectionGuard:
    def __init__(self, is_blocked: Callable[[str], bool], cut: Callable[[set[str]], int],
                 mono: Callable[[], float] = time.monotonic, interval: float = 2.0):
        self.is_blocked = is_blocked
        self.cut = cut
        self.mono = mono
        self.interval = interval
        self._lock = threading.Lock()
        self._names: OrderedDict[str, set[str]] = OrderedDict()  # tên miền → các IP đã trả lời cho máy này
        # tên miền đang bị chặn → (lúc bắt đầu chặn, những lúc phải đóng cả địa chỉ dùng chung)
        self._due: dict[str, tuple[float, list[float]]] = {}
        self._stop = threading.Event()
        self._wake = threading.Event()

    def remember(self, name: str, ips: list[str]) -> None:
        """Gọi khi trả lời một truy vấn ĐƯỢC PHÉP."""
        if not ips:
            return
        with self._lock:
            known = self._names.setdefault(name, set())
            if len(known) + len(ips) > MAX_IPS_PER_NAME:
                known.clear()
            known.update(ips)
            self._names.move_to_end(name)
            while len(self._names) > MAX_NAMES:
                self._names.popitem(last=False)

    def forget(self) -> None:
        with self._lock:
            self._names.clear()
            self._due.clear()

    def check(self) -> int:
        """Một lượt: tìm địa chỉ của trang đang bị chặn và đóng kết nối. Trả về số kết nối đã đóng."""
        now = self.mono()
        with self._lock:
            names = {n: set(ips) for n, ips in self._names.items()}
        blocked = {n for n in names if self.is_blocked(n)}
        for n in [n for n in self._due if n not in blocked]:
            del self._due[n]  # đã được mở lại
        if not blocked:
            return 0
        allowed_ips = set().union(*(ips for n, ips in names.items() if n not in blocked))
        targets: set[str] = set()
        for n in blocked:
            since, due = self._due.setdefault(n, (now, [now, now + RECUT_AFTER_SEC]))
            if now - since > WATCH_SEC:
                with self._lock:
                    self._names.pop(n, None)
                del self._due[n]
                continue
            targets |= names[n] - allowed_ips
            if due and now >= due[0]:
                due.pop(0)
                targets |= names[n]
        if not targets:
            return 0
        closed = self.cut(targets)
        if closed:
            log.info("Đã ngắt %d kết nối tới trang vừa bị chặn", closed)
        return closed

    # ---------- luồng nền ----------
    def kick(self) -> None:
        """Kiểm ngay (luật vừa đổi) thay vì chờ lượt kế tiếp."""
        self._wake.set()

    def start(self) -> None:
        threading.Thread(target=self._run, name="ogk-conn-guard", daemon=True).start()

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.check()
            except Exception:
                log.exception("Lỗi khi ngắt kết nối tới trang bị chặn")
            self._wake.wait(self.interval)
            self._wake.clear()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()
