"""Ghép đôi thiết bị, cấp/thu hồi token, lệnh xuống thiết bị (P1, P3, F5.4).

Mã ghép đôi: 8 ký tự từ bảng chữ không gây nhầm lẫn (bỏ 0/O, 1/I/L), hạn 10 phút, dùng một lần,
chỉ lưu SHA-256. Access token 15 phút, refresh token 90 ngày — đều chỉ lưu băm.
"""
from __future__ import annotations

import datetime as dt
import json
import secrets

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..config import Settings
from ..models import AccessToken, Child, Command, Consent, Device, PairingCode, Parent
from ..models.core import utcnow
from ..security.crypto import new_token, sha256_hex
from ..security.passwords import hash_password
from . import audit
from .report_service import is_local_today
from .ws_hub import WebSocketHub

PAIRING_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"

# Chia mục để bố mẹ dễ đọc; dashboard giữ nguyên xuống dòng (.consent-box). Đổi nội dung thì phải tăng
# Settings.consent_version: bản ghi đồng ý cũ gắn với đúng văn bản mà bố mẹ đã đọc.
CONSENT_TEXT = """1. Người đồng ý và phạm vi sử dụng
Tôi là cha, mẹ hoặc người giám hộ hợp pháp của trẻ. Tôi chỉ dùng OGK cho con chưa thành niên trong gia đình, không dùng để theo dõi người trưởng thành hoặc cài trên máy của người khác khi chưa được đồng ý.

2. Mục đích
OGK hỗ trợ quản lý thời gian dùng máy, lọc trang web và ứng dụng theo độ tuổi, và lập báo cáo cho cả bố mẹ và con.

3. OGK ghi những gì
- Hồ sơ của con: tên gọi ở nhà; năm sinh và ảnh đại diện nếu tôi nhập.
- Việc dùng máy: tên ứng dụng, tên miền cấp hai, thời lượng và thời điểm.
- Yêu cầu con gửi và lời nhắn trả lời của tôi.
- Thông tin thiết bị: tên máy, trạng thái kết nối và mã định danh máy đã băm.
- Nhật ký đăng nhập và thay đổi luật, kèm thời điểm và địa chỉ IP.

4. OGK KHÔNG ghi những gì
OGK không đọc tin nhắn, email, tài liệu; không ghi chữ gõ phím, nội dung sao chép; không chụp màn hình; không dùng camera, micro, vị trí; không ghi địa chỉ trang cụ thể hay tiêu đề cửa sổ.

5. Lưu trữ và người được xem
- Dữ liệu lưu trên máy chủ do gia đình tự vận hành. OGK không bán, không chia sẻ dữ liệu cho bên thứ ba.
- Để mở trang web, tên miền được gửi tới máy chủ DNS đã cấu hình, không kèm thông tin về con.
- Chỉ tôi và con xem được báo cáo.
- Dữ liệu sử dụng và nhật ký tự xóa sau 90 ngày. Hồ sơ, luật và bản ghi đồng ý này được giữ đến khi tôi xóa hồ sơ của con.

6. Quyền của con
Con luôn thấy biểu tượng OGK, xem được cùng báo cáo với tôi, biết ai đã đổi luật và lý do bị chặn, được xin thêm giờ và báo chặn nhầm. Trang của Tổng đài bảo vệ trẻ em 111 không bao giờ bị chặn.

7. Quyền của tôi
Tôi có thể xóa toàn bộ dữ liệu sử dụng hoặc xóa hồ sơ của con bất cứ lúc nào. Tôi có thể rút lại sự đồng ý bằng cách gỡ thiết bị, gỡ cài đặt OGK hoặc xóa hồ sơ; khi đó OGK ngừng thu thập dữ liệu trên máy của con.

8. Cam kết của tôi
Trước khi cài, tôi sẽ giải thích cho con biết OGK làm gì và lắng nghe ý kiến của con. Khi tôi đồng ý, OGK lưu lại tài khoản, thời điểm, địa chỉ IP và phiên bản của văn bản này."""


def consent_text_sha256() -> str:
    return sha256_hex(CONSENT_TEXT)


def new_pairing_code() -> str:
    return "".join(secrets.choice(PAIRING_ALPHABET) for _ in range(8))


def normalize_code(code: str) -> str:
    return code.strip().upper().replace("-", "").replace(" ", "")


def create_pairing(db: Session, settings: Settings, parent: Parent, child: Child, password: str,
                   consent_version: str, ip: str) -> tuple[str, PairingCode]:
    """Ghi bản ghi đồng ý rồi phát mã ghép đôi. Trả về (mã rõ, bản ghi)."""
    consent = Consent(parent_id=parent.id, child_id=child.id, consent_version=consent_version,
                      text_sha256=consent_text_sha256(), ip=ip)
    db.add(consent)
    db.flush()
    code = new_pairing_code()
    pc = PairingCode(code_hash=sha256_hex(code), parent_id=parent.id, child_id=child.id,
                     consent_id=consent.id, uninstall_verifier=hash_password(password),
                     expires_at=utcnow() + dt.timedelta(minutes=settings.pairing_minutes))
    db.add(pc)
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, child_id=child.id,
                 ip=ip, action="consent.given", target=f"consent:{consent.id}",
                 new={"version": consent_version, "text_sha256": consent.text_sha256}, commit=False)
    db.commit()
    return code, pc


def issue_tokens(db: Session, settings: Settings, device: Device) -> tuple[str, str, int]:
    """Cấp access token mới + refresh token mới (xoay vòng). Trả (access, refresh, hạn giây)."""
    access = new_token()
    refresh = new_token(48)
    db.add(AccessToken(token_hash=sha256_hex(access), device_id=device.id,
                       expires_at=utcnow() + dt.timedelta(minutes=settings.access_token_minutes)))
    device.refresh_token_hash = sha256_hex(refresh)
    device.refresh_expires_at = utcnow() + dt.timedelta(days=settings.refresh_token_days)
    # dọn access token hết hạn của thiết bị
    db.execute(delete(AccessToken).where(AccessToken.device_id == device.id,
                                         AccessToken.expires_at < utcnow()))
    db.commit()
    return access, refresh, settings.access_token_minutes * 60


def enroll(db: Session, settings: Settings, code: str, fingerprint: str, device_name: str,
           agent_version: str, ip: str) -> tuple[Device, PairingCode]:
    """Đổi mã ghép đôi lấy thiết bị mới. Mã sai/hết hạn/đã dùng → 400 với cùng thông báo."""
    pc = db.scalar(select(PairingCode).where(PairingCode.code_hash == sha256_hex(normalize_code(code))))
    if pc is None or pc.used_at is not None or pc.expires_at < utcnow():
        raise HTTPException(400, "Mã ghép đôi không đúng, đã hết hạn hoặc đã được dùng.")
    pc.used_at = utcnow()
    # Cùng một máy (cùng fingerprint) được ghép lại cho trẻ này (ví dụ cài lại agent) → thu hồi bản ghi cũ để
    # dashboard không hiện thiết bị "ma" và token cũ hết hiệu lực. Fingerprint mã hóa AES-GCM với nonce ngẫu
    # nhiên nên không tra bằng SQL được — duyệt các thiết bị của trẻ (thường chỉ vài máy).
    for old in db.scalars(select(Device).where(Device.child_id == pc.child_id, Device.revoked.is_(False))).all():
        if old.fingerprint == fingerprint:
            revoke_device(db, old)
            audit.record(db, actor_type="system", actor_id="enroll", parent_id=pc.parent_id, child_id=pc.child_id,
                         ip=ip, action="device.replaced", target=f"device:{old.id}", commit=False)
    dev = Device(child_id=pc.child_id, parent_id=pc.parent_id, name=device_name or "Máy tính",
                 fingerprint=fingerprint, agent_version=agent_version, last_seen=utcnow())
    db.add(dev)
    db.flush()
    audit.record(db, actor_type="device", actor_id=dev.id, parent_id=pc.parent_id,
                 child_id=pc.child_id, ip=ip, action="device.paired", target=f"device:{dev.id}",
                 new={"name": dev.name}, commit=False)
    db.commit()
    return dev, pc


def refresh(db: Session, settings: Settings, device_id: str, refresh_token: str) -> tuple[Device, str, str, int]:
    dev = db.get(Device, device_id)
    if dev is None or dev.revoked or dev.refresh_token_hash != sha256_hex(refresh_token):
        raise HTTPException(401, "Refresh token không hợp lệ hoặc thiết bị đã bị thu hồi.")
    if dev.refresh_expires_at is not None and dev.refresh_expires_at < utcnow():
        raise HTTPException(401, "Refresh token đã hết hạn (90 ngày). Hãy ghép đôi lại thiết bị.")
    access, new_refresh, ttl = issue_tokens(db, settings, dev)
    return dev, access, new_refresh, ttl


def revoke_device(db: Session, device: Device) -> None:
    """Thu hồi thiết bị: đánh dấu revoked, xóa mọi access token, vô hiệu refresh token."""
    device.revoked = True
    device.refresh_token_hash = None
    device.refresh_expires_at = None
    db.execute(delete(AccessToken).where(AccessToken.device_id == device.id))
    db.commit()


def send_command(db: Session, hub: WebSocketHub | None, device: Device, ctype: str,
                 payload: dict | None = None) -> Command:
    """Lưu lệnh vào DB rồi đẩy qua WebSocket. Agent bỏ qua lệnh trùng id (idempotent)."""
    cmd = Command(device_id=device.id, type=ctype, payload_json=json.dumps(payload or {}, ensure_ascii=False))
    db.add(cmd)
    db.commit()
    if hub is not None:
        hub.notify(device.id, {"type": "command", "command": command_dict(cmd)})
    return cmd


def command_dict(cmd: Command) -> dict:
    return {"id": cmd.id, "type": cmd.type, "payload": json.loads(cmd.payload_json),
            "created_at": cmd.created_at.isoformat(timespec="seconds") + "Z"}


def pending_commands(db: Session, device: Device) -> list[dict]:
    """Lệnh chưa tới máy. "Mở khóa đến hết hôm nay" và "cộng giờ" chỉ có nghĩa trong ngày bấm: máy tắt tới hôm sau mới
    bật thì bỏ, nếu không con được mở cả ngày hôm sau. "Khóa ngay" vẫn giữ cho tới khi bố mẹ mở."""
    stale = [c for c in db.scalars(select(Command).where(Command.device_id == device.id, Command.status == "pending",
                                                         Command.type.in_(("unlock", "add_time"))))
             if not is_local_today(c.created_at)]
    if stale:
        for c in stale:
            c.status = "expired"
        db.commit()
    rows = db.scalars(select(Command).where(Command.device_id == device.id, Command.status == "pending")
                      .order_by(Command.id).limit(50))
    return [command_dict(c) for c in rows]


def ack_commands(db: Session, device: Device, ids: list[int]) -> None:
    if not ids:
        return
    for cmd in db.scalars(select(Command).where(Command.device_id == device.id, Command.id.in_(ids))):
        if cmd.status != "acked":
            cmd.status = "acked"
            cmd.acked_at = utcnow()
            if cmd.type == "wipe":
                device.pending_wipe = False
    db.commit()


def child_devices(db: Session, child_id: int) -> list[Device]:
    return list(db.scalars(select(Device).where(Device.child_id == child_id, Device.revoked.is_(False))))
