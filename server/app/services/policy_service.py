"""Phát hành chính sách có số phiên bản và chữ ký (F4.2, F4.3, F2.4, P2).

Luồng khi phụ huynh bấm Lưu:
1. Kiểm tra dữ liệu (schemas.PolicySettingsIn).
2. Tạo bản ghi Policy mới với version = version cũ + 1.
3. Ghép phần cố định (NT6, bảng phân loại, người đặt luật…) → body, ký Ed25519 trên JSON chuẩn hóa.
4. Ghi nhật ký kiểm toán cho từng phần thay đổi (cũ → mới).
5. Đẩy thông báo "có phiên bản mới" qua WebSocket tới mọi thiết bị của trẻ (áp gần như tức thì);
   heartbeat 60 giây là đường dự phòng.
"""
from __future__ import annotations

import copy
import json

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Child, Device, Parent, Policy
from ..models.core import utcnow
from ..security.signing import PolicySigner
from . import audit
from .categories import load_categories
from .safelist import EMERGENCY_NUMBERS, SAFE_DOMAINS
from .ws_hub import WebSocketHub

ALL_ALLOWED_DAY = "1" * 48


def _day(start_h: float, end_h: float) -> str:
    """Tạo chuỗi 48 ô cho phép từ start_h tới end_h (giờ, bội số 0.5)."""
    s, e = int(start_h * 2), int(end_h * 2)
    return "".join("1" if s <= i < e else "0" for i in range(48))


# Mẫu lịch nhanh (dashboard dùng cùng mẫu này): ngày đi học cho phép 6–7h và 16–21h.
SCHOOL_DAY = "".join(a if a == "1" else b for a, b in zip(_day(6, 7), _day(16, 21)))
WEEKEND_DAY = _day(8, 21)
SCHEDULE_TEMPLATES = {"school_day": SCHOOL_DAY, "weekend": WEEKEND_DAY, "all": ALL_ALLOWED_DAY}

# Chính sách mặc định cho trẻ 6–11 tuổi (F2.4). Lập luận ở docs/QUYET_DINH_THIET_KE.md.
DEFAULT_SETTINGS: dict = {
    "quota": {"weekday_min": 90, "weekend_min": 150},
    # Mặc định không giới hạn khung giờ (chỉ giới hạn tổng thời lượng); phụ huynh chọn mẫu
    # "Ngày đi học"/"Cuối tuần" nếu muốn. Tránh khóa bất ngờ ngay khi vừa ghép đôi.
    "schedule": [ALL_ALLOWED_DAY] * 7,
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
        "school_portals": [],
        "path_block": [],
    },
    "offline": {"expiry_days": 7, "mode": "fail_closed_limited"},
    "eye_break": {"enabled": True, "interval_min": 20},
}


def latest_policy(db: Session, child_id: int) -> Policy | None:
    return db.scalar(select(Policy).where(Policy.child_id == child_id)
                     .order_by(Policy.version.desc()).limit(1))


def policy_settings(policy: Policy | None) -> dict:
    """Trích phần phụ huynh chỉnh được từ body đã ký."""
    if policy is None:
        return copy.deepcopy(DEFAULT_SETTINGS)
    body = json.loads(policy.body_json)
    return {k: body[k] for k in DEFAULT_SETTINGS if k in body}


def allow_subject(settings: dict, subject: str) -> bool:
    """Bố mẹ đồng ý "bị chặn nhầm": mở đúng thứ con báo. Trả True nếu luật có thay đổi.

    Con báo được cả ứng dụng lẫn trang web, và hai loại nằm ở hai danh sách khác nhau.
    """
    if subject.endswith(".exe"):
        apps = settings["apps"]
        kept = [r for r in apps["block"] if r["name"] != subject]
        if len(kept) < len(apps["block"]):
            apps["block"] = kept
        elif all(r["name"] != subject for r in apps["allow"]):
            apps["allow"].append({"name": subject, "sha256": None, "group": None, "reason": ""})  # hết giờ của nhóm
        else:
            return False
        return True
    web = settings["web"]
    if subject in web["allow"]:
        return False
    web["allow"].append(subject)
    web["block"] = [x for x in web["block"] if x != subject]
    return True


def envelope(policy: Policy) -> dict:
    """Gói gửi xuống agent: nội dung + chữ ký."""
    return {"body": json.loads(policy.body_json), "signature": policy.signature}


def _build_body(child: Child, parent: Parent, settings: dict, version: int, policy_id: int) -> dict:
    body = copy.deepcopy(settings)
    body.update({
        "policy_id": policy_id,
        "child_id": child.id,
        "version": version,
        "issued_at": utcnow().isoformat(timespec="seconds") + "Z",
        "timezone_offset_min": 420,  # Giờ Việt Nam (UTC+7)
        "rule_owner": parent.display_name,
        "safe_domains": list(SAFE_DOMAINS),
        "emergency_numbers": [list(x) for x in EMERGENCY_NUMBERS],
        "domain_categories": load_categories(),
        "pause_until": (parent.pause_until.isoformat(timespec="seconds") + "Z")
        if parent.pause_until and parent.pause_until > utcnow() else None,
    })
    return body


_SECTION_ACTIONS = {"quota": "policy.quota", "schedule": "policy.schedule", "web": "policy.web",
                    "apps": "policy.apps", "app_groups": "policy.apps", "offline": "policy.update",
                    "eye_break": "policy.update"}


def publish_policy(db: Session, *, signer: PolicySigner, hub: WebSocketHub | None, child: Child,
                   parent: Parent, settings: dict, ip: str = "", actor: str = "parent") -> Policy:
    """Tạo phiên bản chính sách mới, ký, ghi kiểm toán, thông báo thiết bị. Trả về Policy."""
    prev = latest_policy(db, child.id)
    old_settings = policy_settings(prev) if prev else None
    max_ver = db.scalar(select(func.max(Policy.version)).where(Policy.child_id == child.id)) or 0
    version = max_ver + 1
    row = Policy(child_id=child.id, version=version, body_json="{}", signature="",
                 created_by=parent.id)
    db.add(row)
    db.flush()  # lấy row.id làm policy_id
    body = _build_body(child, parent, settings, version, row.id)
    row.body_json = json.dumps(body, ensure_ascii=False, sort_keys=True)
    row.signature = signer.sign(body)

    if old_settings is not None:
        for section, action in _SECTION_ACTIONS.items():
            if old_settings.get(section) != settings.get(section):
                audit.record(db, actor_type=actor, actor_id=parent.id, parent_id=parent.id,
                             child_id=child.id, ip=ip, action=action, target=f"policy:{section}",
                             old=old_settings.get(section), new=settings.get(section), commit=False)
    db.commit()

    if hub is not None:
        for dev in db.scalars(select(Device).where(Device.child_id == child.id, Device.revoked.is_(False))):
            hub.notify(dev.id, {"type": "policy_update", "version": version})
    return row


def republish_all(db: Session, signer: PolicySigner, hub: WebSocketHub | None, parent: Parent,
                  ip: str = "", actor: str = "parent") -> None:
    """Phát hành lại chính sách của mọi trẻ (dùng khi bật/tắt 'tạm nghỉ của phụ huynh')."""
    for child in parent.children:
        publish_policy(db, signer=signer, hub=hub, child=child, parent=parent,
                       settings=policy_settings(latest_policy(db, child.id)), ip=ip, actor=actor)
