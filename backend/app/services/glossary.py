"""Validation reference values mirrored from the PPSM workbook Glossary."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

_DEFAULT_PATH = Path(__file__).resolve().parents[3] / "seed" / "glossary.json"


@lru_cache
def glossary() -> dict[str, list[str]]:
    if _DEFAULT_PATH.exists():
        with _DEFAULT_PATH.open() as f:
            return json.load(f)
    # Embedded fallback so tests work even outside the repo.
    return {
        "boundaries": [
            "Internal Enclave",
            "DMZ",
            "External (Internet)",
            "NIPRNet",
            "SIPRNet",
            "Cloud Tenant",
            "Partner Network",
            "Management Network",
        ],
        "ppsm_types": ["New", "Modify", "Recertify", "Retire"],
        "logical_source_points": [
            "Workstation",
            "Server",
            "Application Tier",
            "Database Tier",
            "Management Plane",
            "Jump Host",
            "Cloud VPC",
            "External Service",
        ],
        "logical_destination_points": [
            "Workstation",
            "Server",
            "Application Tier",
            "Database Tier",
            "Management Plane",
            "Jump Host",
            "Cloud VPC",
            "External Service",
        ],
        "vpn_encrypted_tunnel_traffic": ["Yes", "No"],
        "vpn_tunnel_types": ["IPsec", "TLS", "SSH", "WireGuard", "MACsec", "Other"],
    }


def is_valid(category: str, value: str | None) -> bool:
    if not value:
        return False
    return value.strip().casefold() in {v.casefold() for v in glossary()[category]}
