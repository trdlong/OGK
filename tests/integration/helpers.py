"""Tiện ích cho test tích hợp: phụ huynh qua HTTPS thật và agent thật (chế độ dev, không cần Admin)."""
from __future__ import annotations

import time
from pathlib import Path

import httpx

from tests.conftest import PARENT_PW, free_port


class ParentClient:
    """Phụ huynh gọi API qua HTTPS thật (giống dashboard), có cookie + CSRF."""

    def __init__(self, base_url: str, ca_file: Path):
        self.c = httpx.Client(base_url=base_url + "/api/v1", verify=str(ca_file), timeout=15)

    def register(self, email: str = "parent@example.com", name: str = "Mẹ") -> None:
        r = self.c.post("/auth/register", json={"email": email, "password": PARENT_PW, "display_name": name})
        r.raise_for_status()
        self.c.headers["X-CSRF-Token"] = r.json()["csrf_token"]

    def create_child(self, name: str = "Na") -> int:
        r = self.c.post("/children", json={"display_name": name})
        r.raise_for_status()
        return r.json()["id"]

    def pairing_code(self, child_id: int) -> str:
        ver = self.c.get("/meta").json()["consent_version"]
        r = self.c.post(f"/children/{child_id}/pairing",
                        json={"password": PARENT_PW, "consent_accepted": True, "consent_version": ver})
        r.raise_for_status()
        return r.json()["code"]

    def get_policy(self, child_id: int) -> dict:
        return self.c.get(f"/children/{child_id}/policy").json()

    def put_policy(self, child_id: int, settings: dict) -> dict:
        r = self.c.put(f"/children/{child_id}/policy", json=settings)
        r.raise_for_status()
        return r.json()

    def command(self, child_id: int, ctype: str, minutes: int = 15) -> dict:
        r = self.c.post(f"/children/{child_id}/commands", json={"type": ctype, "minutes": minutes})
        r.raise_for_status()
        return r.json()

    def close(self) -> None:
        self.c.close()


def make_agent(server_url: str, data_dir: Path, pin: str, ca_file: Path | None = None, **overrides):
    from ogk_agent.config import AgentConfig
    from ogk_agent.platform.dev_impl import DevPlatform
    from ogk_agent.runtime import AgentRuntime

    cfg = AgentConfig(server_url=server_url, pin_sha256=pin, ca_file=str(ca_file) if ca_file else "",
                      data_dir=str(data_dir), enable_dns=False, enable_apps=False, local_api_port=free_port())
    for k, v in overrides.items():
        setattr(cfg, k, v)
    return AgentRuntime(cfg, DevPlatform(data_dir, launch_tray_enabled=False), tray_required=False)


def wait_until(pred, timeout: float = 10.0, interval: float = 0.05) -> float:
    """Chờ đến khi pred() đúng; trả về số giây đã chờ. Ném AssertionError nếu quá hạn."""
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if pred():
            return time.monotonic() - t0
        time.sleep(interval)
    raise AssertionError(f"Quá {timeout} giây mà điều kiện chưa đạt")
