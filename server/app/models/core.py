"""Định nghĩa các bảng SQLAlchemy của OGK-Server.

Nguyên tắc tối thiểu dữ liệu (NT2, F3.5): mỗi cột đều có mục đích ghi trong docs/PRIVACY.md.
Trường nhạy cảm (tên hiển thị của trẻ, bí mật TOTP, device fingerprint) dùng EncryptedText
(AES-GCM, F5.5). Token/mã chỉ lưu bản băm SHA-256.
"""
from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db import Base
from ..security.crypto import EncryptedText

# F3.1: tập loại sự kiện được phép — không có loại nào khác được ghi vào bảng events.
EVENT_TYPES = frozenset({
    "app_start", "app_stop", "domain_query", "blocked_app", "blocked_domain",
    "quota_warning", "locked", "unlock_request", "override_granted",
})


def utcnow() -> dt.datetime:
    """Giờ UTC dạng naive (SQLite không lưu múi giờ; toàn hệ thống quy ước UTC)."""
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def new_uuid() -> str:
    return str(uuid.uuid4())


class Parent(Base):
    """Tài khoản phụ huynh (vai trò parent) hoặc quản trị (admin)."""

    __tablename__ = "parents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(60), default="Bố/mẹ")
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(16), default="parent")  # parent | admin
    totp_secret: Mapped[str | None] = mapped_column(EncryptedText, nullable=True)
    totp_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    failed_logins: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    pause_until: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)  # F4.6
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)

    children: Mapped[list[Child]] = relationship(back_populates="parent", cascade="all, delete-orphan")


class WebSession(Base):
    """Phiên đăng nhập lưu phía máy chủ (F5.2). Cookie chỉ mang mã phiên ngẫu nhiên."""

    __tablename__ = "sessions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    role: Mapped[str] = mapped_column(String(16))  # parent | admin | child-view
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("parents.id", ondelete="CASCADE"), nullable=True)
    child_id: Mapped[int | None] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"), nullable=True)
    csrf_token: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)


class Child(Base):
    """Hồ sơ trẻ. Tên hiển thị được mã hóa AES-GCM."""

    __tablename__ = "children"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("parents.id", ondelete="CASCADE"), index=True)
    display_name: Mapped[str] = mapped_column(EncryptedText)
    birth_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    avatar: Mapped[str] = mapped_column(String(16), default="cat")  # tên hình có sẵn, hoặc "photo"
    avatar_image: Mapped[str | None] = mapped_column(EncryptedText, nullable=True)  # ảnh tải lên (avatar_service)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)

    parent: Mapped[Parent] = relationship(back_populates="children")
    devices: Mapped[list[Device]] = relationship(back_populates="child", cascade="all, delete-orphan")


class Device(Base):
    """Thiết bị (máy tính của trẻ) đã ghép đôi."""

    __tablename__ = "devices"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    child_id: Mapped[int] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"), index=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("parents.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80), default="Máy tính")
    fingerprint: Mapped[str] = mapped_column(EncryptedText)
    refresh_token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    refresh_expires_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)  # F5.4: 90 ngày
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    last_seen: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    policy_version_ack: Mapped[int] = mapped_column(Integer, default=0)
    state: Mapped[str] = mapped_column(String(16), default="unknown")  # active | locked | grace | paused
    used_today_sec: Mapped[int] = mapped_column(Integer, default=0)
    remaining_sec: Mapped[int] = mapped_column(Integer, default=0)
    agent_version: Mapped[str] = mapped_column(String(20), default="")
    pending_wipe: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)

    child: Mapped[Child] = relationship(back_populates="devices")


class AccessToken(Base):
    """Access token ngắn hạn (15 phút) của thiết bị — chỉ lưu băm (F5.4)."""

    __tablename__ = "access_tokens"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime)


class Consent(Base):
    """Bản ghi sự đồng ý của cha mẹ (Luật 91/2025/QH15 Điều 24; trước đây NĐ 13/2023) — tạo trước khi phát mã ghép đôi (P1)."""

    __tablename__ = "consents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("parents.id", ondelete="CASCADE"), index=True)
    child_id: Mapped[int] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"), index=True)
    consent_version: Mapped[str] = mapped_column(String(20))
    text_sha256: Mapped[str] = mapped_column(String(64))
    ip: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)


class PairingCode(Base):
    """Mã ghép đôi 8 ký tự, hạn 10 phút, dùng một lần (P1). Chỉ lưu băm."""

    __tablename__ = "pairing_codes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("parents.id", ondelete="CASCADE"))
    child_id: Mapped[int] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"))
    consent_id: Mapped[int] = mapped_column(ForeignKey("consents.id", ondelete="CASCADE"))
    uninstall_verifier: Mapped[str] = mapped_column(String(255))  # Argon2id của mật khẩu phụ huynh (F4.5)
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime)
    used_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)


class Policy(Base):
    """Một phiên bản chính sách của một trẻ, kèm chữ ký Ed25519 (F4.3)."""

    __tablename__ = "policies"
    __table_args__ = (UniqueConstraint("child_id", "version"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    child_id: Mapped[int] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    body_json: Mapped[str] = mapped_column(Text)
    signature: Mapped[str] = mapped_column(String(128))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("parents.id", ondelete="SET NULL"), nullable=True)


class Event(Base):
    """Sự kiện sử dụng (F3.1) — ĐÚNG 7 cột dữ liệu + khóa kỹ thuật id + idem_key.

    Test tests/unit/test_server_security.py::test_event_schema_has_exactly_seven_data_columns khẳng định không có cột thừa.
    """

    __tablename__ = "events"
    __table_args__ = (Index("ix_events_child_ts", "child_id", "ts"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    idem_key: Mapped[str] = mapped_column(String(64), unique=True)
    ts: Mapped[dt.datetime] = mapped_column(DateTime, index=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"))
    child_id: Mapped[int] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"))
    type: Mapped[str] = mapped_column(String(20))
    subject: Mapped[str] = mapped_column(String(120))
    duration_sec: Mapped[int] = mapped_column(Integer, default=0)
    policy_id: Mapped[int | None] = mapped_column(Integer, nullable=True)


class DailyUsage(Base):
    """Tổng thời gian dùng máy theo ngày (từ heartbeat) — dùng cho biểu đồ ngày/tuần (F3.2)."""

    __tablename__ = "daily_usage"
    __table_args__ = (UniqueConstraint("device_id", "day"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    child_id: Mapped[int] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"), index=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"))
    day: Mapped[str] = mapped_column(String(10))  # YYYY-MM-DD theo giờ tin cậy của agent
    used_sec: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)


class Command(Base):
    """Lệnh gửi xuống thiết bị: lock, unlock, add_time, wipe, policy_update (P3)."""

    __tablename__ = "commands"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(20))
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(12), default="pending")  # pending | acked | expired
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)
    acked_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)


class ChildRequest(Base):
    """Yêu cầu của trẻ: xin thêm giờ hoặc báo chặn nhầm (NT3). Bắt buộc có phản hồi."""

    __tablename__ = "child_requests"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    child_id: Mapped[int] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"), index=True)
    device_id: Mapped[str | None] = mapped_column(ForeignKey("devices.id", ondelete="SET NULL"), nullable=True)
    kind: Mapped[str] = mapped_column(String(16))  # more_time | wrong_block
    minutes: Mapped[int] = mapped_column(Integer, default=0)
    subject: Mapped[str] = mapped_column(String(120), default="")  # tên miền cấp hai / tên ứng dụng
    reason: Mapped[str] = mapped_column(String(200), default="")
    status: Mapped[str] = mapped_column(String(12), default="pending")  # pending | approved | rejected
    response_message: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)
    responded_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)


class Task(Base):
    """Nhiệm vụ thưởng giờ (F1.7)."""

    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    child_id: Mapped[int] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(120))
    reward_minutes: Mapped[int] = mapped_column(Integer, default=15)
    status: Mapped[str] = mapped_column(String(16), default="assigned")  # assigned | reported | approved | rejected
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)
    reported_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    decided_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)


class ChildLoginCode(Base):
    """Mã đăng nhập ngắn hạn (2 phút) do agent xin cho trẻ mở trang web child-view (mục 8.3)."""

    __tablename__ = "child_login_codes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code_hash: Mapped[str] = mapped_column(String(64), unique=True)
    child_id: Mapped[int] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"))
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime)
    used: Mapped[bool] = mapped_column(Boolean, default=False)


class AuditLog(Base):
    """Nhật ký kiểm toán chỉ-thêm (F4.4): ai, lúc nào, IP nào, giá trị cũ → mới.

    Không có API sửa/xóa. Sự cố hệ thống (clock_tamper, agent tự dừng, chính sách bị từ chối,
    gỡ cài đặt, tạm nghỉ) cũng ghi ở đây thay vì bảng events.
    """

    __tablename__ = "audit_log"
    __table_args__ = (Index("ix_audit_parent_ts", "parent_id", "ts"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ts: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("parents.id", ondelete="CASCADE"), nullable=True)
    child_id: Mapped[int | None] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"), nullable=True)
    actor_type: Mapped[str] = mapped_column(String(12))  # parent | device | system | child
    actor_id: Mapped[str] = mapped_column(String(64))
    ip: Mapped[str] = mapped_column(String(64), default="")
    action: Mapped[str] = mapped_column(String(40))
    target: Mapped[str] = mapped_column(String(80), default="")
    old_value: Mapped[str] = mapped_column(Text, default="")
    new_value: Mapped[str] = mapped_column(Text, default="")
