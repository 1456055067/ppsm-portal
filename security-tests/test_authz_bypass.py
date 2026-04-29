"""Security tests: authorization bypass attempts.

Run from repo root with `cd backend && python -m pytest ../security-tests -q`
once the backend test fixtures are importable, or wire into CI.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Make backend importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.tests.conftest import client, login, seeded, db  # noqa: F401


def test_no_token_blocks_everything(client):
    for path, method in [
        ("/api/v1/requests", "get"),
        ("/api/v1/requests", "post"),
        ("/api/v1/firewall/preview", "post"),
        ("/api/v1/firewall/apply", "post"),
        ("/api/v1/audit", "get"),
        ("/api/v1/firewall/devices", "post"),
    ]:
        r = client.request(method, path)
        assert r.status_code == 401, f"{method} {path} -> {r.status_code}"


def test_requester_cannot_approve_after_submit(client, login, seeded):
    h_req = login("requester@example.mil")
    pkg = seeded["package"].id
    r = client.post("/api/v1/requests", json={"title": "x", "package_id": pkg, "system_name": "S"}, headers=h_req)
    rid = r.json()["id"]
    client.post(
        f"/api/v1/requests/{rid}/flows",
        json={"type": "New", "protocol": "TCP", "port": "443", "boundary": "Internal Enclave",
              "src_ip": "10.0.0.0/24", "dst_ip": "10.0.1.10",
              "src_logical_point": "Server", "dst_logical_point": "Application Tier",
              "purpose": "mission-critical app traffic", "vpn_encrypted": "No"},
        headers=h_req,
    )
    client.post(f"/api/v1/requests/{rid}/submit", headers=h_req)
    bad = client.post(f"/api/v1/requests/{rid}/approve", json={"decision": "approve"}, headers=h_req)
    assert bad.status_code == 403


def test_requester_cannot_create_devices(client, login):
    h = login("requester@example.mil")
    r = client.post("/api/v1/firewall/devices", json={"name": "x", "vendor": "mock", "hostname": "h"}, headers=h)
    assert r.status_code == 403


def test_token_for_inactive_user_rejected(client, login, db):
    h = login("requester@example.mil")
    # disable the user
    from app.models.user import User
    u = db.query(User).filter(User.email == "requester@example.mil").one()
    u.is_active = False
    db.commit()
    r = client.get("/api/v1/auth/me", headers=h)
    assert r.status_code == 401


def test_implementer_cannot_approve_at_security_step(client, login, seeded):
    pkg = seeded["package"].id
    h_req = login("requester@example.mil")
    h_fw = login("fw@example.mil")
    r = client.post("/api/v1/requests", json={"title": "x", "package_id": pkg, "system_name": "S"}, headers=h_req)
    rid = r.json()["id"]
    client.post(
        f"/api/v1/requests/{rid}/flows",
        json={"type": "New", "protocol": "TCP", "port": "443", "boundary": "Internal Enclave",
              "src_ip": "10.0.0.0/24", "dst_ip": "10.0.1.10",
              "src_logical_point": "Server", "dst_logical_point": "Application Tier",
              "purpose": "mission-critical app traffic", "vpn_encrypted": "No"},
        headers=h_req,
    )
    client.post(f"/api/v1/requests/{rid}/submit", headers=h_req)
    bad = client.post(f"/api/v1/requests/{rid}/approve", json={"decision": "approve"}, headers=h_fw)
    assert bad.status_code == 403
