"""Mock firewall HTTP service for local end-to-end testing.

The MockAdapter inside the backend keeps state in memory; this service
simulates an external device the Panorama-style adapters can hit during
demos without exposing a real firewall.
"""
from __future__ import annotations

from fastapi import FastAPI

app = FastAPI(title="Mock Firewall")
_RULES: list[dict] = []


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get("/api/rules")
def list_rules():
    return _RULES


@app.post("/api/rules")
def upsert(rules: list[dict]):
    by_name = {r["name"]: r for r in _RULES}
    for r in rules:
        by_name[r["name"]] = r
    _RULES.clear()
    _RULES.extend(by_name.values())
    return {"count": len(_RULES)}
