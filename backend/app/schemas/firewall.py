from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class DeviceIn(BaseModel):
    name: str
    vendor: str
    hostname: str
    api_version: str | None = None
    notes: str | None = None
    api_key: str | None = None
    username: str | None = None
    password: str | None = None


class DeviceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    vendor: str
    hostname: str
    api_version: str | None = None
    notes: str | None = None


class FirewallRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    description: str
    src_addresses: list[str]
    dst_addresses: list[str]
    src_zones: list[str]
    dst_zones: list[str]
    protocol: str
    service: str
    action: str
    log: bool
    expiration_date: date | None = None
    tags: dict


class GenerateRulesIn(BaseModel):
    request_id: str
    device_id: str


class PreviewOut(BaseModel):
    rule_set_id: str
    change_request_id: str
    rules: list[FirewallRuleOut]
    diff: dict
    rollback_plan: dict


class ApplyIn(BaseModel):
    change_request_id: str
    dry_run: bool = True
    change_window_start: datetime | None = None
    change_window_end: datetime | None = None
    ticket_ref: str | None = None
