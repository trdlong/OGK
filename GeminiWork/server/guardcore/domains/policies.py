"""Policies domain: strict Pydantic validation, NT6 un-blockable guarantee, Ed25519 publish & live simulator."""
from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth_guards import owned_kid, peer_ip, require_parent
from ..catalog import CATEGORY_META, NT6_SAFE_DOMAINS, is_nt6_protected, normalize_domain
from ..database import db_dependency
from ..policy_store import extract_config, latest_signed_policy, publish_signed_policy, simulate_domain_check
from ..runtime_ctx import CoreRuntime, get_runtime
from ..schema_models import Account, PairedDevice

router = APIRouter(prefix="/policies", tags=["policies"])

_APP_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9 ._()\-]{0,79}$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_REQUIRED_CATS = frozenset(CATEGORY_META.keys())


class StrictDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")


class QuotaDTO(StrictDTO):
    weekday_min: int = Field(ge=0, le=1440)
    weekend_min: int = Field(ge=0, le=1440)


class AppRuleDTO(StrictDTO):
    name: str = Field(min_length=1, max_length=80)
    sha256: str | None = None
    group: str | None = Field(default=None, max_length=30)
    reason: str = Field(default="", max_length=120)

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        s = v.strip().lower()
        if not s or not _APP_NAME_RE.match(s):
            raise ValueError(f"Tên ứng dụng không hợp lệ: {v}")
        return s

    @field_validator("sha256")
    @classmethod
    def _sha(cls, v: str | None) -> str | None:
        if v in (None, ""):
            return None
        s = v.strip().lower()
        if not _SHA256_RE.match(s):
            raise ValueError("Mã SHA-256 phải gồm đúng 64 ký tự hex.")
        return s


class AppGroupDTO(StrictDTO):
    budget_min: int | None = Field(default=None, ge=0, le=1440)


class AppsSectionDTO(StrictDTO):
    block: list[AppRuleDTO] = Field(default_factory=list, max_length=200)
    allow: list[AppRuleDTO] = Field(default_factory=list, max_length=200)
    assign: list[AppRuleDTO] = Field(default_factory=list, max_length=300)


class WebSectionDTO(StrictDTO):
    categories: dict[str, str]
    allow: list[str] = Field(default_factory=list, max_length=500)
    block: list[str] = Field(default_factory=list, max_length=500)
    safesearch: bool = True
    school_portals: list[str] = Field(default_factory=list, max_length=50)
    path_block: list[str] = Field(default_factory=list, max_length=200)

    @field_validator("allow", "block", "school_portals")
    @classmethod
    def _doms(cls, vals: list[str]) -> list[str]:
        out: list[str] = []
        for raw in vals:
            d = normalize_domain(raw)
            if d not in out:
                out.append(d)
        return out

    @field_validator("path_block")
    @classmethod
    def _paths(cls, vals: list[str]) -> list[str]:
        out: list[str] = []
        for raw in vals:
            s = raw.strip().lower()
            for pref in ("http://", "https://"):
                if s.startswith(pref):
                    s = s[len(pref):]
            dom, sep, rest = s.partition("/")
            clean_p = rest.split("?")[0].split("#")[0].strip("/")
            if not sep or not clean_p:
                raise ValueError(f"Luật đường dẫn cần dạng domain/path: {raw}")
            norm_d = normalize_domain(dom)
            if is_nt6_protected(norm_d):
                raise ValueError(f"Không thể chặn trang an toàn NT6: {norm_d}")
            item = f"{norm_d}/{clean_p}"
            if item not in out:
                out.append(item)
        return out

    @field_validator("categories")
    @classmethod
    def _cats(cls, v: dict[str, str]) -> dict[str, str]:
        if set(v.keys()) != _REQUIRED_CATS:
            raise ValueError("Phải cấu hình đầy đủ 6 nhóm website.")
        for k, act in v.items():
            if act not in ("allow", "block", "budget"):
                raise ValueError(f"Hành động không hợp lệ cho nhóm {k}: {act}")
        if v.get("inappropriate") != "block":
            raise ValueError("Nhóm 'không phù hợp lứa tuổi' luôn bắt buộc chặn.")
        return v

    @model_validator(mode="after")
    def _guard_nt6(self) -> WebSectionDTO:
        for d in self.block:
            if is_nt6_protected(d):
                raise ValueError(f"Không thể chặn trang an toàn bắt buộc NT6: {d}")
        allow_s = set(self.allow)
        self.block = [d for d in self.block if d not in allow_s]
        return self


class OfflineDTO(StrictDTO):
    expiry_days: int = Field(default=7, ge=1, le=60)
    mode: str = Field(default="fail_closed_limited")

    @field_validator("mode")
    @classmethod
    def _mode(cls, v: str) -> str:
        if v not in ("fail_closed_limited", "fail_open"):
            raise ValueError("Chế độ ngoại tuyến không hợp lệ.")
        return v


class EyeBreakDTO(StrictDTO):
    enabled: bool = True
    interval_min: int = Field(default=20, ge=10, le=120)


class PolicyConfigDTO(StrictDTO):
    quota: QuotaDTO
    schedule: list[str] = Field(min_length=7, max_length=7)
    app_groups: dict[str, AppGroupDTO]
    apps: AppsSectionDTO
    web: WebSectionDTO
    offline: OfflineDTO = Field(default_factory=OfflineDTO)
    eye_break: EyeBreakDTO = Field(default_factory=EyeBreakDTO)

    @field_validator("schedule")
    @classmethod
    def _sched(cls, v: list[str]) -> list[str]:
        for row in v:
            if len(row) != 48 or set(row) - {"0", "1"}:
                raise ValueError("Mỗi ngày trong lịch 7×48 phải gồm đúng 48 ký tự 0 hoặc 1.")
        return v


class DomainSimDTO(StrictDTO):
    domain: str = Field(min_length=1, max_length=253)


@router.get("/{kid_id}")
def get_policy(
    kid_id: int,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    kid = owned_kid(db, guardian, kid_id)
    pol = latest_signed_policy(db, kid.id)
    devs = list(
        db.scalars(select(PairedDevice).where(PairedDevice.kid_id == kid.id, PairedDevice.revoked.is_(False)))
    )
    return {
        "version": pol.version if pol else 0,
        "signature_preview": (pol.signature_b64[:24] + "…") if pol else "",
        "public_key": core.signer.public_key_b64(),
        "config": extract_config(pol),
        "nt6_safe_domains": list(NT6_SAFE_DOMAINS),
        "devices": [
            {
                "id": d.id,
                "label": d.label,
                "online": core.broker.device_online(d.id),
                "acked_policy_ver": d.acked_policy_ver,
            }
            for d in devs
        ],
    }


@router.put("/{kid_id}")
def update_policy(
    kid_id: int,
    dto: PolicyConfigDTO,
    request: Request,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
    core: CoreRuntime = Depends(get_runtime),
):
    kid = owned_kid(db, guardian, kid_id)
    pol = publish_signed_policy(
        db,
        signer=core.signer,
        broker=core.broker,
        kid=kid,
        guardian=guardian,
        config=dto.model_dump(),
        ip=peer_ip(request),
        tz_offset_min=core.settings.tz_offset_min,
    )
    core.broker.notify_parent(guardian.id, "policy_updated", {"kid_id": kid.id, "version": pol.version})
    return {
        "version": pol.version,
        "signature_preview": pol.signature_b64[:24] + "…",
        "message": f"Đã phát hành & ký số Ed25519 phiên bản v{pol.version}.",
    }


@router.post("/{kid_id}/simulate-domain")
def simulate_domain(
    kid_id: int,
    dto: DomainSimDTO,
    guardian: Account = Depends(require_parent),
    db: Session = Depends(db_dependency),
):
    kid = owned_kid(db, guardian, kid_id)
    cfg = extract_config(latest_signed_policy(db, kid.id))
    try:
        return simulate_domain_check(cfg, dto.domain, guardian.full_name)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
