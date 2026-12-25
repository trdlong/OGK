"""Ghi nhật ký kiểm toán chỉ-thêm (F4.4) và diễn đạt lại cho trẻ đọc (NT5).

Chỉ có hàm `record()` để THÊM. Không có hàm sửa/xóa, không có API sửa/xóa.
"""
from __future__ import annotations

import datetime as dt
import json

from sqlalchemy.orm import Session

from ..models import AuditLog


def _to_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def record(db: Session, *, actor_type: str, actor_id, action: str, parent_id: int | None = None,
           child_id: int | None = None, ip: str = "", target: str = "", old=None, new=None,
           commit: bool = True) -> AuditLog:
    """Thêm một dòng nhật ký: ai (actor), làm gì (action), lúc nào (ts tự động), IP, cũ → mới."""
    row = AuditLog(parent_id=parent_id, child_id=child_id, actor_type=actor_type,
                   actor_id=str(actor_id), ip=ip, action=action, target=target,
                   old_value=_to_text(old), new_value=_to_text(new))
    db.add(row)
    if commit:
        db.commit()
    return row


_WEEKDAYS = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]

_ACTION_TEXT = {
    "policy.quota": "đổi giờ dùng máy mỗi ngày",
    "policy.schedule": "đổi lịch giờ được dùng máy trong tuần",
    "policy.web": "đổi luật về các trang web",
    "policy.apps": "đổi luật về các ứng dụng",
    "policy.update": "cập nhật luật",
    "command.lock": "khóa máy ngay",
    "command.unlock": "mở khóa máy",
    "command.add_time": "cộng thêm giờ",
    "request.approved": "đồng ý yêu cầu của em",
    "request.rejected": "chưa đồng ý yêu cầu của em",
    "task.approved": "duyệt nhiệm vụ và thưởng giờ",
    "pause.start": "tạm tắt kiểm soát",
    "pause.stop": "bật lại kiểm soát",
    "task.rejected": "chưa duyệt nhiệm vụ, em làm lại rồi báo nhé",
    "task.created": "giao một nhiệm vụ mới cho em",
    "task.reported": "báo đã làm xong nhiệm vụ",
    "device.paired": "được ghép đôi với OGK",
    "device.removed": "gỡ máy tính khỏi OGK",
    "device.replaced": "cập nhật lại máy tính của em sau khi OGK được cài lại",
    "device.uninstalled": "gỡ OGK khỏi máy tính của em",
    "child.created": "tạo hồ sơ cho em trên OGK",
    "child.updated": "sửa thông tin hồ sơ của em",
    "child.deleted": "xóa hồ sơ của em",
    "consent.given": "đồng ý cho OGK hỗ trợ máy tính của em",
    "data.wipe": "xóa toàn bộ dữ liệu của em",
    "account.register": "tạo tài khoản phụ huynh",
    "account.password_changed": "đổi mật khẩu",
    "account.totp_enabled": "bật đăng nhập hai bước",
    "account.totp_disabled": "tắt đăng nhập hai bước",
    # Sự cố do máy của em tự báo (F1.5, F5.9, P5, F4.5) — kể lại sự việc, không quy lỗi cho em.
    "incident.clock_tamper": "thấy đồng hồ máy bị chỉnh, nên OGK dùng giờ của máy chủ",
    "incident.agent_self_stop": "tạm dừng OGK vì không hiện được biểu tượng OGK",
    "incident.tray_missing": "thấy biểu tượng OGK bị tắt và mở lại",
    "incident.policy_rejected": "nhận một bộ luật không hợp lệ nên không dùng",
    "incident.policy_expired": "dùng luật cũ quá lâu vì chưa kết nối được máy chủ",
    "incident.admin_user_warning": "thấy em đang dùng tài khoản quản trị (Administrator)",
    "incident.uninstall": "được gỡ OGK bằng mật khẩu của bố mẹ",
    "incident.uninstall_denied": "thấy có người thử gỡ OGK nhưng sai mật khẩu",
}

# Mã chưa có câu riêng: KHÔNG hiện mã thô (vd "task.created") cho trẻ — dùng câu chung theo nhóm (NT5).
_PREFIX_TEXT = {
    "incident.": "ghi nhận một sự cố trên máy",
    "policy.": "cập nhật luật",
    "command.": "gửi một lệnh tới máy tính của em",
    "request.": "trả lời yêu cầu của em",
    "task.": "cập nhật nhiệm vụ của em",
    "device.": "thay đổi máy tính của em trên OGK",
}
_DEFAULT_TEXT = "thay đổi cài đặt OGK"


def action_text(action: str) -> str:
    """Cụm động từ dễ hiểu cho một mã hành động; không bao giờ trả lại mã thô."""
    if action in _ACTION_TEXT:
        return _ACTION_TEXT[action]
    for prefix, text in _PREFIX_TEXT.items():
        if action.startswith(prefix):
            return text
    return _DEFAULT_TEXT


def _quota_phrase(old: str, new: str) -> str | None:
    try:
        o, n = json.loads(old), json.loads(new)
        return (f"giờ chơi ngày thường từ {o['weekday_min']} phút thành {n['weekday_min']} phút, "
                f"cuối tuần từ {o['weekend_min']} phút thành {n['weekend_min']} phút")
    except (ValueError, KeyError, TypeError):
        return None


def friendly_text(row: AuditLog, actor_name: str, tz_offset_min: int = 420) -> str:
    """Câu dễ hiểu cho trẻ, ví dụ: 'Thứ Ba, Mẹ đổi giờ chơi ngày thường từ 60 phút thành 90 phút'."""
    local = row.ts + dt.timedelta(minutes=tz_offset_min)
    day = f"{_WEEKDAYS[local.weekday()]} {local:%d/%m}"
    if row.actor_type == "device":
        who = "Máy tính của em"
    elif row.actor_type == "system":
        who = "OGK"
    elif row.actor_type == "child":
        who = "Em"  # vd trẻ báo đã làm xong nhiệm vụ — trước đây bị ghi nhầm là tên phụ huynh
    else:
        who = actor_name
    if row.action == "policy.quota":
        phrase = _quota_phrase(row.old_value, row.new_value)
        if phrase:
            return f"{day}, {who} đổi {phrase}."
    if row.action == "command.lock" and '"delay_sec": 60' in (row.new_value or ""):
        return f"{day}, {who} khóa máy, có 60 giây cho em lưu bài."
    if row.action == "command.unlock":
        keep = '"scope": "keep"' in (row.new_value or "")
        return f"{day}, {who} mở khóa máy{', giới hạn thời gian vẫn như thường' if keep else ' đến hết hôm nay'}."
    return f"{day}, {who} {action_text(row.action)}."
