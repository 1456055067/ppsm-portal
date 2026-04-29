from app.adapters.mock import MockAdapter
from app.adapters.base import RuleSpec


def _spec(name: str = "r1", src="10.0.0.0/24", dst="10.0.1.10") -> RuleSpec:
    return RuleSpec(
        name=name,
        description="d",
        src_addresses=[src],
        dst_addresses=[dst],
        protocol="TCP",
        service="tcp/443",
    )


def test_mock_validate_connection_ok():
    a = MockAdapter()
    assert a.validate_connection()["ok"]


def test_mock_diff_and_apply():
    a = MockAdapter()
    diff = a.diff([_spec()])
    assert len(diff["add"]) == 1

    # Default to dry_run; nothing applied
    res = a.apply([_spec()])
    assert res["dry_run"] is True
    assert a.fetch_current_rules() == []

    # Real apply
    res = a.apply([_spec()], dry_run=False)
    assert res["dry_run"] is False
    assert len(a.fetch_current_rules()) == 1


def test_mock_rollback():
    a = MockAdapter()
    a.apply([_spec()], dry_run=False)
    assert len(a.fetch_current_rules()) == 1
    a.apply([_spec("r2")], dry_run=False)  # replaces r1 (not in proposed)
    assert {r["name"] for r in a.fetch_current_rules()} == {"r2"}
    a.rollback({})
    assert {r["name"] for r in a.fetch_current_rules()} == {"r1"}
