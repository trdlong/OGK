"""Trang giải thích cục bộ cho trang web bị chặn (NT4) — HTTP trên 127.0.0.1:80 (service) / :8081 (dev).

DNS trả 127.0.0.1 cho miền bị chặn → trình duyệt mở http://<miền>/ → tới trang này, hiện lý do và
ai đặt luật. Với HTTPS, trình duyệt sẽ báo lỗi chứng chỉ (OGK KHÔNG can thiệp TLS), nên Tray UI
đồng thời bật thông báo "Trang X bị chặn vì … — luật do … đặt" (xem runtime.on_domain_blocked).
Trang này chỉ đọc header Host để biết tên miền; KHÔNG ghi lại đường dẫn hay URL (NT2).
"""
from __future__ import annotations

import html
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PAGE = """<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Trang này đang tạm nghỉ</title>
<style>:root{{--bg:#f0f2f5;--card:#fff;--text:#050505;--muted:#65676b;--ink:#0055d4;--note:#e7f0ff;--line:#dadde1}}
@media (prefers-color-scheme:dark){{:root{{--bg:#18191a;--card:#242526;--text:#e4e6eb;--muted:#b0b3b8;--ink:#4d9bff;
--note:#1c2b41;--line:#3e4042}}}}
body{{margin:0;font-family:"Segoe UI",system-ui,sans-serif;background:var(--bg);color:var(--text);
display:flex;min-height:100vh;align-items:center;justify-content:center}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:24px;padding:32px;max-width:520px;margin:16px;
box-shadow:0 6px 20px rgba(0,0,0,.08)}}
h1{{color:var(--ink);font-size:28px;margin:12px 0}}p{{font-size:18px;line-height:1.6}}
.who{{background:var(--note);border-left:4px solid var(--ink);border-radius:12px;padding:12px 16px}}
.hint{{color:var(--muted);font-size:16px}}</style></head>
<body><main class="card"><svg width="72" height="72" viewBox="0 0 72 72" aria-hidden="true">
<circle cx="36" cy="36" r="30" fill="#F7B928"/><circle cx="27" cy="31" r="3" fill="#1F2A2E"/>
<circle cx="45" cy="31" r="3" fill="#1F2A2E"/><path d="M26 46 Q36 40 46 46" stroke="#1F2A2E" stroke-width="3"
fill="none" stroke-linecap="round"/></svg>
<h1>Trang này đang tạm nghỉ</h1><p>Trang <b>{domain}</b> chưa mở được trên máy của em.</p>
<p class="who">{reason}</p>
<p class="hint">Nếu em nghĩ trang này bị chặn nhầm, hãy bấm vào biểu tượng OGK ở góc màn hình và chọn
<b>“Em nghĩ trang này bị chặn nhầm”</b>. Bố mẹ sẽ xem và trả lời em.</p></main></body></html>"""


class BlockPageServer:
    def __init__(self, port: int, reason_lookup: Callable[[str], str], host: str = "127.0.0.1"):
        self.port = port
        self.host = host
        self.reason_lookup = reason_lookup
        self._srv: ThreadingHTTPServer | None = None

    def start(self) -> None:
        lookup = self.reason_lookup

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                domain = (self.headers.get("Host") or "").split(":")[0].lower()[:253]
                body = PAGE.format(domain=html.escape(domain), reason=html.escape(lookup(domain))).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):  # không ghi log truy cập (không lưu đường dẫn)
                pass

        self._srv = ThreadingHTTPServer((self.host, self.port), Handler)
        self._srv.daemon_threads = True
        threading.Thread(target=self._srv.serve_forever, name="ogk-blockpage", daemon=True).start()

    def stop(self) -> None:
        if self._srv:
            self._srv.shutdown()
            self._srv.server_close()
