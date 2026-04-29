"""Palo Alto Panorama adapter (skeleton).

Wraps the Panorama XML API. Authentication uses an API key fetched at runtime
from the encrypted credentials field. This skeleton implements `validate_connection`
and the read-only and diff paths, plus a `_render_xml` helper, and leaves the
write paths to a TODO that must be reviewed by network engineering before use.

NEVER call `apply(..., dry_run=False)` in production until the change-control
runbook in `docs/firewall/PANORAMA.md` is satisfied.
"""
from __future__ import annotations

import json
from typing import Any

import httpx

from app.adapters.base import AdapterError, FirewallAdapter, RuleSpec


class PanoramaAdapter(FirewallAdapter):
    vendor = "palo_alto_panorama"

    def __init__(
        self,
        *,
        hostname: str,
        api_key: str,
        device_group: str = "shared",
        verify_tls: bool = True,
        timeout: float = 10.0,
    ) -> None:
        self.hostname = hostname
        self._api_key = api_key
        self.device_group = device_group
        self._client = httpx.Client(verify=verify_tls, timeout=timeout)

    def _url(self) -> str:
        return f"https://{self.hostname}/api/"

    # -- public API -----------------------------------------------------

    def validate_connection(self) -> dict:
        params = {"type": "op", "cmd": "<show><system><info></info></system></show>", "key": self._api_key}
        try:
            r = self._client.get(self._url(), params=params)
            r.raise_for_status()
        except httpx.HTTPError as e:
            raise AdapterError(f"panorama unreachable: {e}") from e
        return {"ok": True, "device": self.hostname, "vendor": self.vendor, "raw": r.text[:500]}

    def fetch_current_rules(self) -> list[dict]:
        # TODO: parse <security><rules> from device-group XPath response.
        # Placeholder returns an empty list so diff is deterministic.
        return []

    def diff(self, proposed: list[RuleSpec]) -> dict:
        existing = self.fetch_current_rules()
        existing_names = {r["name"] for r in existing}
        adds: list[dict[str, Any]] = []
        for r in proposed:
            if r.name not in existing_names:
                adds.append(self._render_rule(r))
        return {"add": adds, "modify": [], "remove": []}

    def apply(self, proposed: list[RuleSpec], *, dry_run: bool = True) -> dict:
        if dry_run:
            return {"dry_run": True, "diff": self.diff(proposed)}
        # Real apply requires:
        # 1. POST set-config XML to add each rule under the device-group XPath
        # 2. commit-all to push to firewalls
        # 3. wait for job completion + parse result
        # Each step is gated by the change-window controller in services/firewall.py.
        raise AdapterError(
            "Panorama apply not enabled in this build; complete docs/firewall/PANORAMA.md "
            "and remove this guard before use."
        )

    def verify(self, proposed: list[RuleSpec]) -> dict:
        existing = {r["name"] for r in self.fetch_current_rules()}
        missing = sorted({r.name for r in proposed} - existing)
        return {"ok": not missing, "missing": missing}

    def rollback(self, plan: dict) -> dict:
        # TODO: revert via stored candidate config snapshot; see runbook.
        return {"ok": False, "error": "rollback not implemented in skeleton"}

    # -- helpers --------------------------------------------------------

    def _render_rule(self, r: RuleSpec) -> dict[str, Any]:
        return {
            "name": r.name,
            "from": r.src_zones or ["any"],
            "to": r.dst_zones or ["any"],
            "source": r.src_addresses or ["any"],
            "destination": r.dst_addresses or ["any"],
            "service": [r.service] if r.service else ["any"],
            "application": ["any"],
            "action": r.action,
            "log-setting": "default" if r.log else None,
            "description": r.description,
            "tag": [f"{k}={v}" for k, v in (r.tags or {}).items()],
        }

    def _render_xml(self, rule: RuleSpec) -> str:  # pragma: no cover - reserved for prod
        return json.dumps(self._render_rule(rule))
