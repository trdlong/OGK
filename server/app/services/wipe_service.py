"""Xóa toàn bộ dữ liệu của một trẻ trên server VÀ trong cache của agent (F3.4).

Trình tự:
1. Server xóa sự kiện, thời lượng theo ngày, yêu cầu, nhiệm vụ, lệnh cũ và ảnh đại diện đã tải lên.
   Nhật ký kiểm toán KHÔNG bị xóa: F4.4 yêu cầu chỉ-thêm; nhật ký ghi hành động của phụ huynh (đổi luật,
   ra lệnh), không chứa dữ liệu sử dụng của trẻ, và tự hết hạn sau 90 ngày.
2. Ghi một dòng kiểm toán "data.wipe" gắn với trẻ để trẻ cũng thấy (NT5).
3. Gửi lệnh `wipe` xuống mọi thiết bị của trẻ và đặt cờ pending_wipe.
4. Agent xóa cache, xác nhận (ack) → cờ pending_wipe về False. Nếu máy trẻ đang tắt, dashboard
   hiện "đang chờ thiết bị xác nhận".
"""
from __future__ import annotations

from sqlalchemy import delete
from sqlalchemy.orm import Session

from ..models import Child, ChildRequest, Command, DailyUsage, Event, Parent, Task
from . import audit, avatar_service, device_service
from .ws_hub import WebSocketHub


def wipe_child_data(db: Session, hub: WebSocketHub | None, parent: Parent, child: Child, ip: str) -> dict:
    counts = {
        "events": db.execute(delete(Event).where(Event.child_id == child.id)).rowcount,
        "daily_usage": db.execute(delete(DailyUsage).where(DailyUsage.child_id == child.id)).rowcount,
        "child_requests": db.execute(delete(ChildRequest).where(ChildRequest.child_id == child.id)).rowcount,
        "tasks": db.execute(delete(Task).where(Task.child_id == child.id)).rowcount,
    }
    avatar_service.remove_photo(child)
    devices = device_service.child_devices(db, child.id)
    for dev in devices:
        db.execute(delete(Command).where(Command.device_id == dev.id))
        dev.used_today_sec = 0
        dev.pending_wipe = True
    audit.record(db, actor_type="parent", actor_id=parent.id, parent_id=parent.id, child_id=child.id,
                 ip=ip, action="data.wipe", target=f"child:{child.id}", new=counts, commit=False)
    db.commit()
    for dev in devices:
        device_service.send_command(db, hub, dev, "wipe", {})
    return {"deleted": counts, "devices_pending": [d.id for d in devices]}
