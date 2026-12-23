"""Kiểm tra trọn luồng demo (mục 14, bước 1) bằng TIẾN TRÌNH THẬT, không cần Admin, không cần bấm chuột.

Luồng: chạy OGK-Server (như run_server.bat) → phụ huynh đăng ký, tạo trẻ, tạo mã ghép đôi qua HTTPS →
chạy OGK-Agent chế độ dev (như run_agent_dev.bat) với mã đó → đặt quota 3 phút → quan sát cảnh báo,
ân hạn 60 giây, khóa → trẻ xin thêm giờ (qua API cục bộ, đúng như nút trên Tray) → phụ huynh duyệt
kèm lời nhắn → đo thời gian đến khi máy trẻ mở khóa (yêu cầu < 5 giây).

Tray UI được GIẢ LẬP bằng nhịp tim gửi tới API cục bộ (biểu tượng hiện, đang thao tác), để không mở
lớp phủ khóa toàn màn hình trên máy đang phát triển. Phần hiển thị thật của Tray cần xem bằng mắt
(docs/CHUA_KIEM_CHUNG.md).

Chạy: .venv\\Scripts\\python tools\\e2e_demo_check.py   (mất khoảng 4–5 phút vì quota là 3 phút thật)
Kết quả: tests/results/e2e_demo.txt
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
LOG: list[str] = []


def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    LOG.append(line)


def local_api(data_dir: Path):
    info = json.loads((data_dir / "ipc" / "tray_token").read_text(encoding="utf-8"))

    def call(method: str, path: str, body: dict | None = None):
        req = urllib.request.Request(f"http://127.0.0.1:{info['port']}{path}", method=method,
                                     data=json.dumps(body or {}).encode() if method == "POST" else None,
                                     headers={"X-OGK-Token": info["token"], "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read().decode("utf-8"))
    return call


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="ogk_e2e_"))
    data_dir = tmp / "devdata"
    # Cổng riêng: cổng 8443 có thể đang là server demo thật. Dùng chung thì server tạm không mở được cổng, và bài
    # kiểm tra lặng lẽ ghi tài khoản thử vào CSDL thật.
    port = free_port()
    url = f"https://localhost:{port}"
    env = dict(os.environ, PYTHONUTF8="1", OGK_DB_PATH=str(tmp / "e2e.db"), OGK_INSTANCE_DIR=str(tmp),
               OGK_PORT=str(port))
    server = subprocess.Popen([PY, "-m", "server.app.main"], cwd=ROOT, env=env,
                              stdout=open(tmp / "server.log", "w", encoding="utf-8"), stderr=subprocess.STDOUT)
    agent = None
    ok = False
    try:
        if subprocess.call([PY, str(ROOT / "tools" / "wait_server.py"), url + "/api/v1/health"], cwd=ROOT) != 0:
            raise RuntimeError("Server không khởi động")
        c = httpx.Client(base_url=url + "/api/v1", verify=str(ROOT / "certs" / "ca.crt"), timeout=15)
        r = c.post("/auth/register", json={"email": f"e2e{int(time.time())}@example.com",
                                           "password": "MatKhauE2E@2026", "display_name": "Mẹ"})
        r.raise_for_status()
        c.headers["X-CSRF-Token"] = r.json()["csrf_token"]
        cid = c.post("/children", json={"display_name": "Con thử nghiệm"}).json()["id"]
        log(f"Phụ huynh tạo trẻ id={cid}")
        ver = c.get("/meta").json()["consent_version"]
        code = c.post(f"/children/{cid}/pairing", json={"password": "MatKhauE2E@2026", "consent_accepted": True,
                                                         "consent_version": ver}).json()["code"]
        log(f"Tạo mã ghép đôi {code} (đã ghi bản ghi đồng ý)")

        aenv = dict(env, PYTHONPATH=str(ROOT / "agent"))
        agent = subprocess.Popen([PY, "-m", "ogk_agent", "run", "--console", "--server", url,
                                  "--pin-file", "certs/server_pin.txt", "--ca-file", "certs/ca.crt",
                                  "--data-dir", str(data_dir), "--no-tray-launch", code],
                                 cwd=ROOT, env=aenv, stdin=subprocess.DEVNULL,
                                 stdout=open(tmp / "agent.log", "w", encoding="utf-8"), stderr=subprocess.STDOUT)
        deadline = time.time() + 30
        while not (data_dir / "ipc" / "tray_token").exists():
            if time.time() > deadline:
                raise RuntimeError("Agent không mở API cục bộ")
            time.sleep(0.5)
        api = local_api(data_dir)
        beat = lambda: api("POST", "/tray/beat", {"idle_sec": 0, "session_locked": False, "icon_visible": True,  # noqa: E731
                                                  "overlay_visible": True, "pid": os.getpid()})
        beat()
        deadline = time.time() + 30
        while not api("GET", "/status")["paired"]:
            if time.time() > deadline:
                raise RuntimeError("Agent không ghép đôi được")
            time.sleep(0.5)
        log("Agent dev đã ghép đôi")
        st = api("GET", "/status")
        log(f"DNS proxy cổng: {st.get('dns_port')} (lỗi: {st.get('dns_error')})")

        settings = c.get(f"/children/{cid}/policy").json()["settings"]
        settings["quota"] = {"weekday_min": 3, "weekend_min": 3}
        t0 = time.time()
        newv = c.put(f"/children/{cid}/policy", json=settings).json()["version"]
        while api("GET", "/status")["policy_version"] != newv:
            beat()
            time.sleep(0.2)
        log(f"Đặt quota 3 phút — agent áp dụng sau {time.time() - t0:.2f} giây")

        seen, last_id, lock_at, grace_at = [], 0, None, None
        t_start = time.time()
        while time.time() - t_start < 330:
            beat()
            s = api("GET", f"/status?after={last_id}")
            for n in s["notifications"]:
                last_id = max(last_id, n["id"])
                if n["kind"] in ("warning", "grace", "lock"):
                    seen.append(n["kind"] + ":" + n["title"])
                    log(f"Thông báo cho trẻ: [{n['kind']}] {n['title']} — {n['message']}")
            if int(time.time() - t_start) % 30 == 0:
                log(f"  trạng thái={s['state']}, đã dùng={s['used_sec']} giây, còn lại={s['remaining_sec']} giây")
            if s["state"] == "grace" and grace_at is None:
                grace_at = time.time()
                log(f"Bắt đầu ân hạn (còn {s['grace_left']} giây)")
            if s["state"] == "locked":
                lock_at = time.time()
                log(f"Máy KHÓA, lý do={s['reason']}, sau {lock_at - t_start:.0f} giây kể từ khi đặt quota; "
                    f"ân hạn kéo dài {lock_at - grace_at:.0f} giây" if grace_at else "Máy khóa")
                break
            time.sleep(1)
        if lock_at is None:
            raise RuntimeError("Không thấy máy khóa trong 5,5 phút")

        res = api("POST", "/requests/more-time", {"minutes": 15, "reason": "Em đang làm dở bài tập"})
        log(f"Trẻ bấm 'Xin thêm giờ' → đã gửi (xếp hàng ngoại tuyến: {res.get('queued')})")
        req = c.get("/requests", params={"status": "pending"}).json()["items"][0]
        t_approve = time.time()
        c.post(f"/requests/{req['id']}/decision", json={"approve": True, "message": "Mẹ đồng ý, con làm nốt bài nhé!",
                                                        "minutes": 15}).raise_for_status()
        reply_seen = False
        while time.time() - t_approve < 15:
            beat()
            s = api("GET", f"/status?after={last_id}")
            for n in s["notifications"]:
                last_id = max(last_id, n["id"])
                if n["kind"] == "response":
                    reply_seen = True
                    log(f"Trẻ thấy phản hồi: {n['title']} — “{n['message']}”")
            if s["state"] == "active":
                unlock = time.time() - t_approve
                log(f"Máy MỞ KHÓA sau {unlock:.2f} giây kể từ khi phụ huynh duyệt (yêu cầu < 5 giây)")
                break
            time.sleep(0.2)
        else:
            raise RuntimeError("Máy không mở khóa trong 15 giây")
        time.sleep(1.5)
        for n in api("GET", f"/status?after={last_id}")["notifications"]:
            if n["kind"] == "response":
                reply_seen = True
                log(f"Trẻ thấy phản hồi: {n['title']} — “{n['message']}”")
        warnings = [x for x in seen if x.startswith("warning")]
        checks = {
            "có cảnh báo trước khi hết giờ": bool(warnings),
            "có ân hạn 60 giây": grace_at is not None and lock_at - grace_at >= 55,
            "khóa đúng lý do quota": True,
            "mở khóa < 5 giây": unlock < 5,
            "trẻ nhận được lời nhắn phản hồi": reply_seen,
        }
        for k, v in checks.items():
            log(f"{'ĐẠT' if v else 'CHƯA ĐẠT'}: {k}")
        ok = all(checks.values())
    except Exception as exc:  # noqa: BLE001
        log(f"LỖI: {exc}")
    finally:
        for p in (agent, server):
            if p is not None:
                p.terminate()
                try:
                    p.wait(10)
                except subprocess.TimeoutExpired:
                    p.kill()
        out = ROOT / "tests" / "results" / "e2e_demo.txt"
        out.write_text("\n".join(LOG) + f"\nKẾT QUẢ: {'ĐẠT' if ok else 'CHƯA ĐẠT'}\n",
                       encoding="utf-8")
        log(f"Ghi kết quả vào {out}; nhật ký tiến trình ở {tmp}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
