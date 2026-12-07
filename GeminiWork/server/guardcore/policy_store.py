"""Versioned Ed25519-signed policy management, presets & live DNS/rule simulator (F1, F2, F4.3, NT6)."""
from __future__ import annotations

import copy
import json

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .catalog import NT6_EMERGENCY_HOTLINES, NT6_SAFE_DOMAINS, domain_catalog_copy, is_nt6_protected, normalize_domain
from .crypto_engine import Ed25519Authority
from .ledger import append_entry
from .realtime import RealtimeBroker
from .schema_models import Account, KidProfile, PairedDevice, SignedPolicy, utc_now


def _mask(start_hour: float, end_hour: float) -> str:
    s, e = int(start_hour * 2), int(end_hour * 2)
    return "".join("1" if s <= i < e else "0" for i in range(48))


def _union(a: str, b: str) -> str:
    return "".join("1" if (x == "1" or y == "1") else "0" for x, y in zip(a, b))


PRESET_PRIMARY_SCHOOL = [
    *[_union(_mask(6.5, 7.5), _mask(16.0, 20.5)) for _ in range(5)],
    *[_mask(8.0, 21.0) for _ in range(2)],
]
PRESET_STUDY_FOCUS = [
    *[_union(_mask(7.5, 11.5), _mask(14.0, 20.5)) for _ in range(5)],
    *[_mask(8.0, 21.5) for _ in range(2)],
]
PRESET_OPEN_WEEK = ["1" * 48 for _ in range(7)]

SCHEDULE_PRESETS: dict[str, dict] = {
    "primary_school": {"label": "Lịch học tiểu học (Sáng sớm & Chiều tối)", "matrix": PRESET_PRIMARY_SCHOOL},
    "study_focus": {"label": "Học trực tuyến cả ngày", "matrix": PRESET_STUDY_FOCUS},
    "open_week": {"label": "Mở linh hoạt 24/7", "matrix": PRESET_OPEN_WEEK},
}

DEFAULT_POLICY_CONFIG: dict = {
    "quota": {"weekday_min": 90, "weekend_min": 150},
    "schedule": copy.deepcopy(PRESET_OPEN_WEEK),
    "app_groups": {
        "education": {"budget_min": None},
        "entertainment": {"budget_min": None},
        "games": {"budget_min": 45},
        "social": {"budget_min": 0},
    },
    "apps": {"block": [], "allow": [], "assign": []},
    "web": {
        "categories": {
            "education": "allow",
            "entertainment": "allow",
            "social": "block",
            "games": "budget",
            "inappropriate": "block",
            "uncategorized": "allow",
        },
        "allow": [],
        "block": [],
        "safesearch": True,
        "school_portals": ["olm.vn"],
        "path_block": [],
    },
    "offline": {"expiry_days": 7, "mode": "fail_closed_limited"},
    "eye_break": {"enabled": True, "interval_min": 20},
}


def _merge_defaults(base: dict, override: dict) -> dict:
    res = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(res.get(k), dict):
            res[k] = _merge_defaults(res[k], v)
        else:
            res[k] = copy.deepcopy(v)
    return res


def latest_signed_policy(db: Session, kid_id: int) -> SignedPolicy | None:
    return db.scalar(
        select(SignedPolicy).where(SignedPolicy.kid_id == kid_id).order_by(SignedPolicy.version.desc()).limit(1)
    )


def extract_config(pol: SignedPolicy | None) -> dict:
    if pol is None:
        return copy.deepcopy(DEFAULT_POLICY_CONFIG)
    raw = json.loads(pol.body_json)
    cfg = {k: raw[k] for k in DEFAULT_POLICY_CONFIG if k in raw}
    merged = _merge_defaults(DEFAULT_POLICY_CONFIG, cfg)
    merged["web"]["categories"]["inappropriate"] = "block"
    return merged


def signed_envelope(pol: SignedPolicy) -> dict:
    return {"body": json.loads(pol.body_json), "signature": pol.signature_b64}


def publish_signed_policy(
    db: Session,
    *,
    signer: Ed25519Authority,
    broker: RealtimeBroker | None,
    kid: KidProfile,
    guardian: Account,
    config: dict,
    actor_kind: str = "parent",
    ip: str = "",
    tz_offset_min: int = 420,
) -> SignedPolicy:
    clean = _merge_defaults(DEFAULT_POLICY_CONFIG, config)
    clean["web"]["categories"]["inappropriate"] = "block"
    now = utc_now()
    pause_iso = (
        guardian.pause_until.isoformat(timespec="seconds") + "Z"
        if guardian.pause_until and guardian.pause_until > now
        else None
    )

    pol: SignedPolicy | None = None
    for _ in range(3):
        prev = latest_signed_policy(db, kid.id)
        next_ver = (prev.version if prev else 0) + 1
        body = {
            "version": next_ver,
            "child_id": kid.id,
            "issued_at": now.isoformat(timespec="seconds") + "Z",
            "rule_owner": guardian.full_name,
            "timezone_offset_min": tz_offset_min,
            "pause_until": pause_iso,
            "safe_domains": list(NT6_SAFE_DOMAINS),
            "emergency_numbers": [{"number": n, "label": l} for n, l in NT6_EMERGENCY_HOTLINES],
            "domain_categories": domain_catalog_copy(),
            **clean,
        }
        sig = signer.sign_payload(body)
        pol = SignedPolicy(
            kid_id=kid.id,
            version=next_ver,
            body_json=json.dumps(body, ensure_ascii=False, sort_keys=True),
            signature_b64=sig,
            created_by=guardian.id,
        )
        db.add(pol)
        try:
            db.commit()
            break
        except IntegrityError:
            db.rollback()
            pol = None

    assert pol is not None
    append_entry(
        db,
        actor_kind=actor_kind,
        actor_ref=guardian.id if actor_kind == "parent" else actor_kind,
        account_id=guardian.id,
        kid_id=kid.id,
        ip=ip,
        event_code="policy.published",
        subject_ref=f"policy:v{pol.version}",
        after={"version": pol.version, "quota": clean["quota"], "safesearch": clean["web"]["safesearch"]},
    )

    if broker is not None:
        devs = list(
            db.scalars(select(PairedDevice).where(PairedDevice.kid_id == kid.id, PairedDevice.revoked.is_(False)))
        )
        env = signed_envelope(pol)
        for d in devs:
            broker.push_to_device(d.id, {"type": "policy_update", "version": pol.version, "policy": env})
    return pol


def simulate_domain_check(config: dict, raw_domain: str, guardian_name: str = "Phụ huynh") -> dict:
    """Interactive DNS simulator for Parent Rules Studio & live defense demo."""
    dom = normalize_domain(raw_domain)
    if is_nt6_protected(dom):
        return {
            "domain": dom,
            "verdict": "allow",
            "layer": "nt6_shield",
            "category": "education",
            "explanation": "Thuộc danh sách an toàn vĩnh viễn NT6 — không bao giờ bị chặn.",
        }
    web = config.get("web", {})
    for sp in web.get("school_portals", []):
        if dom == sp or dom.endswith("." + sp):
            return {
                "domain": dom,
                "verdict": "allow",
                "layer": "school_portal",
                "category": "education",
                "explanation": f"Thuộc cổng trường học ({sp}) được ưu tiên mở.",
            }
    for al in web.get("allow", []):
        if dom == al or dom.endswith("." + al):
            return {
                "domain": dom,
                "verdict": "allow",
                "layer": "parent_allow",
                "category": "custom",
                "explanation": f"{guardian_name} đã thêm vào danh sách Luôn cho phép.",
            }
    for bl in web.get("block", []):
        if dom == bl or dom.endswith("." + bl):
            return {
                "domain": dom,
                "verdict": "block",
                "layer": "parent_block",
                "category": "custom",
                "explanation": f"{guardian_name} đã chặn tên miền {bl}.",
            }
    cat_map = domain_catalog_copy()
    parts = dom.split(".")
    cat = "uncategorized"
    for i in range(len(parts) - 1):
        cand = ".".join(parts[i:])
        if cand in cat_map:
            cat = cat_map[cand]
            break
    action = web.get("categories", {}).get(cat, "allow")
    if cat == "inappropriate" or action == "block":
        return {
            "domain": dom,
            "verdict": "block",
            "layer": "category",
            "category": cat,
            "explanation": f"Bị chặn bởi chính sách nhóm '{cat}' do {guardian_name} cấu hình.",
        }
    if action == "budget":
        return {
            "domain": dom,
            "verdict": "budget",
            "layer": "category_budget",
            "category": cat,
            "explanation": f"Cho phép trong giới hạn ngân sách thời gian của nhóm '{cat}'.",
        }
    return {
        "domain": dom,
        "verdict": "allow",
        "layer": "category",
        "category": cat,
        "explanation": f"Được phép truy cập (nhóm '{cat}').",
    }
