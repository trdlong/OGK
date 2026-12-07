"""Shared pytest fixtures for OpenGuard Kids Studio v3 (isolated SQLite DB + clean Windows engine disposal)."""
from __future__ import annotations

import secrets
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from guardcore.database import get_database
from guardcore.server_app import build_app
from guardcore.settings import ServerSettings


@pytest.fixture()
def app_ctx(tmp_path: Path):
    cfg = ServerSettings(
        host="127.0.0.1",
        port=8443,
        storage_dir=tmp_path / "storage",
        db_file=tmp_path / "storage" / "test_guardcore.db",
        tls_cert=tmp_path / "server.crt",
        tls_key=tmp_path / "server.key",
        frontend_dist=tmp_path / "empty_dist",
        master_key=secrets.token_bytes(32),
        cookie_secure=False,
        max_body_bytes=64 * 1024,
        global_rpm=1000,
        auth_rpm=100,
        sensitive_rpm=50,
    )
    app = build_app(cfg)
    with TestClient(app) as client:
        yield app, client, cfg
    get_database().dispose()


def register_parent(client: TestClient, email: str, password: str = "ParentPass#2026", full_name: str = "Mẹ Lan") -> dict:
    r = client.post("/api/v2/auth/register", json={"email": email, "password": password, "full_name": full_name})
    assert r.status_code == 201, r.text
    return r.json()


def csrf_headers(session_payload: dict) -> dict[str, str]:
    return {"X-CSRF-Token": session_payload["csrf_token"]}
