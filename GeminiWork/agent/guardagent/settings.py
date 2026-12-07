"""Agent runtime settings with atomic JSON persistence."""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class AgentSettings:
    server_url: str = "https://127.0.0.1:8443"
    spki_pin: str = ""
    ca_bundle: str = ""
    mode: str = "dev"  # dev | service
    state_dir: str = ".agent_state"
    dns_host: str = "127.0.0.1"
    dns_port: int = 15353
    blockpage_port: int = 18080
    ipc_port: int = 47931
    enable_dns: bool = True
    enable_process_guard: bool = True
    enable_http_proxy: bool = False
    http_proxy_port: int = 18899
    upstreams: list[str] = field(default_factory=lambda: ["1.1.1.1", "8.8.8.8"])
    idle_limit_sec: float = 300.0
    clock_drift_sec: float = 120.0
    tray_timeout_sec: float = 15.0
    tray_halt_sec: float = 60.0

    @classmethod
    def load(cls, state_dir: Path) -> AgentSettings:
        cfg_file = state_dir / "settings.json"
        if not cfg_file.exists():
            return cls(state_dir=str(state_dir))
        try:
            raw = json.loads(cfg_file.read_text(encoding="utf-8"))
            valid = {f.name for f in cls.__dataclass_fields__.values()}
            clean = {k: v for k, v in raw.items() if k in valid}
            clean["state_dir"] = str(state_dir)
            return cls(**clean)
        except Exception:
            return cls(state_dir=str(state_dir))

    def save(self) -> None:
        d = Path(self.state_dir)
        d.mkdir(parents=True, exist_ok=True)
        tmp = d / f"settings.{os.getpid()}.tmp"
        tmp.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(d / "settings.json")
