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
<body><main class="card">{mascot}
<h1>Trang này đang tạm nghỉ</h1><p>Trang <b>{domain}</b> chưa mở được trên máy của em.</p>
<p class="who">{reason}</p>
<p class="hint">Nếu em nghĩ trang này bị chặn nhầm, hãy bấm vào biểu tượng OGK ở góc màn hình và chọn
<b>“Em nghĩ trang này bị chặn nhầm”</b>. Bố mẹ sẽ xem và trả lời em.</p></main></body></html>"""


# Con cú OGK đang ngủ, cùng hình với cửa sổ của trẻ. Nhúng thẳng vào trang vì trang này không được tải gì thêm (C3).
# Sinh từ tools/build_brand.py::mascot("sleep"); đổi hình thì chạy lại và chép sang đây.
MASCOT = """<svg width="96" height="96" aria-hidden="true" viewBox="0 0 128 128">
<defs>
<linearGradient id="o" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#0EA5E9"/>
<stop offset=".55" stop-color="#0D9488"/>
<stop offset="1" stop-color="#0F766E"/>
</linearGradient>
<linearGradient id="k" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#FDC92F"/>
<stop offset="1" stop-color="#F99B16"/>
</linearGradient>
<linearGradient id="v" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#FFFFFF"/>
<stop offset="1" stop-color="#E2FBF5"/>
</linearGradient>
<linearGradient id="h" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#FB7185"/>
<stop offset="1" stop-color="#F43F5E"/>
</linearGradient>
</defs>
<path d="M64 15 C52 15 43 4 29.5 4 C20 4 15 12 15 24 V58 C16 86 37 112 64 124 C91 112 112 86 113 58 V24 C113 12 108 4 98.5 4 C85 4 76 15 64 15Z" fill="url(#o)"/>
<path d="M39 16.5 Q64 32 88.5 17.5 Q64 26.5 39 16.500Z" fill="#fff" opacity=".35"/>
<g fill="none" stroke="#45C9B0" stroke-width="3.4" stroke-linecap="round">
<path d="M18.8 58.5 C26 64 31 77 32 91"/>
<path d="M109.2 58.5 C102 64 97 77 96 91"/>
</g>
<path d="M33 71 Q64 66 95 71 C93 91 80 107 64 114.5 C48 107 35 91 33 71Z" fill="url(#v)"/>
<path d="M64 101.5 C57 96 51.7 91.5 51.7 86 C51.7 82 54.6 79.7 58 79.7 C60.6 79.7 62.9 81 64 83 C65.1 81 67.4 79.7 70 79.7 C73.4 79.7 76.3 82 76.3 86 C76.3 91.5 71 96 64 101.500Z" fill="url(#h)"/>
<circle cx="45.2" cy="45.5" r="18.3" fill="#0D9488"/>
<circle cx="82.8" cy="45.5" r="18.3" fill="#0D9488"/>
<g fill="#fff" opacity=".2">
<circle cx="45.2" cy="45.5" r="18.3"/>
<circle cx="82.8" cy="45.5" r="18.3"/>
</g>
<g fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round">
<path d="M35.5 46 Q45.2 55 55 46"/>
<path d="M73 46 Q82.8 55 92.5 46"/>
</g>
<path d="M64 52.6 C68.5 52.6 71 56.5 71 60 C71 64 66.5 69.8 64 69.8 C61.5 69.8 57 64 57 60 C57 56.5 59.5 52.6 64 52.600Z" fill="url(#k)"/>
<g fill="none" stroke="#38BDF8" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round">
<path d="M117 20h8.500l-8.5 10.500h8.500M113.5 3h6l-6 7.500h6"/>
</g>
</svg>"""


class BlockPageServer:
    def __init__(self, port: int, reason_lookup: Callable[[str], str], host: str = "127.0.0.1",
                 on_visit: Callable[[str], None] | None = None):
        self.port = port
        self.on_visit = on_visit or (lambda domain: None)
        self.host = host
        self.reason_lookup = reason_lookup
        self._srv: ThreadingHTTPServer | None = None

    def start(self) -> None:
        lookup = self.reason_lookup
        on_visit = self.on_visit

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                domain = (self.headers.get("Host") or "").split(":")[0].lower()[:253]
                body = PAGE.format(mascot=MASCOT, domain=html.escape(domain), reason=html.escape(lookup(domain))).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
                # Chỉ tính khi mở trang; ảnh, biểu tượng do trang khác nhúng vào thì không báo cho em.
                if domain and "text/html" in (self.headers.get("Accept") or ""):
                    on_visit(domain)

            def log_message(self, *args):  # không ghi log truy cập (không lưu đường dẫn)
                pass

        self._srv = ThreadingHTTPServer((self.host, self.port), Handler)
        self._srv.daemon_threads = True
        threading.Thread(target=self._srv.serve_forever, name="ogk-blockpage", daemon=True).start()

    def stop(self) -> None:
        if self._srv:
            self._srv.shutdown()
            self._srv.server_close()
