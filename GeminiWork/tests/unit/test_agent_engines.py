"""Unit tests for GuardAgent engines: MonotonicClock, ScreenMeter, PolicyEngine, ProcessGuard, SecretVault."""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from guardagent.monotonic_clock import MonotonicClock
from guardagent.policy_engine import ActivePolicy, PolicyVerificationError, TimeEnforcer, verify_signed_envelope
from guardagent.process_guard import AppPolicyRules, ProcessGuard
from guardagent.screen_meter import ScreenMeter
from guardagent.vault import LocalVault, SecretVault
from guardcore.crypto_engine import Ed25519Authority


def test_monotonic_clock_detects_backward_and_forward_tamper(tmp_path: Path):
    vault = LocalVault(tmp_path / "state.db")
    incidents: list[dict] = []
    wall = [1_700_000_000.0]
    mono = [100.0]

    clk = MonotonicClock(vault, drift_threshold=120.0, wall_fn=lambda: wall[0], mono_fn=lambda: mono[0], on_incident=incidents.append)
    clk.save()

    # Jump system clock backward by 30 minutes
    wall[0] -= 1800.0
    mono[0] += 5.0
    drift = clk.check_drift()
    assert drift < -120.0
    assert clk.tamper_flagged is True
    assert any(i["kind"] == "backward_jump" for i in incidents)

    # Restarting with a rolled-back wall clock must hold saved anchor!
    incidents2: list[dict] = []
    clk2 = MonotonicClock(vault, drift_threshold=120.0, wall_fn=lambda: 1_700_000_000.0 - 3600.0, mono_fn=lambda: 200.0, on_incident=incidents2.append)
    assert clk2.now() >= 1_700_000_000.0
    assert any(i["kind"] == "startup_rollback" for i in incidents2)

    # Startup forward jump (> 36h offline)
    incidents3: list[dict] = []
    MonotonicClock(vault, drift_threshold=120.0, wall_fn=lambda: 1_700_000_000.0 + 48 * 3600, mono_fn=lambda: 300.0, on_incident=incidents3.append)
    assert any(i["kind"] == "startup_forward_jump" for i in incidents3)
    vault.close()


def test_screen_meter_retroactive_5min_idle_trim_and_forward_only_day(tmp_path: Path):
    vault = LocalVault(tmp_path / "meter.db")
    meter = ScreenMeter(vault, "2026-05-10", mono_start=0.0)

    # 60s active use
    t = 0.0
    for _ in range(12):
        t += 5.0
        meter.step(t, counting=True, active_groups={"games"}, idle_sec=0.5, idle_limit=300.0)
    assert abs(meter.used_sec - 60.0) < 0.01
    assert abs(meter.group_sec["games"] - 60.0) < 0.01

    # User walks away for 300s (steps accrue idle tail while idle_sec < 300, then cross 300s threshold)
    idle = 0.0
    for _ in range(60):
        t += 5.0
        idle += 5.0
        counting = idle < 300.0
        meter.step(t, counting=counting, active_groups={"games"}, idle_sec=idle, idle_limit=300.0)

    # Retroactive trim must return used_sec and group_sec back to ~60s (never charging the 5-min idle tail!)
    assert abs(meter.used_sec - 60.0) < 0.1
    assert abs(meter.group_sec["games"] - 60.0) < 0.1

    # Backward date rollover must be rejected; forward date accepted
    assert meter.advance_day("2026-05-09") is False
    assert meter.advance_day("2026-05-11") is True
    assert meter.used_sec == 0.0
    vault.close()


def test_policy_signature_anti_rollback_and_grace_state_machine(tmp_path: Path):
    auth = Ed25519Authority(tmp_path / "ed.pem")
    body = {"version": 3, "child_id": 7, "quota": {"weekday_min": 60, "weekend_min": 120}}
    env = {"body": body, "signature": auth.sign_payload(body)}
    pub = auth.public_key_b64()

    verified = verify_signed_envelope(env, pub, expected_kid_id=7, min_version=3)
    assert verified["version"] == 3

    with pytest.raises(PolicyVerificationError) as e1:
        verify_signed_envelope(env, pub, expected_kid_id=7, min_version=4)
    assert e1.value.code == "version_rollback"

    with pytest.raises(PolicyVerificationError) as e2:
        verify_signed_envelope(env, pub, expected_kid_id=99, min_version=1)
    assert e2.value.code == "kid_mismatch"

    # TimeEnforcer: 10m -> 5m -> 1m warnings -> 60s grace -> locked
    enf = TimeEnforcer()
    o10 = enf.evaluate(now=1000.0, day="2026-05-10", remaining_sec=590.0, schedule_ok=True, paused=False)
    assert ("quota_warning", "10") in o10.alerts
    o5 = enf.evaluate(now=1300.0, day="2026-05-10", remaining_sec=290.0, schedule_ok=True, paused=False)
    assert ("quota_warning", "5") in o5.alerts
    o1 = enf.evaluate(now=1540.0, day="2026-05-10", remaining_sec=55.0, schedule_ok=True, paused=False)
    assert ("quota_warning", "1") in o1.alerts

    og = enf.evaluate(now=1600.0, day="2026-05-10", remaining_sec=0.0, schedule_ok=True, paused=False)
    assert og.status == "grace" and og.grace_left == 60.0
    ol = enf.evaluate(now=1661.0, day="2026-05-10", remaining_sec=0.0, schedule_ok=True, paused=False)
    assert ol.status == "locked" and ol.reason == "quota"


def test_process_guard_dedup_sha256_rename_and_taskmgr_protected(tmp_path: Path):
    fake_game = tmp_path / "not_a_game_renamed.exe"
    fake_game.write_bytes(b"simulated-game-binary-v1")
    game_sha = hashlib.sha256(fake_game.read_bytes()).hexdigest()

    rules = AppPolicyRules(
        {
            "rule_owner": "Mẹ Thảo",
            "apps": {
                "block": [
                    {"name": "roblox.exe", "sha256": game_sha, "reason": "Giờ học không chơi game"},
                    {"name": "taskmgr.exe", "sha256": None, "reason": "Should never block TaskMgr"},
                ],
                "allow": [],
                "assign": [],
            },
        }
    )
    events: list[tuple[str, str, int]] = []
    killed: list[int] = []
    ui_notes: list[tuple[str, str]] = []

    procs = [
        {"pid": 1001, "name": "chrome.exe", "exe": None},
        {"pid": 1002, "name": "chrome.exe", "exe": None},
        {"pid": 1003, "name": "chrome.exe", "exe": None},
        {"pid": 2001, "name": "taskmgr.exe", "exe": None},
        {"pid": 3001, "name": "not_a_game_renamed.exe", "exe": str(fake_game)},
    ]

    guard = ProcessGuard(
        rules_fn=lambda: rules,
        record_event=lambda t, s, d: events.append((t, s, d)),
        on_block_ui=lambda a, r: ui_notes.append((a, r)),
        is_group_exhausted=lambda _g: False,
        list_fn=lambda: procs,
        kill_fn=lambda pid: killed.append(pid),
    )

    guard.scan(now=100.0)
    # Chrome's 3 PIDs must deduplicate to exactly ONE app_start event
    chrome_starts = [e for e in events if e == ("app_start", "chrome.exe", 0)]
    assert len(chrome_starts) == 1
    # Task Manager must NEVER be killed
    assert 2001 not in killed
    # Renamed game binary must be caught and terminated via SHA-256!
    assert 3001 in killed
    assert len(ui_notes) == 1

    # Immediate re-scan within 5s cooldown must NOT spam UI notifications
    guard.scan(now=102.0)
    assert len(ui_notes) == 1


def test_secret_vault_dpapi_roundtrip(tmp_path: Path):
    sv = SecretVault(tmp_path)
    sv.write("creds", {"access_token": "tok_abc_123", "device_id": "dev-01"})
    loaded = sv.read("creds")
    assert loaded == {"access_token": "tok_abc_123", "device_id": "dev-01"}
    sv.erase("creds")
    assert sv.read("creds") is None
