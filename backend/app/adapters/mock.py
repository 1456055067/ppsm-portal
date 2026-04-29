"""In-memory mock firewall adapter, used for tests and local dev."""
from __future__ import annotations

from dataclasses import asdict
from typing import Any

from app.adapters.base import FirewallAdapter, RuleSpec


class MockAdapter(FirewallAdapter):
    vendor = "mock"

    def __init__(self, *, name: str = "mock-fw", initial: list[dict] | None = None) -> None:
        self.name = name
        self._rules: list[dict] = list(initial or [])
        self._snapshots: list[list[dict]] = []

    def validate_connection(self) -> dict:
        return {"ok": True, "device": self.name, "vendor": self.vendor}

    def fetch_current_rules(self) -> list[dict]:
        return list(self._rules)

    def _to_dict(self, r: RuleSpec) -> dict[str, Any]:
        d = asdict(r)
        if d.get("expiration_date"):
            d["expiration_date"] = d["expiration_date"].isoformat()
        return d

    def diff(self, proposed: list[RuleSpec]) -> dict:
        existing = {r["name"]: r for r in self._rules}
        prop = {r.name: self._to_dict(r) for r in proposed}
        adds = [v for k, v in prop.items() if k not in existing]
        modifies = [
            {"before": existing[k], "after": prop[k]}
            for k in prop
            if k in existing and existing[k] != prop[k]
        ]
        removes = [existing[k] for k in existing if k not in prop]
        return {"add": adds, "modify": modifies, "remove": removes}

    def apply(self, proposed: list[RuleSpec], *, dry_run: bool = True) -> dict:
        d = self.diff(proposed)
        if dry_run:
            return {"dry_run": True, "diff": d}
        self._snapshots.append(list(self._rules))
        # apply
        new_rules: list[dict] = []
        prop = {r.name: self._to_dict(r) for r in proposed}
        seen: set[str] = set()
        for r in self._rules:
            if r["name"] in prop:
                new_rules.append(prop[r["name"]])
                seen.add(r["name"])
            # remove rules absent from proposed -> drop
        for name, p in prop.items():
            if name not in seen:
                new_rules.append(p)
        self._rules = new_rules
        return {"dry_run": False, "applied": d, "post_count": len(self._rules)}

    def verify(self, proposed: list[RuleSpec]) -> dict:
        names = {r.name for r in proposed}
        existing = {r["name"] for r in self._rules}
        missing = sorted(names - existing)
        return {"ok": not missing, "missing": missing}

    def rollback(self, plan: dict) -> dict:
        if not self._snapshots:
            return {"ok": False, "error": "no snapshot to rollback"}
        self._rules = self._snapshots.pop()
        return {"ok": True, "post_count": len(self._rules)}
