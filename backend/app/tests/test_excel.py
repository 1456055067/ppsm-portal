from app.models.ppsm import FlowEntry, PPSMRequest
from app.services.excel import export_workbook, parse_workbook


def _make_request() -> tuple[PPSMRequest, list[FlowEntry]]:
    r = PPSMRequest()
    r.id = "req-1"
    r.title = "Test"
    r.system_name = "EXSYS"
    r.emass_system_id = "12345"
    r.poc_email = "poc@example.mil"
    r.office_org = "Demo Org"
    r.info_system_owner = "Owner"
    r.poc_name = "POC"
    r.poc_phone = "555-1212"
    r.ditpr_id = "67890"
    r.system_version = "1.0"
    r.reviewed_updated_by = "Reviewer"
    f = FlowEntry()
    f.id = "f1"
    f.row_no = 1
    f.type = "New"
    f.application_name = "MyApp"
    f.protocol = "TCP"
    f.port = "443"
    f.boundary = "Internal Enclave"
    f.src_ip = "10.0.0.0/24"
    f.dst_ip = "10.0.1.10"
    f.src_logical_point = "Server"
    f.dst_logical_point = "Application Tier"
    f.vpn_encrypted = "No"
    f.purpose = "Mission-critical app traffic"
    return r, [f]


def test_round_trip_workbook():
    r, flows = _make_request()
    data = export_workbook(r, flows, exported_by="tester@example.mil")
    parsed = parse_workbook(data)
    assert parsed.metadata.get("system_name") == "EXSYS"
    assert parsed.metadata.get("emass_system_id") in {"12345", 12345}
    assert len(parsed.flows) == 1
    flow = parsed.flows[0]
    assert flow["protocol"] == "TCP"
    assert flow["port"] == "443"
    assert flow["application_name"] == "MyApp"
    assert flow["boundary"] == "Internal Enclave"
    assert flow["dst_ip"] == "10.0.1.10"
