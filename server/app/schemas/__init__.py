"""Lược đồ Pydantic cho dữ liệu vào/ra của API (kiểm tra kiểu, độ dài, giá trị hợp lệ)."""
from __future__ import annotations

import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from ..services.avatar_service import AVATAR_KINDS, PHOTO

_DOMAIN_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9-]{2,63}$")
_SHA_RE = re.compile(r"^[0-9a-f]{64}$")


def normalize_domain_input(value: str) -> str:
    """Chuẩn hóa tên miền phụ huynh nhập: chữ thường, bỏ http://, bỏ đường dẫn, IDN → punycode."""
    v = value.strip().lower()
    for prefix in ("http://", "https://"):
        if v.startswith(prefix):
            v = v[len(prefix):]
    v = v.split("/")[0].split(":")[0].rstrip(".")
    if v.startswith("*."):
        v = v[2:]
    try:
        v = v.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise ValueError(f"Tên miền không hợp lệ: {value}") from exc
    if not _DOMAIN_RE.match(v):
        raise ValueError(f"Tên miền không hợp lệ: {value}")
    return v


def _text(max_length: int):
    """Chuỗi bắt buộc có chữ: bỏ khoảng trắng hai đầu TRƯỚC khi kiểm độ dài, nên "   " bị từ chối."""
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------- Xác thực ----------
class RegisterIn(Strict):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)
    display_name: _text(60) = "Bố/mẹ"


class LoginIn(Strict):
    email: str = Field(max_length=254)
    password: str = Field(max_length=256)
    totp: str | None = Field(default=None, max_length=10)


class PasswordIn(Strict):
    password: str = Field(max_length=256)


class ChangePasswordIn(Strict):
    old_password: str = Field(max_length=256)
    new_password: str = Field(max_length=256)


class TotpCodeIn(Strict):
    code: str = Field(min_length=6, max_length=8)


# ---------- Trẻ, ghép đôi ----------
class ChildIn(Strict):
    display_name: _text(40)
    birth_year: int | None = Field(default=None, ge=2005, le=2030)
    avatar: str = Field(default="cat", max_length=16)
    avatar_image: str | None = Field(default=None, max_length=300_000)  # data URL; kiểm kỹ ở avatar_service

    @field_validator("avatar")
    @classmethod
    def _known_avatar(cls, v: str) -> str:
        if v != PHOTO and v not in AVATAR_KINDS:
            raise ValueError("Hình đại diện không có trong danh sách")
        return v


class PairingIn(Strict):
    password: str = Field(max_length=256)  # xác thực lại + tạo bản băm gỡ cài đặt (F4.5)
    consent_accepted: bool
    consent_version: str = Field(max_length=20)


# ---------- Chính sách ----------
class QuotaIn(Strict):
    weekday_min: int = Field(ge=0, le=1440)
    weekend_min: int = Field(ge=0, le=1440)


class AppRule(Strict):
    name: str = Field(min_length=1, max_length=80)
    sha256: str | None = None
    group: str | None = Field(default=None, max_length=30)
    reason: str = Field(default="", max_length=120)

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("sha256")
    @classmethod
    def _sha(cls, v: str | None) -> str | None:
        if v in (None, ""):
            return None
        v = v.strip().lower()
        if not _SHA_RE.match(v):
            raise ValueError("SHA-256 phải gồm 64 ký tự hex")
        return v


class AppGroup(Strict):
    budget_min: int | None = Field(default=None, ge=0, le=1440)


class AppsIn(Strict):
    block: list[AppRule] = Field(default_factory=list, max_length=200)
    allow: list[AppRule] = Field(default_factory=list, max_length=200)
    assign: list[AppRule] = Field(default_factory=list, max_length=300)


class WebIn(Strict):
    categories: dict[str, str]
    allow: list[str] = Field(default_factory=list, max_length=500)
    block: list[str] = Field(default_factory=list, max_length=500)
    safesearch: bool = True
    school_portals: list[str] = Field(default_factory=list, max_length=50)
    # F2.8: chặn theo đường dẫn (chỉ có tác dụng với HTTP thường qua proxy tùy chọn), dạng "ten-mien/tien-to"
    path_block: list[str] = Field(default_factory=list, max_length=200)

    @field_validator("path_block")
    @classmethod
    def _paths(cls, values: list[str]) -> list[str]:
        out: list[str] = []
        for v in values:
            raw = v.strip().lower()
            for prefix in ("http://", "https://"):
                if raw.startswith(prefix):
                    raw = raw[len(prefix):]
            domain, sep, path = raw.partition("/")
            if not sep or not path:
                raise ValueError(f"Luật đường dẫn cần dạng ten-mien/duong-dan: {v}")
            item = normalize_domain_input(domain) + "/" + path.split("?")[0].split("#")[0].strip("/")
            if item not in out:
                out.append(item)
        return out

    @field_validator("allow", "block", "school_portals")
    @classmethod
    def _domains(cls, values: list[str]) -> list[str]:
        out: list[str] = []
        for v in values:
            d = normalize_domain_input(v)
            if d not in out:
                out.append(d)
        return out

    @field_validator("categories")
    @classmethod
    def _cats(cls, v: dict[str, str]) -> dict[str, str]:
        allowed_cats = {"education", "entertainment", "social", "games", "inappropriate", "uncategorized"}
        allowed_actions = {"allow", "block", "budget"}
        for cat, action in v.items():
            if cat not in allowed_cats or action not in allowed_actions:
                raise ValueError(f"Nhóm/hành động không hợp lệ: {cat}={action}")
        if v.get("inappropriate", "block") != "block":
            raise ValueError("Nhóm 'không phù hợp lứa tuổi' luôn bị chặn")
        return v


class OfflineIn(Strict):
    expiry_days: int = Field(default=7, ge=1, le=60)
    mode: str = Field(default="fail_closed_limited")

    @field_validator("mode")
    @classmethod
    def _mode(cls, v: str) -> str:
        if v not in ("fail_closed_limited", "fail_open"):
            raise ValueError("mode phải là fail_closed_limited hoặc fail_open")
        return v


class EyeBreakIn(Strict):
    enabled: bool = True
    interval_min: int = Field(default=20, ge=10, le=120)


class PolicySettingsIn(Strict):
    """Phần chính sách phụ huynh chỉnh được trên dashboard."""

    quota: QuotaIn
    schedule: list[str] = Field(min_length=7, max_length=7)
    app_groups: dict[str, AppGroup]
    apps: AppsIn
    web: WebIn
    offline: OfflineIn = Field(default_factory=OfflineIn)
    eye_break: EyeBreakIn = Field(default_factory=EyeBreakIn)

    @field_validator("schedule")
    @classmethod
    def _schedule(cls, v: list[str]) -> list[str]:
        for day in v:
            if len(day) != 48 or set(day) - {"0", "1"}:
                raise ValueError("Mỗi ngày của lịch phải gồm đúng 48 ký tự 0/1 (ô 30 phút)")
        return v


# ---------- Lệnh, yêu cầu, nhiệm vụ ----------
class CommandIn(Strict):
    type: str
    minutes: int = Field(default=15, ge=1, le=240)
    scope: Literal["day", "keep"] = "day"  # unlock: mở đến hết hôm nay, hay chỉ gỡ khóa và giữ giới hạn
    delay_sec: Literal[0, 60] = 0  # lock: khóa liền, hay đếm ngược 60 giây cho con lưu bài

    @field_validator("type")
    @classmethod
    def _type(cls, v: str) -> str:
        if v not in ("lock", "unlock", "add_time"):
            raise ValueError("Lệnh không hợp lệ")
        return v


class RequestDecisionIn(Strict):
    approve: bool
    message: _text(300)  # BẮT BUỘC có lời nhắn phản hồi (NT3)
    minutes: int | None = Field(default=None, ge=1, le=240)


class TaskIn(Strict):
    title: _text(120)
    reward_minutes: int = Field(default=15, ge=1, le=120)


class TaskDecisionIn(Strict):
    approve: bool


class PauseIn(Strict):
    password: str = Field(max_length=256)
    minutes: int = Field(default=120, ge=0, le=120)


class DeleteChildIn(Strict):
    password: str = Field(max_length=256)
    confirm_name: str = Field(max_length=40)


class WipeIn(Strict):
    password: str = Field(max_length=256)
    confirm_text: str = Field(max_length=60)


# ---------- Thiết bị (agent) ----------
class EnrollIn(Strict):
    code: str = Field(min_length=8, max_length=8)
    fingerprint: str = Field(min_length=8, max_length=200)
    device_name: str = Field(default="Máy tính", max_length=80)
    agent_version: str = Field(default="", max_length=20)


class RefreshIn(Strict):
    device_id: str = Field(max_length=36)
    refresh_token: str = Field(max_length=200)


class HeartbeatIn(Strict):
    policy_version: int = Field(ge=0)
    state: str = Field(max_length=16)
    used_today_sec: int = Field(ge=0, le=86400 * 2)
    remaining_sec: int = Field(ge=-86400, le=86400 * 2)
    day: str = Field(max_length=10)
    agent_version: str = Field(default="", max_length=20)
    acked_commands: list[int] = Field(default_factory=list, max_length=100)
    incidents: list[dict] = Field(default_factory=list, max_length=50)


class EventIn(Strict):
    idem_key: str = Field(min_length=8, max_length=64)
    ts: float = Field(ge=0, le=4_102_444_800, allow_inf_nan=False)  # 1970–2100; ngoài khoảng này là dữ liệu hỏng
    type: str
    subject: str = Field(max_length=120)
    duration_sec: int = Field(default=0, ge=0, le=86400)
    policy_id: int | None = None


class EventBatchIn(Strict):
    events: list[EventIn] = Field(max_length=500)


class DeviceRequestIn(Strict):
    kind: str
    minutes: int = Field(default=0, ge=0, le=60)
    subject: str = Field(default="", max_length=120)
    reason: str = Field(default="", max_length=200)

    @field_validator("kind")
    @classmethod
    def _kind(cls, v: str) -> str:
        if v not in ("more_time", "wrong_block"):
            raise ValueError("Loại yêu cầu không hợp lệ")
        return v


class UninstallIn(Strict):
    password: str = Field(max_length=256)


class ChildLoginIn(Strict):
    code: str = Field(min_length=6, max_length=64)
