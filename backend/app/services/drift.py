"""Drift detection between approved PPSM rules and live device rules. CA-7."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.adapters.registry import get_adapter
from app.models.firewall import FirewallDevice, FirewallRuleSet


def detect_drift(db: Session, device: FirewallDevice) -> dict:
    adapter = get_adapter(device)
    live = {r["name"]: r for r in adapter.fetch_current_rules()}
    approved: dict[str, dict] = {}
    for rs in db.query(FirewallRuleSet).filter(FirewallRuleSet.device_id == device.id).all():
        for r in (rs.payload or {}).get("rules", []):
            approved[r["name"]] = r

    missing_on_device = sorted(set(approved) - set(live))
    unauthorized_on_device = sorted(set(live) - set(approved))
    broader = []
    for name in set(approved) & set(live):
        a = approved[name]
        l = live[name]  # noqa: E741
        # very simple "broader" heuristic: any-source/any-dest grew
        if "any" in (l.get("src_addresses") or []) and "any" not in (a.get("src_addresses") or []):
            broader.append(name)
        elif "any" in (l.get("dst_addresses") or []) and "any" not in (a.get("dst_addresses") or []):
            broader.append(name)

    return {
        "device_id": device.id,
        "device_name": device.name,
        "missing_on_device": missing_on_device,
        "unauthorized_on_device": unauthorized_on_device,
        "broader_than_approved": broader,
    }
