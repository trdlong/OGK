"""Bật/tắt "demo chặn web thật" trên MỘT máy ở chế độ dev (F2.3, F2.7, NT4) — dùng qua demo_web_on.bat / demo_web_off.bat.

Chế độ dev bình thường chạy bộ lọc DNS ở cổng 5353/15353 và KHÔNG đổi DNS của máy, nên trình duyệt không đi qua
OGK (không chặn được web thật). Công cụ này tạm làm đúng việc của chế độ service, nhưng vẫn giữ cửa sổ
"Màn hình của em (giả lập máy của trẻ)" và màn hình khóa dạng cửa sổ để demo trên một máy:

  on  : kiểm cổng 53/80 còn trống → (UAC, MỘT lần) lưu DNS gốc + trỏ DNS card mạng về 127.0.0.1 + luật tường lửa
        (tools/dns_config.ps1 -Backup -Set) → ghi DNS thượng nguồn cho agent (router, không bị tường lửa chặn).
  off : (UAC) khôi phục DNS gốc + xóa luật tường lửa (dns_config.ps1 -Restore), bỏ thượng nguồn đã ghi.
  status : đang bật hay tắt.

Chỉ PowerShell cấu hình mạng chạy quyền Admin; agent, Tray, trình duyệt vẫn chạy quyền người dùng (Windows không
cấm tiến trình thường mở cổng 53/80 trên 127.0.0.1). Không ẩn gì: cửa sổ UAC và cửa sổ PowerShell đều hiện.
Trạng thái nằm trong .devdata/: dns_backup_demo.json (bản lưu DNS gốc, có thì nghĩa là đang bật),
demo_web_upstream.txt (thượng nguồn cho agent), demo_web_dns.log (nhật ký lệnh PowerShell quyền Admin).
"""
from __future__ import annotations

import base64
import json
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / ".devdata"
BACKUP = DATA / "dns_backup_demo.json"
UPSTREAM = DATA / "demo_web_upstream.txt"
LOG = DATA / "demo_web_dns.log"
SCRIPT = ROOT / "tools" / "dns_config.ps1"


def ps_quote(text: str) -> str:
    """Chuỗi PowerShell trong nháy đơn (nháy đơn bên trong nhân đôi) — an toàn với đường dẫn có dấu, có khoảng trắng."""
    return "'" + str(text).replace("'", "''") + "'"


def elevated_command(switches: str) -> str:
    """Lệnh PowerShell (thường) mở PowerShell quyền Admin chạy dns_config.ps1, chờ xong, trả mã thoát của nó.

    Lệnh bên trong được mã hóa -EncodedCommand (UTF-16LE base64) vì Start-Process nối -ArgumentList bằng dấu cách
    mà không thêm nháy → đường dẫn "C:\\HỌC TẬP\\…" sẽ bị cắt nếu truyền thẳng.
    """
    inner = (f"try {{ & {ps_quote(SCRIPT)} {switches} -BackupFile {ps_quote(BACKUP)} *> {ps_quote(LOG)}; exit 0 }} "
             f"catch {{ $_ | Out-File -Append -Encoding utf8 {ps_quote(LOG)}; exit 1 }}")
    enc = base64.b64encode(inner.encode("utf-16-le")).decode("ascii")
    return ("$p = Start-Process powershell -Verb RunAs -Wait -PassThru "
            f"-ArgumentList '-NoProfile -ExecutionPolicy Bypass -EncodedCommand {enc}'; exit $p.ExitCode")


def run_elevated(switches: str) -> bool:
    DATA.mkdir(exist_ok=True)
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", elevated_command(switches)])
    if LOG.exists():
        print(LOG.read_text(encoding="utf-8", errors="replace").strip())
    return r.returncode == 0


def port_free(port: int) -> bool:
    """Cổng UDP+TCP trên 127.0.0.1 còn trống? (cổng 53 bận mà vẫn trỏ DNS về 127.0.0.1 thì máy mất mạng)."""
    socks = []
    try:
        for kind in (socket.SOCK_DGRAM, socket.SOCK_STREAM):
            s = socket.socket(socket.AF_INET, kind)
            socks.append(s)
            s.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        for s in socks:
            s.close()


def read_upstream() -> str:
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT), "-Upstream",
                        "-BackupFile", str(BACKUP)], capture_output=True, text=True)
    up = r.stdout.strip().splitlines()[-1].strip() if r.stdout.strip() else ""
    return up or "1.1.1.1"


def forget_upstream() -> None:
    """Agent lưu --upstream vào agent_config.json; bỏ đi để lần chạy dev thường sau không dính DNS router cũ."""
    cfg = DATA / "agent_config.json"
    if cfg.exists():
        raw = json.loads(cfg.read_text(encoding="utf-8"))
        if raw.pop("upstream_dns", None) is not None:
            cfg.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    UPSTREAM.unlink(missing_ok=True)


def cmd_on() -> int:
    if not port_free(53):
        print("[LỖI] Cổng 53 trên 127.0.0.1 đang bị chương trình khác dùng (thường là dịch vụ 'Internet Connection Sharing').")
        print("      Kiểm tra: netstat -ano | findstr :53 — chưa đổi gì trên máy.")
        return 2
    if not port_free(80):
        print("[CẢNH BÁO] Cổng 80 đang bận: trang giải thích cho trang HTTP sẽ không hiện; cửa sổ thông báo của OGK vẫn hiện.")
    print("Windows sẽ hỏi quyền Administrator (UAC) để đổi DNS của card mạng — bấm Yes.")
    if not run_elevated("-Backup -Set"):
        print("[LỖI] Không đổi được DNS (từ chối UAC hoặc lỗi PowerShell). Máy giữ nguyên như cũ.")
        return 1
    up = read_upstream()
    UPSTREAM.write_text(up, encoding="ascii")
    print(f"DNS thượng nguồn của agent: {up}")
    return 0


def cmd_off() -> int:
    print("Windows sẽ hỏi quyền Administrator (UAC) để trả DNS về như cũ — bấm Yes.")
    ok = run_elevated("-Restore")
    forget_upstream()
    if not ok:
        print("[LỖI] Chưa trả được DNS. Chạy lại demo_web_off.bat, hoặc vào Settings > Network > DNS chọn Automatic (DHCP).")
        return 1
    print("Đã trả DNS và tường lửa về như cũ.")
    return 0


def cmd_status() -> int:
    print("ĐANG BẬT" if BACKUP.exists() else "ĐANG TẮT")
    return 0


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else "status"
    return {"on": cmd_on, "off": cmd_off, "status": cmd_status}.get(cmd, cmd_status)()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
