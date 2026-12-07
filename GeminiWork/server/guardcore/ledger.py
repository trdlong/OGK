"""Append-only SHA-256 hash-chained audit ledger with Vietnamese child-friendly narration (F4.4, NT5)."""
from __future__ import annotations

import datetime as dt
import json
import threading

from sqlalchemy import select
from sqlalchemy.orm import Session

from .crypto_engine import GENESIS_HASH, compute_ledger_hash
from .schema_models import LedgerEntry, utc_now

_ledger_lock = threading.Lock()


def _serialize(val) -> str | None:
    if val is None:
        return None
    if isinstance(val, str):
        return val
    return json.dumps(val, ensure_ascii=False, sort_keys=True)


def append_entry(
    db: Session,
    *,
    actor_kind: str,
    actor_ref: str | int,
    account_id: int | None,
    event_code: str,
    subject_ref: str = "",
    kid_id: int | None = None,
    ip: str = "",
    before=None,
    after=None,
    commit: bool = True,
) -> LedgerEntry:
    with _ledger_lock:
        last = db.scalar(
            select(LedgerEntry.entry_hash)
            .where(LedgerEntry.account_id == account_id)
            .order_by(LedgerEntry.id.desc())
            .limit(1)
        )
        prev = last or GENESIS_HASH
        ts = utc_now().replace(microsecond=0)
        old_s = _serialize(before)
        new_s = _serialize(after)
        eh = compute_ledger_hash(
            prev, ts, account_id, kid_id, actor_kind, str(actor_ref), ip, event_code, subject_ref, old_s, new_s
        )
        row = LedgerEntry(
            ts=ts,
            account_id=account_id,
            kid_id=kid_id,
            actor_kind=actor_kind,
            actor_ref=str(actor_ref),
            ip=ip,
            event_code=event_code,
            subject_ref=subject_ref,
            before_json=old_s,
            after_json=new_s,
            prev_hash=prev,
            entry_hash=eh,
        )
        db.add(row)
        if commit:
            db.commit()
        else:
            db.flush()
        return row


def verify_ledger(db: Session, account_id: int) -> dict:
    rows = list(
        db.scalars(select(LedgerEntry).where(LedgerEntry.account_id == account_id).order_by(LedgerEntry.id.asc()))
    )
    expected = GENESIS_HASH
    for r in rows:
        if r.prev_hash != expected:
            return {"ok": False, "checked": len(rows), "broken_id": r.id}
        calc = compute_ledger_hash(
            r.prev_hash,
            r.ts,
            r.account_id,
            r.kid_id,
            r.actor_kind,
            r.actor_ref,
            r.ip,
            r.event_code,
            r.subject_ref,
            r.before_json,
            r.after_json,
        )
        if r.entry_hash != calc:
            return {"ok": False, "checked": len(rows), "broken_id": r.id}
        expected = r.entry_hash
    return {"ok": True, "checked": len(rows), "broken_id": None}


FRIENDLY_EVENT_VI: dict[str, str] = {
    "account.registered": "tạo tài khoản gia đình",
    "account.login": "đăng nhập bảng điều khiển",
    "account.login_failed": "nhập sai mật khẩu đăng nhập",
    "account.locked": "tạm khóa tài khoản vì nhập sai nhiều lần",
    "account.logout": "đăng xuất",
    "account.password_changed": "đổi mật khẩu và làm mới khóa bảo vệ",
    "account.totp_setup": "khởi tạo mã bảo mật 2 bước (2FA)",
    "account.totp_enabled": "bật bảo mật 2 bước (2FA)",
    "account.totp_disabled": "tắt bảo mật 2 bước (2FA)",
    "kid.created": "tạo hồ sơ đồng hành mới cho em",
    "kid.updated": "cập nhật thông tin hồ sơ của em",
    "kid.deleted": "xóa hồ sơ trẻ",
    "consent.recorded": "xác nhận đồng thuận minh bạch trước khi ghép máy (NT1)",
    "device.enrolled": "ghép đôi máy tính của em với OpenGuard Kids",
    "device.revoked": "hủy ghép đôi máy tính",
    "device.uninstalled": "gỡ cài đặt hợp pháp bằng mật khẩu phụ huynh",
    "policy.published": "cập nhật bộ quy tắc thời gian, ứng dụng hoặc lọc web",
    "directive.lock": "gửi lệnh tạm khóa màn hình ngay",
    "directive.unlock": "gửi lệnh mở khóa màn hình",
    "directive.add_time": "tặng thêm thời gian dùng máy cho em",
    "request.approved": "đồng ý yêu cầu của em",
    "request.rejected": "phản hồi chưa đồng ý yêu cầu của em",
    "quest.created": "giao một nhiệm vụ nhận sao thêm giờ mới",
    "quest.claimed": "báo đã hoàn thành nhiệm vụ",
    "quest.rewarded": "duyệt nhiệm vụ và cộng thêm giờ thưởng cho em",
    "quest.declined": "nhắn em hoàn thiện thêm nhiệm vụ",
    "pause.enabled": "bật chế độ Phụ huynh tạm nghỉ (tạm dừng giới hạn)",
    "pause.disabled": "tắt chế độ Phụ huynh tạm nghỉ (bật lại giới hạn)",
    "data.wiped": "xóa sạch lịch sử sử dụng trên máy chủ và máy tính của em",
    "incident.clock_tamper": "phát hiện đồng hồ hệ thống bị chỉnh lệch bất thường",
    "incident.policy_rejected": "từ chối bản luật sai chữ ký số để bảo vệ máy",
    "incident.tray_missing": "phát hiện biểu tượng khay bị ẩn và tự khôi phục",
    "incident.agent_self_stop": "tự dừng thu thập theo quy tắc F5.9 vì không hiện được biểu tượng",
    "seed.initialized": "khởi tạo dữ liệu mô phỏng cho phòng thực hành",
}


def narrate_for_kid(row: LedgerEntry, guardian_name: str, tz_offset_min: int = 420) -> str:
    local = row.ts + dt.timedelta(minutes=tz_offset_min)
    stamp = local.strftime("%H:%M ngày %d/%m")
    if row.actor_kind == "kid":
        who = "Em"
    elif row.actor_kind in ("device", "system"):
        who = "Hệ thống"
    else:
        who = guardian_name or "Bố mẹ"
    phrase = FRIENDLY_EVENT_VI.get(row.event_code, "cập nhật cài đặt đồng hành")
    extra = ""
    if row.event_code == "directive.add_time" and row.after_json:
        try:
            d = json.loads(row.after_json)
            if "minutes" in d:
                extra = f" (+{d['minutes']} phút)"
        except Exception:
            pass
    return f"{who} đã {phrase}{extra} lúc {stamp}."
