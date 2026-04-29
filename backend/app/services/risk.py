"""Risk scoring for PPSM flows."""
from __future__ import annotations

import ipaddress
from dataclasses import dataclass, field

from app.models.ppsm import FlowEntry, PPSMRequest, RiskLevel

REMOTE_ADMIN_PORTS = {"22", "23", "3389", "5985", "5986"}
DB_PORTS = {"1433", "1521", "3306", "5432", "27017", "6379", "9200"}
UNENCRYPTED_PROTO_PORTS = {"21", "23", "80", "110", "143"}


def _is_any(value: str | None) -> bool:
    if not value:
        return True
    return value.strip().lower() in {"any", "*", "0.0.0.0/0", "::/0"}


def _is_public(cidr: str | None) -> bool:
    if not cidr or _is_any(cidr):
        return True
    try:
        net = ipaddress.ip_network(cidr, strict=False)
    except ValueError:
        return False
    return not (net.is_private or net.is_loopback or net.is_link_local)


def _is_broad(cidr: str | None) -> bool:
    if not cidr:
        return False
    try:
        net = ipaddress.ip_network(cidr, strict=False)
    except ValueError:
        return False
    return (isinstance(net, ipaddress.IPv4Network) and net.prefixlen <= 16) or (
        isinstance(net, ipaddress.IPv6Network) and net.prefixlen <= 48
    )


def _first_port(value: str | None) -> str | None:
    if not value:
        return None
    tok = value.split(",")[0].strip().split("-")[0]
    return tok if tok.isdigit() else None


@dataclass
class FlowRisk:
    level: RiskLevel
    score: int
    factors: list[str] = field(default_factory=list)


_LEVEL_FROM_SCORE = [
    (10, RiskLevel.CRITICAL),
    (6, RiskLevel.HIGH),
    (3, RiskLevel.MODERATE),
]


def score_flow(flow: FlowEntry) -> FlowRisk:
    factors: list[str] = []
    score = 0

    if flow.boundary == "External (Internet)":
        score += 3
        factors.append("external_internet_boundary")
    if _is_public(flow.src_ip) and not _is_any(flow.src_ip):
        score += 2
        factors.append("public_internet_source")
    if _is_any(flow.src_ip):
        score += 2
        factors.append("any_source")
    if _is_any(flow.dst_ip):
        score += 2
        factors.append("any_destination")
    if _is_broad(flow.src_ip):
        score += 1
        factors.append("broad_source_cidr")
    if _is_broad(flow.dst_ip):
        score += 1
        factors.append("broad_destination_cidr")

    port = _first_port(flow.port)
    if port in REMOTE_ADMIN_PORTS:
        score += 3
        factors.append("remote_admin_port")
    if port in DB_PORTS:
        score += 2
        factors.append("database_port")
    if port in UNENCRYPTED_PROTO_PORTS and (flow.vpn_encrypted or "").lower() != "yes":
        score += 1
        factors.append("unencrypted_protocol_port")

    cross_boundary = flow.boundary in {
        "External (Internet)",
        "Partner Network",
        "DMZ",
    } and flow.dst_logical_point in {"Database Tier", "Management Plane"}
    if cross_boundary:
        score += 3
        factors.append("cross_boundary_to_sensitive")

    if flow.boundary == "External (Internet)" and flow.dst_logical_point in {
        "Database Tier",
        "Application Tier",
        "Management Plane",
    }:
        score += 2
        factors.append("external_to_internal_inbound")

    if (flow.port or "").strip().lower() in {"any", "*"} and _is_any(flow.src_ip) and _is_any(flow.dst_ip):
        score += 6
        factors.append("any_any_rule")

    level = RiskLevel.LOW
    for threshold, lvl in _LEVEL_FROM_SCORE:
        if score >= threshold:
            level = lvl
            break

    return FlowRisk(level=level, score=score, factors=factors)


def score_request(req: PPSMRequest) -> tuple[RiskLevel, str]:
    if not req.flows:
        return RiskLevel.LOW, "no flow entries"
    levels = []
    rationale_parts = []
    for flow in req.flows:
        fr = score_flow(flow)
        flow.risk = fr.level.value
        flow.risk_factors = fr.factors
        levels.append(fr.level)
        if fr.factors:
            rationale_parts.append(f"row{flow.row_no}: {','.join(fr.factors)}")
    order = [RiskLevel.CRITICAL, RiskLevel.HIGH, RiskLevel.MODERATE, RiskLevel.LOW]
    overall = next(l for l in order if l in levels)  # noqa: E741
    return overall, "; ".join(rationale_parts) or "no notable risk factors"
