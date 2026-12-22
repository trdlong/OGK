"""Cấu hình agent: địa chỉ server, pin chứng chỉ, cổng DNS, thư mục dữ liệu (mục 2.4).

| Tham số        | dev (console)      | service                  |
|----------------|--------------------|--------------------------|
| data_dir       | .\\.devdata         | C:\\ProgramData\\OGK       |
| dns_port       | 5353               | 53                       |
| block_port     | 8081               | 80 (kèm 443, xem tls_notice_port) |
| local_api_port | 47913              | 47913                    |

Cấu hình lưu ở `<data_dir>/agent_config.json` (không chứa bí mật; token lưu riêng bằng DPAPI).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class AgentConfig:
    mode: str = "dev"
    server_url: str = "https://localhost:8443"
    pin_sha256: str = ""            # SHA-256 SPKI của chứng chỉ máy chủ (F5.3)
    ca_file: str = ""               # CA phòng lab (tùy chọn, kiểm thêm chuỗi chứng chỉ)
    data_dir: str = ".devdata"
    dns_listen: str = "127.0.0.1"
    dns_port: int = 5353
    upstream_dns: list[str] = field(default_factory=lambda: ["1.1.1.1", "8.8.8.8"])
    upstream_timeout: float = 2.0
    block_port: int = 8081
    local_api_port: int = 47913
    tick_seconds: float = 1.0
    app_scan_seconds: float = 2.0
    idle_limit_seconds: int = 300   # F1.3: không thao tác quá 5 phút thì không đếm
    clock_threshold_seconds: int = 120  # F1.5/M6
    tray_beat_timeout: int = 15     # F5.9: mất tín hiệu biểu tượng 15 giây → mở lại Tray
    tray_stop_timeout: int = 60     # F5.9: 60 giây không có biểu tượng → ngừng thu thập và tự dừng
    enable_dns: bool = True
    enable_apps: bool = True
    enable_http_proxy: bool = False  # F2.8 — tùy chọn, mặc định tắt
    http_proxy_port: int = 8899

    @property
    def tls_notice_port(self) -> int:
        """Cổng nghe https của trang bị chặn (NT4). Chỉ có ích khi trang giải thích ở cổng 80 chuẩn; 0 = không mở."""
        return 443 if self.block_port == 80 else 0

    @property
    def data_path(self) -> Path:
        return Path(self.data_dir)

    def save(self) -> None:
        self.data_path.mkdir(parents=True, exist_ok=True)
        (self.data_path / "agent_config.json").write_text(
            json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, data_dir: Path) -> "AgentConfig":
        p = Path(data_dir) / "agent_config.json"
        if not p.exists():
            cfg = cls(data_dir=str(data_dir))
            return cfg
        raw = json.loads(p.read_text(encoding="utf-8"))
        known = {k: v for k, v in raw.items() if k in cls.__dataclass_fields__}
        cfg = cls(**known)
        cfg.data_dir = str(data_dir)
        return cfg
