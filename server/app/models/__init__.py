"""Mô hình dữ liệu OGK-Server (F4.1: 1 phụ huynh : n trẻ : m thiết bị).

Quan hệ chính:
    Parent 1─n Child 1─n Device
    Child 1─n Policy (mỗi lần lưu tạo một phiên bản mới)
    Device 1─n Event, Command; Child 1─n ChildRequest, Task, DailyUsage
    AuditLog: nhật ký chỉ-thêm cho mọi thay đổi (F4.4)
"""
from .core import (  # noqa: F401
    AccessToken,
    AuditLog,
    Child,
    ChildLoginCode,
    ChildRequest,
    Command,
    Consent,
    DailyUsage,
    Device,
    Event,
    EVENT_TYPES,
    PairingCode,
    Parent,
    Policy,
    Task,
    WebSession,
)
