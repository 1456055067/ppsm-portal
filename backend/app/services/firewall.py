"""Translate approved PPSM flows into vendor-neutral firewall rules.

Source-of-truth invariant: only PPSM requests in
APPROVED_FOR_IMPLEMENTATION (or further) generate rules. This is enforced
here AND at the API layer (defense in depth).
"""
from __future__ import annotations

import hashlib
import json
import re

from app.adapters.base import RuleSpec
from app.models.firewall import FirewallDevice, FirewallRule, FirewallRuleSet
from app.models.ppsm import FlowEntry, PPSMRequest, RequestStatus

_SAFE = re.compile(r"[^A-Za-z0-9_-]+")
APPROVED_STATUSES = {
    RequestStatus.APPROVED_FOR_IMPLEMENTATION.value,
    RequestStatus.IMPLEMENTATION_PENDING.value,
    RequestStatus.IMPLEMENTED.value,
    RequestStatus.VALIDATION_PENDING.value,
    RequestStatus.VALIDATED.value,
}


def _short_name(value: str | None, fallback: str) -> str:
    base = (value or fallback).strip()
    base = _SAFE.sub("-", base).strip("-").upper()
    return base[:24] or "SYSTEM"


def _addr(ip: str | None, fqdn: str | None) -> list[str]:
    parts: list[str] = []
    if ip:
        parts.append(ip.strip())
    if fqdn:
        parts.append(fqdn.strip())
    return parts or ["any"]


def _service(flow: FlowEntry) -> str:
    proto = (flow.protocol or "tcp").lower()
    port = (flow.port or "any").replace(" ", "")
    return f"{proto}/{port}"


def build_rule_specs(request: PPSMRequest) -> list[RuleSpec]:
    if request.status not in APPROVED_STATUSES:
        raise PermissionError(
            f"request {request.id} status {request.status!r} is not approved for rule generation"
        )

    sysname = _short_name(request.system_name, "SYS")
    short_id = request.id[:8]
    out: list[RuleSpec] = []
    for flow in request.flows:
        proto = (flow.protocol or "tcp").upper()
        port = (flow.port or "any").replace(" ", "")
        rule_name = f"PPSM-{short_id}-{sysname}-{proto}-{port}"[:120]
        desc = (
            f"PPSM approved flow for {request.system_name or 'system'}; "
            f"eMASS {request.emass_system_id or 'n/a'}; "
            f"source {flow.src_ip or flow.src_fqdn or 'any'}; "
            f"destination {flow.dst_ip or flow.dst_fqdn or 'any'}; "
            f"purpose {flow.purpose or 'n/a'}"
        )
        tags = {
            "ppsm_request": request.id,
            "ato_package": request.package_id,
            "system_short": sysname,
            "emass": request.emass_system_id or "",
            "owner_poc": request.poc_email or "",
            "risk": flow.risk,
            "approval_status": request.status,
        }
        out.append(
            RuleSpec(
                name=rule_name,
                description=desc,
                src_addresses=_addr(flow.src_ip, flow.src_fqdn),
                dst_addresses=_addr(flow.dst_ip, flow.dst_fqdn),
                src_zones=[flow.src_logical_point] if flow.src_logical_point else [],
                dst_zones=[flow.dst_logical_point] if flow.dst_logical_point else [],
                protocol=proto,
                service=_service(flow),
                action="allow",
                log=True,
                expiration_date=request.expiration_date,
                tags=tags,
            )
        )
    return out


def signature(payload: list[dict]) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def materialize_rule_set(
    db,
    *,
    request: PPSMRequest,
    device: FirewallDevice,
    user_id: str,
) -> FirewallRuleSet:
    specs = build_rule_specs(request)
    payload = [
        {
            "name": s.name,
            "description": s.description,
            "src_addresses": s.src_addresses,
            "dst_addresses": s.dst_addresses,
            "src_zones": s.src_zones,
            "dst_zones": s.dst_zones,
            "protocol": s.protocol,
            "service": s.service,
            "action": s.action,
            "log": s.log,
            "expiration_date": s.expiration_date.isoformat() if s.expiration_date else None,
            "tags": s.tags,
        }
        for s in specs
    ]
    rs = FirewallRuleSet(
        request_id=request.id,
        device_id=device.id,
        generated_by=user_id,
        payload={"rules": payload},
        payload_signature=signature(payload),
    )
    db.add(rs)
    db.flush()
    for s in specs:
        db.add(
            FirewallRule(
                rule_set_id=rs.id,
                name=s.name,
                description=s.description,
                src_addresses=s.src_addresses,
                dst_addresses=s.dst_addresses,
                src_zones=s.src_zones,
                dst_zones=s.dst_zones,
                protocol=s.protocol,
                service=s.service,
                action=s.action,
                log=s.log,
                expiration_date=s.expiration_date,
                tags=s.tags,
            )
        )
    db.flush()
    return rs


__all__ = ["build_rule_specs", "materialize_rule_set", "signature", "APPROVED_STATUSES"]
