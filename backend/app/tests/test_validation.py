from app.models.ppsm import FlowEntry
from app.services.validation import validate_flow


def _flow(**overrides) -> FlowEntry:
    base = dict(
        type="New",
        application_name="App",
        protocol="TCP",
        port="443",
        boundary="Internal Enclave",
        src_ip="10.0.0.0/24",
        dst_ip="10.0.1.10",
        src_logical_point="Server",
        dst_logical_point="Application Tier",
        purpose="Allow application traffic to support mission",
    )
    base.update(overrides)
    f = FlowEntry()
    f.id = "flow-test"
    for k, v in base.items():
        setattr(f, k, v)
    return f


def test_valid_flow_has_no_errors():
    issues = validate_flow(_flow())
    assert not [i for i in issues if i.severity == "error"], issues


def test_invalid_protocol():
    issues = validate_flow(_flow(protocol="QUIC"))
    assert any(i.code == "invalid_protocol" for i in issues)


def test_invalid_port():
    issues = validate_flow(_flow(port="abc"))
    assert any(i.code == "invalid_port" for i in issues)


def test_port_range_valid():
    issues = validate_flow(_flow(port="1000-2000"))
    assert not [i for i in issues if i.severity == "error"]


def test_invalid_ip():
    issues = validate_flow(_flow(src_ip="999.0.0.1"))
    assert any(i.code == "invalid_ip" for i in issues)


def test_any_any_blocked():
    issues = validate_flow(_flow(src_ip="any", dst_ip="any", port="any"))
    assert any(i.code == "any_any_rule" for i in issues)


def test_vpn_requires_tunnel_type():
    issues = validate_flow(_flow(vpn_encrypted="Yes", vpn_tunnel_type=None))
    assert any(i.code == "missing_tunnel_type" for i in issues)


def test_internet_management_port_blocked():
    issues = validate_flow(
        _flow(boundary="External (Internet)", port="22", src_ip="0.0.0.0/0")
    )
    assert any(i.code == "internet_mgmt_port" for i in issues)


def test_fqdn_validation():
    issues = validate_flow(_flow(src_fqdn="not a fqdn"))
    assert any(i.code == "invalid_fqdn" for i in issues)
