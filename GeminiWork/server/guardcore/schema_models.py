"""SQLAlchemy 2.0 ORM schema — strict NT2 7-field ActivityEvent + SHA-256 chained LedgerEntry."""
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

from .crypto_engine import SealedString
from .database import ORMBase

ALLOWED_EVENT_TYPES = frozenset({
    "app_start",
    "app_stop",
    "domain_query",
    "blocked_app",
    "blocked_domain",
    "quota_warning",
    "locked",
    "unlock_request",
    "override_granted",
})


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


class Account(ORMBase):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(80), default="Phụ huynh")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(16), default="parent", nullable=False)  # parent | admin
    totp_secret: Mapped[str | None] = mapped_column(SealedString, nullable=True)
    totp_active: Mapped[bool] = mapped_column(Boolean, default=False)
    totp_last_step: Mapped[int | None] = mapped_column(Integer, nullable=True)
    failed_attempts: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    pause_until: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utc_now)

    kids: Mapped[list[KidProfile]] = relationship(back_populates="guardian", cascade="all, delete-orphan")


class KidProfile(ORMBase):
    __tablename__ = "kid_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    nickname: Mapped[str] = mapped_column(String(48), nullable=False)
    birth_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    badge: Mapped[str] = mapped_column(String(16), default="owl")  # owl | fox | rocket | sprout | comet | panda
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utc_now)

    guardian: Mapped[Account] = relationship(back_populates="kids")
    devices: Mapped[list[PairedDevice]] = relationship(back_populates="kid", cascade="all, delete-orphan")


class PairedDevice(ORMBase):
    __tablename__ = "paired_devices"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    kid_id: Mapped[int] = mapped_column(ForeignKey("kid_profiles.id", ondelete="CASCADE"), index=True)
    label: Mapped[str] = mapped_column(String(80), default="Máy tính Windows")
    hw_fingerprint: Mapped[str] = mapped_column(String(128), nullable=False)
    refresh_digest: Mapped[str | None] = mapped_column(String(64), nullable=True)
    refresh_expires: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    uninstall_verifier: Mapped[str | None] = mapped_column(String(255), nullable=True)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    last_seen: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    agent_version: Mapped[str] = mapped_column(String(24), default="3.0.0")
    status: Mapped[str] = mapped_column(String(16), default="unpaired")  # active | grace | locked | paused | unpaired
    acked_policy_ver: Mapped[int] = mapped_column(Integer, default=0)
    used_today_sec: Mapped[int] = mapped_column(Integer, default=0)
    remaining_sec: Mapped[int] = mapped_column(Integer, default=0)
    usage_day: Mapped[str] = mapped_column(String(10), default="")
    pending_wipe: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utc_now)

    kid: Mapped[KidProfile] = relationship(back_populates="devices")


class DeviceAccessToken(ORMBase):
    __tablename__ = "device_access_tokens"

    token_digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("paired_devices.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False, index=True)


class PairingTicket(ORMBase):
    __tablename__ = "pairing_tickets"

    code_digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    kid_id: Mapped[int] = mapped_column(ForeignKey("kid_profiles.id", ondelete="CASCADE"))
    consent_version: Mapped[str] = mapped_column(String(24), nullable=False)
    uninstall_verifier: Mapped[str] = mapped_column(String(255), nullable=False)
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)
    redeemed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utc_now)


class ParentConsent(ORMBase):
    __tablename__ = "parent_consents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    kid_id: Mapped[int] = mapped_column(ForeignKey("kid_profiles.id", ondelete="CASCADE"), index=True)
    version: Mapped[str] = mapped_column(String(24), nullable=False)
    ip: Mapped[str] = mapped_column(String(64), default="")
    accepted_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utc_now)


class SignedPolicy(ORMBase):
    __tablename__ = "signed_policies"
    __table_args__ = (UniqueConstraint("kid_id", "version", name="uq_kid_policy_ver"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kid_id: Mapped[int] = mapped_column(ForeignKey("kid_profiles.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    body_json: Mapped[str] = mapped_column(Text, nullable=False)
    signature_b64: Mapped[str] = mapped_column(String(128), nullable=False)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("accounts.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utc_now)


class ActivityEvent(ORMBase):
    """Strict NT2 7-field event table (ts, device_id, child_id, type, subject, duration_sec, policy_id)."""

    __tablename__ = "activity_events"
    __table_args__ = (
        UniqueConstraint("device_id", "idem_key", name="uq_device_idem"),
        Index("ix_events_kid_ts", "child_id", "ts"),
        Index("ix_events_kid_type_ts", "child_id", "type", "ts"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    idem_key: Mapped[str] = mapped_column(String(64), nullable=False)
    ts: Mapped[dt.datetime] = mapped_column(DateTime, index=True, nullable=False)
    device_id: Mapped[str] = mapped_column(ForeignKey("paired_devices.id", ondelete="CASCADE"), nullable=False)
    child_id: Mapped[int] = mapped_column(ForeignKey("kid_profiles.id", ondelete="CASCADE"), nullable=False)
    type: Mapped[str] = mapped_column(String(24), nullable=False)
    subject: Mapped[str] = mapped_column(String(120), nullable=False)
    duration_sec: Mapped[int] = mapped_column(Integer, default=0)
    policy_id: Mapped[int | None] = mapped_column(ForeignKey("signed_policies.id", ondelete="SET NULL"), nullable=True)


class DailySummary(ORMBase):
    __tablename__ = "daily_summaries"
    __table_args__ = (UniqueConstraint("device_id", "day", name="uq_dev_summary_day"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kid_id: Mapped[int] = mapped_column(ForeignKey("kid_profiles.id", ondelete="CASCADE"), index=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("paired_devices.id", ondelete="CASCADE"))
    day: Mapped[str] = mapped_column(String(10), index=True)
    used_sec: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utc_now)


class DeviceDirective(ORMBase):
    __tablename__ = "device_directives"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("paired_devices.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(24), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)  # pending | acked
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utc_now)
    acked_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)


class KidRequest(ORMBase):
    __tablename__ = "kid_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kid_id: Mapped[int] = mapped_column(ForeignKey("kid_profiles.id", ondelete="CASCADE"), index=True)
    device_id: Mapped[str | None] = mapped_column(ForeignKey("paired_devices.id", ondelete="SET NULL"), nullable=True)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)  # more_time | wrong_block
    minutes: Mapped[int] = mapped_column(Integer, default=0)
    subject: Mapped[str] = mapped_column(String(120), default="")
    reason: Mapped[str] = mapped_column(String(240), default="")
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)  # pending | approved | rejected
    reply_text: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utc_now, index=True)
    decided_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)


class RewardQuest(ORMBase):
    __tablename__ = "reward_quests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kid_id: Mapped[int] = mapped_column(ForeignKey("kid_profiles.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    bonus_minutes: Mapped[int] = mapped_column(Integer, default=15)
    status: Mapped[str] = mapped_column(String(16), default="open", index=True)  # open | claimed | rewarded | declined
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utc_now)
    claimed_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    decided_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)


class LedgerEntry(ORMBase):
    """Append-only SHA-256 hash-chained audit trail (F4.4 + NT5)."""

    __tablename__ = "ledger_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ts: Mapped[dt.datetime] = mapped_column(DateTime, default=utc_now, index=True)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id", ondelete="SET NULL"), index=True, nullable=True)
    kid_id: Mapped[int | None] = mapped_column(ForeignKey("kid_profiles.id", ondelete="SET NULL"), index=True, nullable=True)
    actor_kind: Mapped[str] = mapped_column(String(16), nullable=False)  # parent | admin | kid | device | system
    actor_ref: Mapped[str] = mapped_column(String(64), default="")
    ip: Mapped[str] = mapped_column(String(64), default="")
    event_code: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    subject_ref: Mapped[str] = mapped_column(String(120), default="")
    before_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    after_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    entry_hash: Mapped[str] = mapped_column(String(64), nullable=False)


class WebToken(ORMBase):
    __tablename__ = "web_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_digest: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    csrf_secret: Mapped[str] = mapped_column(String(64), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)  # parent | admin | child-view
    account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), nullable=True, index=True)
    kid_id: Mapped[int | None] = mapped_column(ForeignKey("kid_profiles.id", ondelete="CASCADE"), nullable=True)
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False, index=True)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utc_now)


class KidViewTicket(ORMBase):
    __tablename__ = "kid_view_tickets"

    code_digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    kid_id: Mapped[int] = mapped_column(ForeignKey("kid_profiles.id", ondelete="CASCADE"))
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)
    used: Mapped[bool] = mapped_column(Boolean, default=False)
