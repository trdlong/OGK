"""Unit tests for cryptography engine, NT2 7-field ORM compliance, SHA-256 ledger, CSV/PDF safety."""
from __future__ import annotations

import datetime as dt
import secrets
import time
from pathlib import Path

import pyotp
import pytest
from sqlalchemy import inspect

from guardcore.crypto_engine import (
    Ed25519Authority,
    RateLimiter,
    aes_decrypt,
    aes_encrypt,
    check_password_strength,
    configure_aes_key,
    hash_secret,
    verify_ed25519,
    verify_secret,
    verify_totp_step,
)
from guardcore.database import DatabaseManager
from guardcore.ledger import append_entry, verify_ledger
from guardcore.reporting import csv_safe_cell, export_csv_bytes, export_pdf_bytes
from guardcore.schema_models import Account, ActivityEvent, KidProfile, LedgerEntry


def test_password_strength_and_argon2id():
    assert check_password_strength("short") is not None
    assert check_password_strength("alllowercase1!") is not None
    assert check_password_strength("NO_DIGIT_PASS!") is not None
    assert check_password_strength("NoSpecialChar12") is not None
    assert check_password_strength("StrongGuard#2026") is None

    h = hash_secret("StrongGuard#2026")
    assert "$argon2id$" in h
    assert verify_secret("StrongGuard#2026", h)
    assert not verify_secret("WrongGuard#2026", h)


def test_aes_256_gcm_roundtrip_and_tamper_detection():
    key = secrets.token_bytes(32)
    configure_aes_key(key)
    ct = aes_encrypt("JBSWY3DPEHPK3PXP")
    assert ct.startswith("gcm1:")
    assert aes_decrypt(ct) == "JBSWY3DPEHPK3PXP"

    # Flip last character to simulate ciphertext tampering
    tampered = ct[:-2] + ("AA" if not ct.endswith("AA") else "BB")
    with pytest.raises(Exception):
        aes_decrypt(tampered)


def test_ed25519_sign_and_tamper_reject(tmp_path: Path):
    auth = Ed25519Authority(tmp_path / "key.pem")
    payload = {"version": 2, "child_id": 1, "quota": {"weekday_min": 90}}
    sig = auth.sign_payload(payload)
    pub = auth.public_key_b64()
    assert verify_ed25519(pub, payload, sig)
    assert not verify_ed25519(pub, {**payload, "version": 1}, sig)


def test_totp_replay_protection():
    sec = pyotp.random_base32()
    code = pyotp.TOTP(sec).now()
    step1 = verify_totp_step(sec, code, last_used_step=None)
    assert step1 is not None
    # Replaying the exact same OTP within the same 30s window must fail!
    assert verify_totp_step(sec, code, last_used_step=step1) is None


def test_rate_limiter_sliding_window_and_eviction():
    rl = RateLimiter(max_hits=3, window_sec=10.0, max_buckets=5)
    t0 = 1000.0
    assert rl.check("k", t0)
    assert rl.check("k", t0 + 1)
    assert rl.check("k", t0 + 2)
    assert not rl.check("k", t0 + 3)
    assert rl.check("k", t0 + 11)
    for i in range(20):
        rl.check(f"flood-{i}", t0 + 12)
    assert len(rl._buckets) <= 6


def test_nt2_activity_event_has_exact_7_business_fields():
    cols = {c.key for c in inspect(ActivityEvent).columns}
    # id & idem_key are technical PK/dedup keys; the 7 NT2 fields must be exact with ZERO content/URL/title fields!
    assert cols == {"id", "idem_key", "ts", "device_id", "child_id", "type", "subject", "duration_sec", "policy_id"}
    for forbidden in ("url", "full_url", "window_title", "screenshot", "keystrokes", "message", "content"):
        assert forbidden not in cols


def test_sha256_ledger_chain_detects_tampering(tmp_path: Path):
    configure_aes_key(secrets.token_bytes(32))
    dbm = DatabaseManager(tmp_path / "ledger.db")
    dbm.create_schema()
    try:
        with dbm.session() as db:
            acc = Account(email="a@guard.lab", full_name="Ba Hùng", password_hash=hash_secret("ParentPass#2026"))
            db.add(acc)
            db.commit()
            append_entry(db, actor_kind="parent", actor_ref=acc.id, account_id=acc.id, event_code="account.login")
            r2 = append_entry(db, actor_kind="parent", actor_ref=acc.id, account_id=acc.id, event_code="policy.published", after={"v": 1})
            append_entry(db, actor_kind="parent", actor_ref=acc.id, account_id=acc.id, event_code="directive.lock")
            assert verify_ledger(db, acc.id)["ok"] is True

            # Tamper middle ledger row directly in SQLite
            row = db.get(LedgerEntry, r2.id)
            row.after_json = '{"v": 999}'
            db.commit()
            res = verify_ledger(db, acc.id)
            assert res["ok"] is False
            assert res["broken_id"] == r2.id
    finally:
        dbm.dispose()


def test_csv_formula_and_pdf_xml_injection_neutralized(tmp_path: Path):
    assert csv_safe_cell("=CMD|' /C calc'!A0").startswith("'")
    assert csv_safe_cell("+1+1").startswith("'")
    assert csv_safe_cell("@SUM(A1:A2)").startswith("'")
    assert csv_safe_cell("olm.vn") == "olm.vn"

    configure_aes_key(secrets.token_bytes(32))
    dbm = DatabaseManager(tmp_path / "rep.db")
    dbm.create_schema()
    try:
        with dbm.session() as db:
            acc = Account(email="r@guard.lab", full_name="Mẹ", password_hash=hash_secret("ParentPass#2026"))
            db.add(acc)
            db.commit()
            # Hostile nickname attempting both CSV formula and ReportLab XML injection
            kid = KidProfile(account_id=acc.id, nickname='=HYPERLINK("x") <img src="x"/> & Bé An')
            db.add(kid)
            db.commit()

            csv_text = export_csv_bytes(db, kid, days=7).decode("utf-8-sig")
            assert "'=HYPERLINK" in csv_text

            pdf_bytes = export_pdf_bytes(db, kid, days=7)
            assert pdf_bytes.startswith(b"%PDF-")
            assert len(pdf_bytes) > 800
    finally:
        dbm.dispose()
