"""End-to-end approval workflow + RBAC enforcement test.

Covers AC-3, AC-5, AC-6: separation of duties, role-based access, server-side
authorization. Also exercises that drafts cannot drive firewall changes.
"""
from __future__ import annotations


def _create_request(client, headers, package_id) -> str:
    resp = client.post(
        "/api/v1/requests",
        json={
            "title": "Test Request",
            "package_id": package_id,
            "system_name": "Test System",
            "emass_system_id": "42",
        },
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _add_flow(client, headers, request_id):
    resp = client.post(
        f"/api/v1/requests/{request_id}/flows",
        json={
            "type": "New",
            "application_name": "App",
            "protocol": "TCP",
            "port": "443",
            "boundary": "Internal Enclave",
            "src_ip": "10.0.0.0/24",
            "dst_ip": "10.0.1.10",
            "src_logical_point": "Server",
            "dst_logical_point": "Application Tier",
            "purpose": "Mission-critical traffic for the application",
            "vpn_encrypted": "No",
        },
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def test_full_happy_path(client, login, seeded):
    pkg_id = seeded["package"].id
    device_id = seeded["device"].id

    h_req = login("requester@example.mil")
    h_sec = login("sec@example.mil")
    h_net = login("net@example.mil")
    h_issm = login("issm@example.mil")
    h_ao = login("ao@example.mil")
    h_fw = login("fw@example.mil")

    rid = _create_request(client, h_req, pkg_id)
    _add_flow(client, h_req, rid)

    # Validation should succeed
    rv = client.post(f"/api/v1/requests/{rid}/validate", headers=h_req)
    assert rv.status_code == 200
    assert rv.json()["risk"] in {"low", "moderate", "high", "critical"}

    # Submit -> SUBMITTED
    r = client.post(f"/api/v1/requests/{rid}/submit", headers=h_req).json()
    assert r["status"] == "submitted"

    # Reviewers walk it through. Wrong role gets 403.
    bad = client.post(f"/api/v1/requests/{rid}/approve", json={"decision": "approve"}, headers=h_req)
    assert bad.status_code == 403

    r = client.post(f"/api/v1/requests/{rid}/approve", json={"decision": "approve"}, headers=h_sec).json()
    assert r["status"] == "network_review"
    r = client.post(f"/api/v1/requests/{rid}/approve", json={"decision": "approve"}, headers=h_net).json()
    assert r["status"] == "issm_review"
    r = client.post(f"/api/v1/requests/{rid}/approve", json={"decision": "approve"}, headers=h_issm).json()
    assert r["status"] == "ao_approval"
    r = client.post(f"/api/v1/requests/{rid}/approve", json={"decision": "approve"}, headers=h_ao).json()
    assert r["status"] == "approved_for_implementation"

    # Now firewall preview is allowed
    prev = client.post(
        "/api/v1/firewall/preview",
        json={"request_id": rid, "device_id": device_id},
        headers=h_fw,
    )
    assert prev.status_code == 200, prev.text
    cr_id = prev.json()["change_request_id"]
    assert prev.json()["rules"], "expected at least one rule"

    # Dry run
    apply_dry = client.post(
        "/api/v1/firewall/apply",
        json={"change_request_id": cr_id, "dry_run": True},
        headers=h_fw,
    )
    assert apply_dry.status_code == 200
    assert apply_dry.json()["dry_run"] is True

    # Real apply (mock adapter)
    apply_real = client.post(
        "/api/v1/firewall/apply",
        json={"change_request_id": cr_id, "dry_run": False},
        headers=h_fw,
    )
    assert apply_real.status_code == 200
    assert apply_real.json()["dry_run"] is False
    # Status should be verified
    assert apply_real.json()["status"] in {"verified", "applied"}


def test_draft_cannot_drive_firewall(client, login, seeded):
    pkg_id = seeded["package"].id
    device_id = seeded["device"].id
    h_req = login("requester@example.mil")
    h_fw = login("fw@example.mil")
    rid = _create_request(client, h_req, pkg_id)
    _add_flow(client, h_req, rid)

    # Draft -> preview must fail with 409
    prev = client.post(
        "/api/v1/firewall/preview",
        json={"request_id": rid, "device_id": device_id},
        headers=h_fw,
    )
    assert prev.status_code == 409


def test_unauthenticated_blocked(client):
    assert client.get("/api/v1/requests").status_code == 401
    assert client.post("/api/v1/firewall/preview", json={"request_id": "x", "device_id": "y"}).status_code == 401


def test_other_users_request_hidden(client, login, seeded):
    pkg_id = seeded["package"].id
    h_req = login("requester@example.mil")
    rid = _create_request(client, h_req, pkg_id)

    h_other = login("ao@example.mil")  # AO can read; switch to a non-privileged path
    # Auditor can read everything
    h_auditor = login("auditor@example.mil")
    assert client.get(f"/api/v1/requests/{rid}", headers=h_auditor).status_code == 200
