"""Authenticated localhost IPC bridge between GuardAgent daemon and Tray companion UI."""
from __future__ import annotations

import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class IpcBridgeServer:
    def __init__(self, daemon, state_dir: Path, port: int = 47931):
        self.daemon = daemon
        self.port = port
        self.token_file = state_dir / "ipc_token"
        self.token = secrets.token_urlsafe(24)
        state_dir.mkdir(parents=True, exist_ok=True)
        self.token_file.write_text(self.token, encoding="ascii")
        self._srv: ThreadingHTTPServer | None = None

    def start(self) -> None:
        daemon = self.daemon
        expected = self.token

        class _H(BaseHTTPRequestHandler):
            def _auth_ok(self) -> bool:
                return self.headers.get("X-Guard-Token", "") == expected

            def _send(self, code: int, obj: dict) -> None:
                raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                if not self._auth_ok():
                    self._send(401, {"error": "unauthorized"})
                    return
                if self.path == "/status":
                    self._send(200, daemon.ipc_snapshot())
                else:
                    self._send(404, {"error": "not_found"})

            def do_POST(self):
                if not self._auth_ok():
                    self._send(401, {"error": "unauthorized"})
                    return
                ln = min(65536, int(self.headers.get("Content-Length", "0") or 0))
                body = json.loads(self.rfile.read(ln).decode("utf-8") or "{}") if ln else {}
                if self.path == "/tray/heartbeat":
                    daemon.on_tray_heartbeat(body)
                    self._send(200, {"ok": True})
                elif self.path == "/pair":
                    try:
                        daemon.pair_with_code(str(body.get("code", "")))
                        self._send(200, {"ok": True})
                    except Exception as exc:
                        self._send(400, {"error": str(exc)})
                elif self.path == "/request":
                    ok, msg = daemon.submit_kid_request(body)
                    self._send(200 if ok else 400, {"ok": ok, "message": msg})
                elif self.path == "/open-kid-portal":
                    url = daemon.build_kid_portal_url()
                    self._send(200 if url else 400, {"url": url})
                else:
                    self._send(404, {"error": "not_found"})

            def log_message(self, format, *args):
                return

        ThreadingHTTPServer.allow_reuse_address = True
        self._srv = ThreadingHTTPServer(("127.0.0.1", self.port), _H)
        threading.Thread(target=self._srv.serve_forever, daemon=True, name="ipc-bridge").start()

    def stop(self) -> None:
        if self._srv:
            self._srv.shutdown()
            self._srv.server_close()
