"""PPSM request validation. SI-10 — input validation at the application boundary."""
from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass

from app.models.ppsm import FlowEntry, PPSMRequest
from app.services.glossary import glossary, is_valid

PROTOCOLS = {"TCP", "UDP", "ICMP", "ESP", "AH", "GRE", "SCTP"}
FQDN_RE = re.compile(
    r"^(?=.{1,253}$)(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.(?!-)[A-Za-z0-9-]{1,63}(?<!-))+$"
)
PORT_TOKEN_RE = re.compile(r"^\d{1,5}(-\d{1,5})?$")


@dataclass
class Issue:
    severity: str  # info|warning|error
    code: str
    message: str
    field: str | None = None
    flow_id: str | None = None


def _ok_ip(value: str) -> bool:
    try:
        ipaddress.ip_network(value, strict=False)
        return True
    except ValueError:
        return False


def _ok_port(value: str) -> bool:
    if value.strip().lower() in {"any", "*"}:
        return True
    parts = [p.strip() for p in value.split(",") if p.strip()]
    if not parts:
        return False
    for p in parts:
        if not PORT_TOKEN_RE.match(p):
            return False
        if "-" in p:
            lo, hi = (int(x) for x in p.split("-"))
            if not (1 <= lo <= hi <= 65535):
                return False
        else:
            n = int(p)
            if not (1 <= n <= 65535):
                return False
    return True


def _is_broad(cidr: str) -> bool:
    try:
        net = ipaddress.ip_network(cidr, strict=False)
    except ValueError:
        return False
    if isinstance(net, ipaddress.IPv4Network):
        return net.prefixlen <= 8
    return net.prefixlen <= 32


def _is_any(value: str | None) -> bool:
    if not value:
        return False
    v = value.strip().lower()
    return v in {"any", "*", "0.0.0.0/0", "::/0"}


def validate_flow(flow: FlowEntry) -> list[Issue]:
    out: list[Issue] = []
    fid = flow.id

    def add(severity: str, code: str, msg: str, field: str | None = None) -> None:
        out.append(Issue(severity, code, msg, field=field, flow_id=fid))

    required = {
        "type": flow.type,
        "protocol": flow.protocol,
        "port": flow.port,
        "boundary": flow.boundary,
        "src_logical_point": flow.src_logical_point,
        "dst_logical_point": flow.dst_logical_point,
        "purpose": flow.purpose,
    }
    for fld, val in required.items():
        if not val or not str(val).strip():
            add("error", "required", f"{fld} is required", field=fld)

    if flow.protocol and flow.protocol.upper() not in PROTOCOLS:
        add("error", "invalid_protocol", f"unknown protocol {flow.protocol!r}", field="protocol")

    if flow.port and not _ok_port(flow.port):
        add("error", "invalid_port", f"port {flow.port!r} is not valid", field="port")

    for ipfield, val in [("src_ip", flow.src_ip), ("dst_ip", flow.dst_ip)]:
        if val and not _is_any(val) and not _ok_ip(val):
            add("error", "invalid_ip", f"{ipfield} {val!r} is not a valid IP/CIDR", field=ipfield)

    for fqfield, val in [("src_fqdn", flow.src_fqdn), ("dst_fqdn", flow.dst_fqdn)]:
        if val and not FQDN_RE.match(val):
            add("error", "invalid_fqdn", f"{fqfield} {val!r} is not a valid FQDN", field=fqfield)

    if flow.boundary and not is_valid("boundaries", flow.boundary):
        add("warning", "unknown_boundary", f"boundary {flow.boundary!r} not in glossary", field="boundary")

    if flow.type and not is_valid("ppsm_types", flow.type):
        add("warning", "unknown_type", f"type {flow.type!r} not in glossary", field="type")

    if flow.src_logical_point and not is_valid("logical_source_points", flow.src_logical_point):
        add("warning", "unknown_logical_point", f"source logical point {flow.src_logical_point!r}", field="src_logical_point")
    if flow.dst_logical_point and not is_valid("logical_destination_points", flow.dst_logical_point):
        add("warning", "unknown_logical_point", f"destination logical point {flow.dst_logical_point!r}", field="dst_logical_point")

    vpn_yes = (flow.vpn_encrypted or "").strip().casefold() == "yes"
    if vpn_yes and not flow.vpn_tunnel_type:
        add("error", "missing_tunnel_type", "VPN tunnel type required when encrypted=yes", field="vpn_tunnel_type")
    if flow.vpn_tunnel_type and not is_valid("vpn_tunnel_types", flow.vpn_tunnel_type):
        add("warning", "unknown_tunnel_type", f"tunnel type {flow.vpn_tunnel_type!r} not in glossary", field="vpn_tunnel_type")

    if flow.purpose and len(flow.purpose.strip()) < 10:
        add("warning", "purpose_too_short", "purpose should describe mission/business need", field="purpose")

    # any-any heuristic
    if (
        _is_any(flow.src_ip)
        and _is_any(flow.dst_ip)
        and (not flow.port or flow.port.strip().lower() in {"any", "*"})
    ):
        add("error", "any_any_rule", "any-source/any-dest/any-port requires elevated approval", field="port")

    # broad CIDR
    for fld, val in [("src_ip", flow.src_ip), ("dst_ip", flow.dst_ip)]:
        if val and _is_broad(val):
            add("warning", "broad_cidr", f"{fld} {val!r} is a very broad range", field=fld)

    # internet-facing management
    mgmt_ports = {"22", "23", "3389", "5985", "5986"}
    if flow.boundary == "External (Internet)" and flow.port and flow.port.split(",")[0].split("-")[0] in mgmt_ports:
        add("error", "internet_mgmt_port", "management port exposed to internet requires elevated approval", field="port")

    # boundary/logical-point consistency
    if flow.boundary == "External (Internet)" and flow.dst_logical_point in {"Database Tier", "Management Plane"}:
        add(
            "error",
            "boundary_mismatch",
            f"boundary {flow.boundary!r} not consistent with destination logical point {flow.dst_logical_point!r}",
            field="boundary",
        )

    return out


def validate_request(req: PPSMRequest) -> list[Issue]:
    issues: list[Issue] = []
    if not req.system_name:
        issues.append(Issue("error", "required", "system_name is required", field="system_name"))
    if not req.emass_system_id:
        issues.append(Issue("warning", "recommended", "eMASS System ID is strongly recommended", field="emass_system_id"))
    if not req.flows:
        issues.append(Issue("error", "no_flows", "at least one flow entry is required"))
    for flow in req.flows:
        issues.extend(validate_flow(flow))
    return issues


__all__ = ["Issue", "validate_flow", "validate_request"]
# Re-export for tests
glossary  # noqa: F401
