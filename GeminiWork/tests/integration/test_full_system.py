"""End-to-end integration tests for GuardCore API v2: Auth/Lockout/2FA, Chunked 413, RBAC/IDOR, Agent WS, NT2/NT3/NT5/F3.4."""
from __future__ import annotations

import time
import uuid

import pyotp
from fastapi.testclient import TestClient

from guardcore.crypto_engine import hash_secret
from guardcore.database import get_database
from guardcore.schema_models import Account, LedgerEntry

from ..conftest import csrf_headers, register_parent


def test_auth_lockout_totp_replay_and_password_rotation_revokes_peers(app_ctx):
    app, client, _cfg = app_ctx
    pw = "ParentPass#2026"
    s1 = register_parent(client, "mom@guard.lab", pw)

    # Open a second peer session in a separate client
    with TestClient(app) as peer:
        r_login = peer.post("/api/v2/auth/login", json={"email": "mom@guard.lab", "password": pw})
        assert r_login.status_code == 200

        # Rotate password on session 1 -> peer session must be revoked immediately!
        new_pw = "RotatedPass#2027"
        r_rot = client.post(
            "/api/v2/auth/password",
            json={"current_password": pw, "new_password": new_pw},
            headers=csrf_headers(s1),
        )
        assert r_rot.status_code == 200
        assert r_rot.json()["revoked_sessions"] >= 1
        assert peer.get("/api/v2/auth/session").json()["authenticated"] is False

    # Enable TOTP 2FA and verify replay rejection
    beg = client.post("/api/v2/auth/totp/begin", json={"password": new_pw}, headers=csrf_headers(s1))
    assert beg.status_code == 200
    secret = beg.json()["secret"]
    otp = pyotp.TOTP(secret).now()
    conf = client.post("/api/v2/auth/totp/confirm", json={"password": new_pw, "code": otp}, headers=csrf_headers(s1))
    assert conf.status_code == 200

    # Logging in without TOTP must return 401 totp_required; replaying same TOTP step must fail!
    with TestClient(app) as c2:
        r_no = c2.post("/api/v2/auth/login", json={"email": "mom@guard.lab", "password": new_pw})
        assert r_no.status_code == 401
        r_rep = c2.post("/api/v2/auth/login", json={"email": "mom@guard.lab", "password": new_pw, "totp": otp})
        assert r_rep.status_code == 401

    # Brute force lockout after 5 bad password attempts on fresh user -> 423 Locked
    with TestClient(app) as c3:
        register_parent(c3, "lockme@guard.lab", pw)
        c3.cookies.clear()
        for idx in range(4):
            assert c3.post("/api/v2/auth/login", json={"email": "lockme@guard.lab", "password": "WrongPass#1"}).status_code == 401
        assert c3.post("/api/v2/auth/login", json={"email": "lockme@guard.lab", "password": "WrongPass#1"}).status_code == 423


def test_chunked_body_limit_returns_413_and_strict_csp(app_ctx):
    _app, client, cfg = app_ctx
    h = client.get("/api/v2/health")
    assert h.status_code == 200
    assert "default-src 'self'" in h.headers["content-security-policy"]
    assert h.headers["x-frame-options"] == "DENY"

    # Stream > 64 KiB without Content-Length header (chunked transfer!)
    def big_gen():
        for _ in range(80):
            yield b"A" * 1024

    r = client.post("/api/v2/auth/login", content=big_gen(), headers={"Content-Type": "application/json"})
    assert r.status_code == 413


def test_rbac_idor_parent_vs_parent_and_admin_zero_pii(app_ctx):
    app, client_a, _cfg = app_ctx
    sa = register_parent(client_a, "parenta@guard.lab")
    kid_a = client_a.post("/api/v2/family/kids", json={"nickname": "Bé An", "birth_year": 2016, "badge": "owl"}, headers=csrf_headers(sa)).json()

    # Parent B cannot access Parent A's child (IDOR -> 404)
    with TestClient(app) as client_b:
        sb = register_parent(client_b, "parentb@guard.lab")
        assert client_b.get(f"/api/v2/policies/{kid_a['id']}").status_code == 404
        assert client_b.get(f"/api/v2/analytics/{kid_a['id']}").status_code == 404
        assert client_b.get("/api/v2/ops/metrics").status_code == 403
        assert client_b.post(f"/api/v2/family/kids/{kid_a['id']}/directives", json={"kind": "lock"}, headers=csrf_headers(sb)).status_code == 404

    # Seed Admin account -> Admin CAN read /ops/metrics (0 PII) and CANNOT access parent family routes!
    with get_database().session() as db:
        db.add(Account(email="admin@guard.lab", full_name="Ops", password_hash=hash_secret("AdminPass#2026"), role="admin"))
        db.commit()

    with TestClient(app) as admin_c:
        r = admin_c.post("/api/v2/auth/login", json={"email": "admin@guard.lab", "password": "AdminPass#2026"})
        assert r.status_code == 200
        m = admin_c.get("/api/v2/ops/metrics")
        assert m.status_code == 200
        assert "kids_total" in m.json()
        assert "Bé An" not in m.text
        assert admin_c.get("/api/v2/family/kids").status_code == 403


def test_full_agent_lifecycle_ws_nt2_nt3_quests_kid_portal_and_wipe(app_ctx):
    _app, client, cfg = app_ctx
    pw = "ParentPass#2026"
    sp = register_parent(client, "family@guard.lab", pw, "Mẹ Thảo")
    hdr = csrf_headers(sp)

    # 1. Create child & simulate DNS check (NT6)
    kid = client.post("/api/v2/family/kids", json={"nickname": "Bé Minh", "birth_year": 2014, "badge": "rocket"}, headers=hdr).json()
    sim = client.post(f"/api/v2/policies/{kid['id']}/simulate-domain", json={"domain": "tongdai111.vn"}, headers=hdr)
    assert sim.status_code == 200 and sim.json()["verdict"] == "allow" and sim.json()["layer"] == "nt6_shield"

    # 2. Pair device with mandatory NT1 consent
    pair = client.post(
        f"/api/v2/family/kids/{kid['id']}/pairing",
        json={"password": pw, "consent_accepted": True, "consent_version": cfg.consent_version},
        headers=hdr,
    )
    assert pair.status_code == 201
    code = pair.json()["code"]

    enroll = client.post("/api/v2/agent/enroll", json={"code": code, "fingerprint": "win-pc-fp-999999", "label": "PC Bé Minh"})
    assert enroll.status_code == 200
    dev = enroll.json()
    # Reusing single-use pairing code fails
    assert client.post("/api/v2/agent/enroll", json={"code": code, "fingerprint": "other-fp-888888"}).status_code == 401

    # 3. Refresh token immediately revokes old access token!
    old_auth = {"Authorization": f"Bearer {dev['access_token']}"}
    ref = client.post("/api/v2/agent/token/refresh", json={"device_id": dev["device_id"], "refresh_token": dev["refresh_token"]})
    assert ref.status_code == 200
    new_tok = ref.json()["access_token"]
    new_auth = {"Authorization": f"Bearer {new_tok}"}
    assert client.get("/api/v2/agent/policy", headers=old_auth).status_code == 401
    assert client.get("/api/v2/agent/policy", headers=new_auth).status_code == 200

    # 4. Ingest strict NT2 events (accept valid, dedup duplicate, reject URL with path)
    now_ts = time.time()
    k1, k2 = str(uuid.uuid4()), str(uuid.uuid4())
    ev_resp = client.post(
        "/api/v2/agent/events",
        json={
            "events": [
                {"idem_key": k1, "ts": now_ts, "type": "app_stop", "subject": "scratch.exe", "duration_sec": 600},
                {"idem_key": k1, "ts": now_ts, "type": "app_stop", "subject": "scratch.exe", "duration_sec": 600},
                {"idem_key": k2, "ts": now_ts, "type": "domain_query", "subject": "https://olm.vn/secret?q=1", "duration_sec": 60},
            ]
        },
        headers=new_auth,
    )
    assert ev_resp.status_code == 200
    body = ev_resp.json()
    assert k1 in body["accepted"] and k1 in body["duplicate"] and k2 in body["rejected"]

    # 5. NT3 Wrong-block for BOTH .exe app AND domain automatically updates signed policy!
    for subj in ("geogebra.exe", "code.org"):
        rq = client.post(
            "/api/v2/agent/requests",
            json={"kind": "wrong_block", "subject": subj, "reason": "Con dùng học toán"},
            headers=new_auth,
        )
        assert rq.status_code == 201
        rep = client.post(
            f"/api/v2/requests/{rq.json()['id']}/reply",
            json={"approve": True, "reply_text": "Mẹ mở lại cho con nhé"},
            headers=hdr,
        )
        assert rep.status_code == 200

    pol_now = client.get(f"/api/v2/policies/{kid['id']}").json()["config"]
    assert "code.org" in pol_now["web"]["allow"]
    assert any(r["name"] == "geogebra.exe" for r in pol_now["apps"]["allow"])

    # 6. F1.7 Quest + Kid Storybook Portal NT5 shared report
    quest = client.post(f"/api/v2/quests/{kid['id']}", json={"title": "Làm bài tập Toán", "bonus_minutes": 20}, headers=hdr).json()
    ticket = client.post("/api/v2/agent/kid-ticket", headers=new_auth).json()["code"]
    kid_c = TestClient(app_ctx[0])
    kl = kid_c.post("/api/v2/kid/login", json={"code": ticket})
    assert kl.status_code == 200
    khdr = csrf_headers(kl.json())
    ov = kid_c.get("/api/v2/kid/overview")
    assert ov.status_code == 200
    assert ov.json()["kid"]["nickname"] == "Bé Minh"
    # Kid cannot access parent endpoints!
    assert kid_c.get("/api/v2/family/kids").status_code == 403
    # Kid claims quest
    assert kid_c.post(f"/api/v2/kid/quests/{quest['id']}/claim", headers=khdr).status_code == 200

    # Parent approves quest reward
    assert client.post(f"/api/v2/quests/{quest['id']}/decide", json={"approve": True}, headers=hdr).status_code == 200

    # 7. WebSocket urgent directive push + ACK
    with client.websocket_connect("/api/v2/agent/ws") as ws:
        ws.send_json({"type": "auth", "token": new_tok})
        ready = ws.receive_json()
        assert ready["type"] == "ready"
        # Drain any queued directives from earlier replies/quests, then send fresh lock directive
        cmd = client.post(f"/api/v2/family/kids/{kid['id']}/directives", json={"kind": "lock"}, headers=hdr).json()
        cid = cmd["directive_ids"][0]
        got_lock = False
        for _ in range(10):
            msg = ws.receive_json()
            if msg.get("type") == "directive" and msg["directive"]["id"] == cid:
                got_lock = True
                ws.send_json({"type": "ack", "ids": [cid]})
                break
        assert got_lock
        # Poll directive status briefly for ack persistence
        for _ in range(10):
            st = client.get(f"/api/v2/family/directives/{cid}").json()
            if st["status"] == "acked":
                break
            time.sleep(0.05)
        assert st["status"] == "acked"

    # 8. SHA-256 Ledger integrity check passes
    assert client.get("/api/v2/ledger/verify").json()["ok"] is True

    # 9. Uninstall brute-force rate limiting (5 bad tries -> 6th returns 429)
    for _ in range(5):
        assert client.post("/api/v2/agent/uninstall", json={"password": "WrongPassword#1"}, headers=new_auth).status_code == 403
    assert client.post("/api/v2/agent/uninstall", json={"password": "WrongPassword#1"}, headers=new_auth).status_code == 429

    # 10. F3.4 Wipe kid history + delete kid profile
    wipe = client.post(
        f"/api/v2/family/kids/{kid['id']}/wipe",
        json={"password": pw, "confirm_phrase": "XOA DU LIEU"},
        headers=hdr,
    )
    assert wipe.status_code == 200 and wipe.json()["deleted"]["events"] >= 1

    dl = client.post(
        f"/api/v2/family/kids/{kid['id']}/delete",
        json={"password": pw, "confirm_name": "Bé Minh"},
        headers=hdr,
    )
    assert dl.status_code == 200
    assert client.get("/api/v2/family/kids").json()["items"] == []
