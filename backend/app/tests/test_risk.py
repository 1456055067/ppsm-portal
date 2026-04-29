from app.models.ppsm import FlowEntry, RiskLevel
from app.services.risk import score_flow


def _flow(**overrides) -> FlowEntry:
    base = dict(
        protocol="TCP",
        port="443",
        boundary="Internal Enclave",
        src_ip="10.0.0.0/24",
        dst_ip="10.0.1.10",
        src_logical_point="Server",
        dst_logical_point="Application Tier",
    )
    base.update(overrides)
    f = FlowEntry()
    for k, v in base.items():
        setattr(f, k, v)
    return f


def test_low_risk_internal():
    r = score_flow(_flow())
    assert r.level == RiskLevel.LOW


def test_critical_any_any():
    r = score_flow(_flow(src_ip="any", dst_ip="any", port="any"))
    assert r.level == RiskLevel.CRITICAL
    assert "any_any_rule" in r.factors


def test_external_admin_port_high():
    r = score_flow(
        _flow(boundary="External (Internet)", port="22", src_ip="0.0.0.0/0", dst_logical_point="Management Plane")
    )
    assert r.level in {RiskLevel.HIGH, RiskLevel.CRITICAL}
    assert "remote_admin_port" in r.factors


def test_database_port_factor():
    r = score_flow(_flow(port="5432"))
    assert "database_port" in r.factors
