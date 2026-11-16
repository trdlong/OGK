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
    "device.paired": "ghép đôi máy tính của em",
    "device.removed": "gỡ máy tính khỏi OGK",
    "data.wipe": "xóa toàn bộ dữ liệu của em",
}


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
    else:
        who = actor_name
    if row.action == "policy.quota":
        phrase = _quota_phrase(row.old_value, row.new_value)
        if phrase:
            return f"{day}, {who} đổi {phrase}."
    what = _ACTION_TEXT.get(row.action, row.action)
    return f"{day}, {who} {what}."
