"""Kiểm soát ứng dụng theo danh sách cho phép/chặn + SHA-256 (F2.1, F2.2, F1.6).

Mỗi 1–2 giây quét tiến trình bằng psutil:
1. Bỏ qua tiến trình hệ thống KHÔNG BAO GIỜ được kết thúc (PROTECTED) và chính agent.
2. Băm SHA-256 tệp thực thi (có cache) → nhận diện ứng dụng kể cả khi bị đổi tên.
3. Luật chặn khớp theo MÃ BĂM hoặc TÊN. Luật cho phép có mã băm thì phải khớp mã băm (chống đổi tên
   game thành "notepad.exe" để lọt danh sách cho phép).
4. Ứng dụng thuộc nhóm hết ngân sách (ví dụ trò chơi quá 45 phút) và không nằm trong danh sách cho
   phép → kết thúc.
5. Khi chặn: kết thúc tiến trình VÀ báo Tray hiện cửa sổ giải thích (lý do + ai đặt luật) — NT4.
Sự kiện chỉ ghi TÊN ứng dụng (không ghi đường dẫn, tham số dòng lệnh hay tiêu đề cửa sổ).
"""
from __future__ import annotations

import logging
import os
from collections.abc import Callable
from dataclasses import dataclass

import psutil

from .hashing import HashCache

log = logging.getLogger("ogk.apps")

# Tiến trình không bao giờ bị kết thúc (thành phần hệ điều hành, công cụ hỗ trợ trẻ tự xử lý sự cố).
# Task Manager nằm ở đây: OGK không vô hiệu hóa Task Manager (danh mục cấm).
PROTECTED = frozenset({
    "system", "system idle process", "registry", "smss.exe", "csrss.exe", "wininit.exe", "winlogon.exe",
    "services.exe", "lsass.exe", "lsaiso.exe", "svchost.exe", "fontdrvhost.exe", "dwm.exe", "explorer.exe",
    "sihost.exe", "taskhostw.exe", "ctfmon.exe", "runtimebroker.exe", "searchhost.exe", "startmenuexperiencehost.exe",
    "shellexperiencehost.exe", "textinputhost.exe", "taskmgr.exe", "logonui.exe", "lockapp.exe", "conhost.exe",
    "audiodg.exe", "spoolsv.exe", "securityhealthservice.exe", "msmpeng.exe", "memory compression",
    "python.exe", "pythonw.exe", "pythonservice.exe", "py.exe", "cmd.exe", "powershell.exe", "pwsh.exe",
    "windowsterminal.exe", "openconsole.exe", "systemsettings.exe", "applicationframehost.exe",
})
# Tiến trình nền phổ biến không phải "ứng dụng trẻ đang dùng" → không ghi sự kiện để báo cáo gọn.
BACKGROUND = frozenset({
    "onedrive.exe", "msedgewebview2.exe", "crashpad_handler.exe", "nvcontainer.exe", "rtkaudusvc64.exe",
    "smartscreen.exe", "searchindexer.exe", "backgroundtaskhost.exe", "widgets.exe", "phoneexperiencehost.exe",
    "gamebar.exe", "useroobebroker.exe", "node.exe", "git.exe", "code.exe", "msedge.exe:background",
})


@dataclass
class AppVerdict:
    action: str          # block | allow | none
    display_name: str    # tên dùng trong sự kiện/thông báo (tên trong luật nếu khớp mã băm)
    group: str | None = None
    reason: str = ""
    by_hash: bool = False  # khớp nhờ mã băm (phát hiện ứng dụng bị đổi tên)


class AppRules:
    """Biên dịch phần `apps` + `app_groups` của chính sách thành bảng tra nhanh."""

    def __init__(self, policy_body: dict):
        apps = policy_body.get("apps", {})
        self.owner = policy_body.get("rule_owner") or "Bố mẹ"
        self.block = apps.get("block", [])
        self.allow = apps.get("allow", [])
        self.assign = apps.get("assign", [])
        self.groups = policy_body.get("app_groups", {})

    @staticmethod
    def _match(rule: dict, name: str, sha: str | None, require_hash: bool) -> str | None:
        """Trả 'hash' nếu khớp mã băm, 'name' nếu khớp tên, None nếu không khớp."""
        rule_sha = (rule.get("sha256") or "").lower()
        if rule_sha and sha and rule_sha == sha:
            return "hash"
        if require_hash and rule_sha:
            return None
        return "name" if rule.get("name", "").lower() == name else None

    def classify(self, name: str, sha: str | None) -> AppVerdict:
        name = name.lower()
        for r in self.block:
            how = self._match(r, name, sha, require_hash=False)
            if how:
                shown = r.get("name") or name
                reason = r.get("reason") or f"{self.owner} đã đặt luật tạm khóa ứng dụng này."
                return AppVerdict("block", shown, r.get("group"), reason, by_hash=(how == "hash"))
        for r in self.allow:
            if self._match(r, name, sha, require_hash=True):
                return AppVerdict("allow", r.get("name") or name, r.get("group"))
        for r in self.assign:
            if self._match(r, name, sha, require_hash=False):
                return AppVerdict("none", r.get("name") or name, r.get("group"))
        return AppVerdict("none", name, None)


class AppController:
    def __init__(self, rules_getter: Callable[[], AppRules], recorder, on_blocked: Callable[[str, str], None],
                 group_exhausted: Callable[[str], bool], hash_cache: HashCache | None = None,
                 process_lister: Callable[[], list[dict]] | None = None,
                 killer: Callable[[int], None] | None = None,
                 enforcement_enabled: Callable[[], bool] = lambda: True):
        self.rules_getter = rules_getter
        self.recorder = recorder
        self.on_blocked = on_blocked
        self.group_exhausted = group_exhausted
        self.hashes = hash_cache or HashCache()
        self.list_processes = process_lister or default_process_lister
        self.kill = killer or default_killer
        self.enforcement_enabled = enforcement_enabled
        self.running: dict[int, tuple[str, float, str | None]] = {}  # pid → (tên, thời điểm thấy, nhóm)
        self._own_pids = {os.getpid(), os.getppid()}

    def scan_once(self, now: float) -> set[str]:
        """Quét một lượt. Trả về tập nhóm ứng dụng đang chạy (để đếm ngân sách nhóm)."""
        rules = self.rules_getter()
        seen: set[int] = set()
        groups: set[str] = set()
        for p in self.list_processes():
            pid, name, exe = p["pid"], (p.get("name") or "").lower(), p.get("exe")
            if pid in self._own_pids or not name:
                continue
            protected = name in PROTECTED
            if protected and _is_system_path(exe):
                continue  # thành phần thật của Windows: không bao giờ đụng tới
            sha = self.hashes.sha256(exe) if exe else None
            verdict = rules.classify(name, sha)
            if protected and not (verdict.action == "block" and verdict.by_hash):
                continue  # tên "được bảo vệ" chỉ bị chặn khi MÃ BĂM khớp luật chặn (game đổi tên thành python.exe)
            if self.enforcement_enabled():
                if verdict.action == "block":
                    self._block(pid, verdict.display_name, verdict.reason)
                    continue
                if (verdict.group and verdict.action != "allow" and self.group_exhausted(verdict.group)):
                    self._block(pid, verdict.display_name,
                                f"Hôm nay em đã dùng hết giờ cho nhóm này. Luật do {rules.owner} đặt.")
                    continue
            if name in BACKGROUND or _is_system_path(exe):
                continue
            seen.add(pid)
            if verdict.group:
                groups.add(verdict.group)
            if pid not in self.running:
                self.running[pid] = (verdict.display_name, now, verdict.group)
                self.recorder.record("app_start", verdict.display_name, 0)
        for pid in list(self.running):
            if pid not in seen:
                shown, started, _g = self.running.pop(pid)
                self.recorder.record("app_stop", shown, int(now - started))
        return groups

    def _block(self, pid: int, shown: str, reason: str) -> None:
        try:
            self.kill(pid)
        except Exception as exc:  # tiến trình đã thoát hoặc không đủ quyền
            log.info("Không kết thúc được %s (%s): %s", shown, pid, exc)
        if pid in self.running:
            self.running.pop(pid)
        self.recorder.record("blocked_app", shown, 0)
        self.on_blocked(shown, reason)

    def flush_all(self, now: float) -> None:
        """Khi agent dừng: ghi app_stop cho mọi ứng dụng đang theo dõi."""
        for pid in list(self.running):
            shown, started, _g = self.running.pop(pid)
            self.recorder.record("app_stop", shown, int(now - started))


def _is_system_path(exe: str | None) -> bool:
    if not exe:
        return True
    root = os.environ.get("SystemRoot", r"C:\Windows").lower()
    low = exe.lower()
    return low.startswith(root + "\\system32") or low.startswith(root + "\\syswow64") or \
        low.startswith(root + "\\systemapps")


def default_process_lister() -> list[dict]:
    out = []
    for p in psutil.process_iter(["pid", "name", "exe"]):
        try:
            out.append({"pid": p.info["pid"], "name": p.info["name"], "exe": p.info["exe"]})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return out


def default_killer(pid: int) -> None:
    proc = psutil.Process(pid)
    proc.kill()
