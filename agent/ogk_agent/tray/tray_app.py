"""Tray UI — giao diện cho trẻ, chạy trong phiên người dùng với quyền của trẻ (mục 3, 8.3, NT1, NT3).

- Biểu tượng khay LUÔN hiện khi agent chạy; màu theo trạng thái (STATE_COLORS — xanh dương: bình thường,
  vàng: đang ân hạn sắp khóa, đỏ: máy đang tạm nghỉ/khóa, xám: tạm tắt kiểm soát/chưa ghép đôi/mất kết
  nối). Không có nút "Thoát" để tránh vô tình
  tắt; nếu tiến trình Tray bị tắt, agent sẽ mở lại (F5.9).
- Mỗi 5 giây gửi "nhịp tim" cho agent: biểu tượng đang hiện, thời gian không thao tác
  (GetLastInputInfo — CHỈ là thời điểm thao tác cuối, không đọc phím), phiên có bị khóa không,
  lớp phủ khóa có đang hiện không.
- Mỗi giây hỏi trạng thái và thông báo mới để mở cửa sổ phù hợp (cảnh báo, ân hạn, khóa, chặn, phản hồi).
- "Màn hình của em" (windows/home.py): trang chính của trẻ. Chế độ dev tự mở ở mép phải màn hình để demo cạnh
  dashboard; máy thật mở bằng cách nhấp biểu tượng hoặc menu khay.
Không có chức năng chụp màn hình, đọc tiêu đề cửa sổ hay bắt phím nào trong gói này.
"""
from __future__ import annotations

import ctypes
import json
import logging
import os
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from ctypes import wintypes
from pathlib import Path

import customtkinter as ctk
import pystray
from PIL import Image, ImageDraw

from ..platform.base import query_session_locked
from . import theme
from .windows.about import AboutWindow, PairWindow
from .windows.block import BlockWindow
from .windows.home import ChildHomeWindow
from .windows.lock import LockOverlay
from .windows.request import MoreTimeWindow, ResponseWindow, WrongBlockWindow
from .windows.warning import GraceWindow, WarningWindow

log = logging.getLogger("ogk.tray")

STATE_COLORS = {"active": theme.PRIMARY, "grace": theme.SUN, "locked": theme.CORAL, "paused": "#8A9A9E",
                "unpaired": "#8A9A9E", "offline": "#8A9A9E"}
ICON_FILES = {theme.PRIMARY: "tray_normal.png", theme.SUN: "tray_yellow.png", theme.CORAL: "tray_red.png",
              "#8A9A9E": "tray_grey.png"}
APP_ID = "OGK.Tray"  # để thanh tác vụ hiện logo OGK thay vì gộp vào biểu tượng Python


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def idle_seconds() -> float:
    """Số giây kể từ lần thao tác chuột/bàn phím cuối (GetLastInputInfo — không đọc nội dung phím)."""
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
        return 0.0
    # Hai số đếm 32 bit quay về 0 sau 49,7 ngày (và ctypes đọc GetTickCount thành số âm sau 24,8 ngày) → trừ theo modulo
    return ((ctypes.windll.kernel32.GetTickCount() - lii.dwTime) & 0xFFFFFFFF) / 1000.0


def current_session_id() -> int:
    sid = ctypes.c_ulong()
    ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(sid))
    return sid.value


def make_icon(color: str, size: int = 64) -> Image.Image:
    """Biểu tượng khay: con cú OGK, màu thân theo trạng thái. Thiếu tệp hình thì tự vẽ mặt tròn, để luôn có biểu tượng (F5.9)."""
    ready = theme.brand_image(ICON_FILES.get(color, "tray_normal.png"))
    if ready is not None:
        return ready.resize((size, size), Image.LANCZOS)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((4, 4, size - 4, size - 4), fill=color)
    d.ellipse((20, 22, 27, 29), fill="#FFFFFF")
    d.ellipse((37, 22, 44, 29), fill="#FFFFFF")
    d.arc((20, 28, 44, 48), start=20, end=160, fill="#FFFFFF", width=4)
    return img


class LocalClient:
    """Gọi API cục bộ của agent tại 127.0.0.1 với token đọc từ tệp tray_token."""

    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.port = None
        self.token = None

    def _load(self) -> bool:
        try:
            info = json.loads((self.data_dir / "ipc" / "tray_token").read_text(encoding="utf-8"))
            self.port, self.token = info["port"], info["token"]
            return True
        except (OSError, ValueError, KeyError):
            return False

    def call(self, method: str, path: str, body: dict | None = None, timeout: float = 5):
        if self.token is None and not self._load():
            raise ConnectionError("Agent chưa chạy")
        data = json.dumps(body or {}).encode() if method == "POST" else None
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=data, method=method,
                                     headers={"X-OGK-Token": self.token, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 401:
                self.token = None  # agent khởi động lại → token mới
            try:
                return json.loads(e.read().decode("utf-8")) | {"_status": e.code}
            except ValueError:
                return {"_status": e.code}
        except (urllib.error.URLError, OSError) as e:
            self.token = None
            raise ConnectionError(str(e))


class TrayApp:
    def __init__(self, data_dir: Path):
        theme.load_fonts()
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except (AttributeError, OSError):
            pass  # chỉ ảnh hưởng hình trên thanh tác vụ
        ctk.set_appearance_mode("light")
        self.client = LocalClient(data_dir)
        self.root = ctk.CTk()
        self.root.withdraw()
        self.status: dict = {"state": "unpaired", "paired": False}
        self.last_note = 0
        self.lock_overlay: LockOverlay | None = None
        self.lock_dismissed: str | None = None  # chế độ dev: người demo đã đóng cửa sổ khóa giả lập
        self.grace_window: GraceWindow | None = None
        self.warning_window: WarningWindow | None = None
        self.block_windows: dict[str, BlockWindow] = {}  # ứng dụng bị chặn → cửa sổ
        self.site_window: BlockWindow | None = None  # trang web bị chặn: một cửa sổ cho mọi trang
        self.pair_window: PairWindow | None = None
        self.home: ChildHomeWindow | None = None
        # Mỗi loại cửa sổ chỉ mở MỘT bản: bấm lại thì đưa cửa sổ đang mở lên trước, không chồng nhiều cửa sổ
        self.more_time_win: MoreTimeWindow | None = None
        self.wrong_block_win: WrongBlockWindow | None = None
        self.about_win: AboutWindow | None = None
        self.home_auto_opened = False
        self.icon = pystray.Icon("OGK", make_icon(STATE_COLORS["unpaired"]), "OGK", menu=self._menu())
        self._stop = threading.Event()
        self._beat_now = threading.Event()  # lớp phủ vừa mở/đóng: báo agent ngay, không đợi hết 5 giây

    # ---------- menu khay ----------
    def _menu(self):
        item = pystray.MenuItem
        return pystray.Menu(
            item("Mở màn hình của em", lambda: self.ui(self.open_home), default=True),  # nhấp biểu tượng = mở
            item(lambda _i: self._remaining_text(), None, enabled=False),
            item(lambda _i: self.status.get("state_text", "OGK"), None, enabled=False),
            pystray.Menu.SEPARATOR,
            # Ẩn mục chưa dùng được: chưa ghép đôi thì chưa có bố mẹ để gửi/xem; bố mẹ tạm tắt thì không cần xin giờ
            item("Xin thêm giờ…", lambda: self.ui(self.open_more_time), visible=lambda _i: self._can_ask_time()),
            item("Em nghĩ trang này bị chặn nhầm…", lambda: self.ui(lambda: self.open_wrong_block("")),
                 visible=lambda _i: bool(self.status.get("paired"))),
            pystray.Menu.SEPARATOR,
            item("Hôm nay em đã dùng gì", lambda: self.open_child_web("today"),
                 visible=lambda _i: bool(self.status.get("paired"))),
            item("Luật của em và ai đã đổi", lambda: self.open_child_web("rules"),
                 visible=lambda _i: bool(self.status.get("paired"))),
            item("Ứng dụng này ghi nhận gì về em", lambda: self.open_child_web("privacy"),
                 visible=lambda _i: bool(self.status.get("paired"))),
            item("Giới thiệu OGK", lambda: self.ui(self.open_about)),
        )

    def _can_ask_time(self) -> bool:
        s = self.status
        return bool(s.get("paired")) and not s.get("pause_until") and s.get("state") not in ("paused", "offline")

    def _remaining_text(self) -> str:
        s = self.status
        if not s.get("paired"):
            return "Chưa ghép đôi với bố mẹ"
        if s.get("pause_until"):
            hhmm = time.strftime("%H:%M", time.localtime(s["pause_until"]))
            return f"Bố/mẹ đang tạm tắt kiểm soát đến {hhmm}"
        if s.get("expired"):
            return s.get("state_text", "Luật đã hết hạn — em nhắc bố mẹ kiểm tra mạng")
        if s.get("reason") == "override":
            return "Bố mẹ đã mở khóa đến hết hôm nay"
        return f"Còn lại hôm nay: {theme.fmt_minutes(s.get('remaining_sec'))}"

    def ui(self, fn):
        """Chạy hàm giao diện trên luồng Tk (pystray gọi callback từ luồng khác)."""
        self.root.after(0, fn)

    # ---------- hành động ----------
    AGENT_DOWN = {"ok": False, "detail": "OGK chưa sẵn sàng, em thử lại sau ít phút nhé."}

    def send_more_time(self, minutes: int, reason: str) -> dict:
        # Chạy ở luồng nền (windows/common.run_async). Agent không chạy thì báo thật, không giả "đã gửi".
        try:
            return self.client.call("POST", "/requests/more-time", {"minutes": minutes, "reason": reason}, timeout=15)
        except ConnectionError:
            return self.AGENT_DOWN

    def send_wrong_block(self, domain: str, reason: str) -> dict:
        try:
            return self.client.call("POST", "/requests/wrong-block", {"domain": domain, "reason": reason}, timeout=15)
        except ConnectionError:
            return self.AGENT_DOWN

    def open_more_time(self):
        if self.more_time_win is not None and self.more_time_win.exists():
            self.more_time_win.show()
            return
        self.more_time_win = MoreTimeWindow(self.root, self.send_more_time, self.status.get("requests", []))

    def open_wrong_block(self, domain: str):
        if self.wrong_block_win is not None and self.wrong_block_win.exists():
            self.wrong_block_win.show()
            return
        self.wrong_block_win = WrongBlockWindow(self.root, self.send_wrong_block, domain)

    def open_home(self):
        if self.home is None or not self.home.exists():
            self.home = ChildHomeWindow(self.root, demo=self.status.get("mode") == "dev",
                                        on_more_time=self.open_more_time,
                                        on_wrong_block=lambda: self.open_wrong_block(""),
                                        on_web=self.open_child_web, on_pair=self.open_pair)
        self.home.update(self.status)
        self.home.show()

    def open_about(self):
        if self.about_win is not None and self.about_win.win.winfo_exists():
            self.about_win.win.lift()
            return
        self.about_win = AboutWindow(self.root, lambda: self.open_child_web("privacy"))

    def open_child_web(self, page: str):
        try:
            res = self.client.call("POST", "/child-web", {})
        except ConnectionError:
            res = {}
        url = res.get("url")
        if url:
            webbrowser.open(url.replace("child/login?", f"child/login?next={page}&"))
        else:
            self.icon.notify(res.get("detail", "Chưa mở được trang, em thử lại sau nhé."), "OGK")

    def do_pair(self, code: str) -> tuple[bool, str]:
        try:
            res = self.client.call("POST", "/pair", {"code": code}, timeout=20)
        except ConnectionError:
            return False, "Agent chưa chạy."
        if res.get("ok"):
            return True, "Ghép đôi thành công!"
        return False, str(res.get("detail", "Mã không đúng."))

    # ---------- vòng lặp ----------
    def beat_loop(self):
        while not self._stop.is_set():
            try:
                self.client.call("POST", "/tray/beat", {
                    "idle_sec": idle_seconds(),
                    "session_locked": bool(query_session_locked(current_session_id())),
                    "icon_visible": bool(self.icon.visible),
                    "overlay_visible": bool(self.lock_overlay and self.lock_overlay.visible()),
                    "session_id": current_session_id(),
                    "pid": os.getpid()})
            except ConnectionError:
                pass
            self._beat_now.wait(5)
            self._beat_now.clear()

    def poll(self):
        try:
            s = self.client.call("GET", f"/status?after={self.last_note}")
            if "_status" not in s:
                self.status = s
                self._apply_status(s)
        except ConnectionError:
            self.status = dict(self.status, state="offline", state_text="Đang chờ OGK-Agent khởi động…")
        if self.home is not None and self.home.exists():
            self.home.update(self.status)
        self.icon.icon = make_icon(STATE_COLORS.get(self.status.get("state"), theme.PRIMARY))
        self.icon.title = f"OGK — {self._remaining_text()}"
        self.root.after(1000, self.poll)

    def open_pair(self):
        if self.pair_window is None or not self.pair_window.win.winfo_exists():
            self.pair_window = PairWindow(self.root, self.do_pair)
        else:
            self.pair_window.win.deiconify()
            self.pair_window.win.lift()

    def _apply_status(self, s: dict):
        # Chế độ dev: tự mở "Màn hình của em" một lần để người demo đặt cạnh dashboard của bố mẹ
        if s.get("mode") == "dev" and not self.home_auto_opened:
            self.home_auto_opened = True
            self.open_home()
        if not s.get("paired"):
            if self.pair_window is None or not self.pair_window.win.winfo_exists():
                self.pair_window = PairWindow(self.root, self.do_pair)
        if s.get("last_notification_id", self.last_note) < self.last_note:
            # Agent vừa khởi động lại nên đánh số thông báo từ đầu; giữ mốc cũ thì em không thấy thông báo nào nữa
            self.last_note = 0
        for n in s.get("notifications", []):
            self.last_note = max(self.last_note, n["id"])
            self._handle_note(n)
        # Lớp phủ khóa: hiện khi đang khóa, tự mở lại nếu bị đóng.
        # Chế độ dev (một máy vừa là "máy phụ huynh" vừa là "máy của trẻ"): cửa sổ giả lập, đóng thì không bật lại
        # cho tới khi trạng thái khóa thay đổi — để người demo vào được dashboard. OGK_TRAY_FULLSCREEN=1 để quay video.
        demo = s.get("mode") == "dev" and os.environ.get("OGK_TRAY_FULLSCREEN") != "1"
        lock_key = f"{s.get('state')}:{s.get('reason')}"
        if s.get("state") == "locked":
            dismissed = demo and self.lock_dismissed == lock_key
            # demo: chỉ mở lại khi cửa sổ thật sự bị hủy (thu nhỏ thì để yên); máy thật: mở lại nếu bị che/đóng
            gone = self.lock_overlay is None or not (
                self.lock_overlay.win.winfo_exists() if demo else self.lock_overlay.visible())
            if not gone:
                self.lock_overlay.repaint()
            elif not dismissed:
                if self.lock_overlay is not None:
                    self.lock_overlay.close()  # không để hai lớp phủ chồng nhau
                self._clear_notices()
                self.lock_overlay = LockOverlay(self.root, s.get("reason", ""), s.get("reason_text", ""),
                                                s.get("rule_owner", "Bố mẹ"), s.get("emergency_numbers", []),
                                                self.open_more_time, demo=demo,
                                                on_dismiss=lambda: setattr(self, "lock_dismissed", lock_key),
                                                unlock_text=s.get("unlock_text"))
                self.root.after(300, self._beat_now.set)
        else:
            self.lock_dismissed = None
            if self.lock_overlay is not None:
                self.lock_overlay.close()
                self.lock_overlay = None
                self._beat_now.set()
        if s.get("state") == "grace":
            if self.grace_window is None or not self.grace_window.win.winfo_exists():
                self.grace_window = GraceWindow(self.root, lambda: self.status.get("grace_left", 0),
                                                self.open_more_time,
                                                f"{s.get('rule_owner', 'Bố mẹ')} sắp khóa máy."
                                                if s.get("reason") == "parent" else "Hôm nay em đã dùng máy đủ rồi.")
        elif self.grace_window is not None:
            self.grace_window.close()
            self.grace_window = None

    def _minutes_left(self) -> int | None:
        """Số phút tới lúc khóa cho cửa sổ nhắc; None khi không còn trong 10 phút cuối."""
        left = self.status.get("warn_left_sec")
        return max(1, -(-left // 60)) if left is not None and 0 < left <= 600 else None

    def _clear_notices(self):
        """Đóng các lời báo còn mở khi máy khóa: chúng luôn nằm trên cùng nên sẽ đè lên màn khóa và các số khẩn cấp."""
        for w in (self.site_window, self.warning_window, *self.block_windows.values()):
            if w is not None:
                w.close()
        self.site_window = self.warning_window = None
        self.block_windows.clear()

    def _handle_note(self, n: dict):
        kind = n.get("kind")
        if kind in ("blocked_domain", "blocked_app") and self.lock_overlay is not None and self.lock_overlay.visible():
            return  # trình duyệt nằm dưới màn khóa vẫn tự gọi trang bị chặn: em không thấy trang đó nên khỏi báo
        if kind == "warning":
            if self.warning_window is not None:
                self.warning_window.close()  # lời nhắc mới thay lời nhắc cũ, không chồng cửa sổ
            self.warning_window = WarningWindow(self.root, int(n.get("minutes", 5)), self.open_more_time,
                                                self._minutes_left)
        elif kind == "blocked_domain":
            site = (n.get("domain", ""), n.get("message", ""))
            ts, chosen = float(n.get("ts", 0)), bool(n.get("chosen"))
            if self.site_window is not None and self.site_window.is_open():
                self.site_window.add_site(*site, ts, chosen)
            else:
                if self.site_window is not None:
                    self.site_window.close()
                self.site_window = BlockWindow(self.root, kind, *site, self.open_wrong_block, ts, chosen)
        elif kind == "blocked_app":
            subject = n.get("app", "")
            old = self.block_windows.pop(subject, None)
            if old is not None and old.win.winfo_exists():
                self.block_windows[subject] = old  # cửa sổ của ứng dụng này còn đang mở: đưa lên trên, không mở thêm
                old.win.lift()
                return
            self.block_windows[subject] = BlockWindow(self.root, kind, subject, n.get("message", ""),
                                                      self.open_wrong_block)
        elif kind == "response":
            req = n.get("request", {})
            ResponseWindow(self.root, req.get("status") == "approved", req.get("response_message", ""),
                           req.get("kind", "more_time"))
        elif kind in ("info", "eye_break", "lock"):
            try:
                self.icon.notify(n.get("message", ""), n.get("title", "OGK"))
            except Exception:
                pass

    def run(self):
        self.icon.run_detached()
        threading.Thread(target=self.beat_loop, daemon=True, name="tray-beat").start()
        # NT1: thông báo mỗi lần khởi động
        self.root.after(1500, lambda: self.icon.notify("OGK đang chạy để giúp em dùng máy tính hợp lý.", "OGK"))
        self.root.after(200, self.poll)
        try:
            self.root.mainloop()
        finally:
            self._stop.set()
            self._beat_now.set()
            self.icon.stop()
