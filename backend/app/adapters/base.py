"""Vendor-neutral firewall adapter contract.

Adapters MUST honor `dry_run`. `apply` without explicit `dry_run=False` is
treated as dry-run by callers as a defense-in-depth measure.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Protocol


class AdapterError(Exception):
    pass


@dataclass
class RuleSpec:
    name: str
    description: str
    src_addresses: list[str]
    dst_addresses: list[str]
    src_zones: list[str] = field(default_factory=list)
    dst_zones: list[str] = field(default_factory=list)
    protocol: str = "TCP"
    service: str = ""
    action: str = "allow"
    log: bool = True
    expiration_date: date | None = None
    tags: dict = field(default_factory=dict)


class FirewallAdapter(Protocol):
    vendor: str

    def validate_connection(self) -> dict: ...
    def fetch_current_rules(self) -> list[dict]: ...
    def diff(self, proposed: list[RuleSpec]) -> dict: ...
    def apply(self, proposed: list[RuleSpec], *, dry_run: bool = True) -> dict: ...
    def verify(self, proposed: list[RuleSpec]) -> dict: ...
    def rollback(self, plan: dict) -> dict: ...
