"""Unit test bảo mật phía server: Argon2id, khóa tạm 5 lần sai, AES-GCM, chữ ký, mã ghép đôi,
lược đồ sự kiện, idempotency, CSRF."""
from __future__ import annotations

import datetime as dt
import os
import base64

import pytest
from cryptography.exceptions import InvalidTag

from tests.conftest import PARENT_PW, register


def test_argon2id_hash_and_verify():
    from server.app.security.passwords import hash_password, verify_password, validate_password_policy
    h = hash_password("MotMatKhauDai123")
    assert h.startswith("$argon2id$")
    assert verify_password("MotMatKhauDai123", h)
    assert not verify_password("SaiMatKhau12345", h)
    assert validate_password_policy("ngan") is not None  # < 10 ký tự bị từ chối
    assert validate_password_policy("dudaimuoikytu") is None


def test_lockout_after_5_failures(client):
    register(client, "lock@example.com")
    client.post("/api/v1/auth/logout")
    for i in range(4):
        r = client.post("/api/v1/auth/login", json={"email": "lock@example.com", "password": "sai-mat-khau-x"})
        assert r.status_code == 401
    r = client.post("/api/v1/auth/login", json={"email": "lock@example.com", "password": "sai-mat-khau-x"})
    assert r.status_code == 423  # lần thứ 5 → khóa
    # Kể cả mật khẩu đúng cũng bị từ chối trong 15 phút
    r = client.post("/api/v1/auth/login", json={"email": "lock@example.com", "password": PARENT_PW})
    assert r.status_code == 423
    assert "tạm khóa" in r.json()["detail"]


def test_aes_gcm_roundtrip_and_tamper():
    from server.app.security.crypto import decrypt_str, encrypt_str
    key = os.urandom(32)
    token = encrypt_str("Bé Na", key)
    assert "Bé Na" not in token
    assert decrypt_str(token, key) == "Bé Na"
    assert encrypt_str("Bé Na", key) != token  # nonce ngẫu nhiên mỗi lần
    raw = bytearray(base64.b64decode(token[3:]))
    raw[-1] ^= 0x01
    with pytest.raises(InvalidTag):
        decrypt_str("v1:" + base64.b64encode(bytes(raw)).decode(), key)


def test_encrypted_columns_not_plaintext_in_db(client, app):
    register(client, "enc@example.com")
    client.post("/api/v1/children", json={"display_name": "Bé Tuệ An"})
    import sqlite3
    db = sqlite3.connect(app.state.ctx.settings.db_path)
    raw = db.execute("select display_name from children").fetchone()[0]
    assert raw.startswith("v1:") and "Tuệ" not in raw


def test_policy_signature_detects_tamper(tmp_path):
    from server.app.security.signing import PolicySigner, verify_signature
    signer = PolicySigner(tmp_path / "k.pem")
    body = {"version": 3, "quota": {"weekday_min": 60, "weekend_min": 90}}
    sig = signer.sign(body)
    assert verify_signature(signer.public_key_b64(), body, sig)
    tampered = dict(body, quota={"weekday_min": 600, "weekend_min": 90})
    assert not verify_signature(signer.public_key_b64(), tampered, sig)


def test_pairing_code_expiry_and_single_use(client, app):
    register(client, "pair@example.com")
    cid = client.post("/api/v1/children", json={"display_name": "Na"}).json()["id"]
    meta = client.get("/api/v1/meta").json()
    r = client.post(f"/api/v1/children/{cid}/pairing",
                    json={"password": PARENT_PW, "consent_accepted": True, "consent_version": meta["consent_version"]})
    assert r.status_code == 201
    code = r.json()["code"]
    assert len(code) == 8
    enroll = {"code": code, "fingerprint": "fp-12345678", "device_name": "PC"}
    assert client.post("/api/v1/enroll", json=enroll).status_code == 200
    assert client.post("/api/v1/enroll", json=enroll).status_code == 400  # dùng lại → từ chối

    code2 = client.post(f"/api/v1/children/{cid}/pairing",
                        json={"password": PARENT_PW, "consent_accepted": True,
                              "consent_version": meta["consent_version"]}).json()["code"]
    # Giả lập hết hạn 10 phút
    from server.app.db import new_session
    from server.app.models import PairingCode
    with new_session() as db:
        for pc in db.query(PairingCode).all():
            pc.expires_at = pc.expires_at - dt.timedelta(minutes=11)
        db.commit()
    assert client.post("/api/v1/enroll", json=dict(enroll, code=code2)).status_code == 400


def test_pairing_requires_consent(client):
    register(client, "consent@example.com")
    cid = client.post("/api/v1/children", json={"display_name": "Na"}).json()["id"]
    r = client.post(f"/api/v1/children/{cid}/pairing",
                    json={"password": PARENT_PW, "consent_accepted": False, "consent_version": "2026.2"})
    assert r.status_code == 400


def test_event_schema_has_exactly_seven_data_columns():
    from server.app.models import EVENT_TYPES, Event
    cols = {c.name for c in Event.__table__.columns}
    technical = {"id", "idem_key"}
    assert cols - technical == {"ts", "device_id", "child_id", "type", "subject", "duration_sec", "policy_id"}
    assert EVENT_TYPES == {"app_start", "app_stop", "domain_query", "blocked_app", "blocked_domain",
                           "quota_warning", "locked", "unlock_request", "override_granted"}


def test_csrf_required_for_writes(client):
    register(client, "csrf@example.com")
    saved = client.headers.pop("X-CSRF-Token")
    r = client.post("/api/v1/children", json={"display_name": "Na"})
    assert r.status_code == 403
    client.headers["X-CSRF-Token"] = "sai"
    assert client.post("/api/v1/children", json={"display_name": "Na"}).status_code == 403
    client.headers["X-CSRF-Token"] = saved
    assert client.post("/api/v1/children", json={"display_name": "Na"}).status_code == 201


def test_session_cookie_flags(client):
    r = client.post("/api/v1/auth/register", json={"email": "ck@example.com", "password": PARENT_PW})
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=lax" in cookie


def test_logout_revokes_server_session(client):
    register(client, "out@example.com")
    cookie = client.cookies.get("ogk_session")
    assert client.post("/api/v1/auth/logout").status_code == 200
    # Kẻ tấn công giữ lại cookie cũ và gửi lại → vẫn bị từ chối vì phiên đã hủy phía máy chủ
    client.cookies.clear()
    client.cookies.set("ogk_session", cookie)
    assert client.get("/api/v1/auth/me").json()["authenticated"] is False
    assert client.get("/api/v1/children").status_code == 401


def test_security_headers(client):
    r = client.get("/api/v1/health")
    assert "default-src 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["referrer-policy"] == "no-referrer"


def test_event_ingest_idempotent_and_rejects_urls(client):
    register(client, "ev@example.com")
    cid = client.post("/api/v1/children", json={"display_name": "Na"}).json()["id"]
    meta = client.get("/api/v1/meta").json()
    code = client.post(f"/api/v1/children/{cid}/pairing",
                       json={"password": PARENT_PW, "consent_accepted": True,
                             "consent_version": meta["consent_version"]}).json()["code"]
    tok = client.post("/api/v1/enroll", json={"code": code, "fingerprint": "fp-abcdefgh"}).json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}
    import time
    batch = {"events": [
        {"idem_key": "k-000001", "ts": time.time(), "type": "app_stop", "subject": "notepad.exe", "duration_sec": 60},
        {"idem_key": "k-000002", "ts": time.time(), "type": "domain_query", "subject": "vnexpress.net", "duration_sec": 300},
        {"idem_key": "k-000003", "ts": time.time(), "type": "domain_query", "subject": "https://a.com/x"},
        {"idem_key": "k-000004", "ts": time.time(), "type": "keystroke", "subject": "abc"},
    ]}
    r1 = client.post("/api/v1/device/events", json=batch, headers=h).json()
    assert sorted(r1["accepted"]) == ["k-000001", "k-000002"]
    assert sorted(r1["rejected"]) == ["k-000003", "k-000004"]
    r2 = client.post("/api/v1/device/events", json=batch, headers=h).json()
    assert r2["accepted"] == [] and sorted(r2["duplicate"]) == ["k-000001", "k-000002"]
