from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class FlowEntryIn(BaseModel):
    type: str | None = None
    application_name: str | None = None
    protocol: str | None = None
    data_service: str | None = None
    port: str | None = None
    boundary: str | None = None
    src_device: str | None = None
    src_location: str | None = None
    src_ip: str | None = None
    src_fqdn: str | None = None
    src_logical_point: str | None = None
    dst_device: str | None = None
    dst_location: str | None = None
    dst_ip: str | None = None
    dst_fqdn: str | None = None
    dst_logical_point: str | None = None
    vpn_encrypted: str | None = None
    vpn_tunnel_type: str | None = None
    purpose: str | None = None


class FlowEntryOut(FlowEntryIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
    row_no: int
    risk: str
    risk_factors: list[str] | None = None


class PPSMRequestIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    package_id: str
    office_org: str | None = None
    info_system_owner: str | None = None
    poc_name: str | None = None
    poc_phone: str | None = None
    poc_email: EmailStr | None = None
    system_name: str | None = None
    emass_system_id: str | None = None
    ditpr_id: str | None = None
    system_version: str | None = None
    review_date: date | None = None
    expiration_date: date | None = None


class PPSMRequestOut(PPSMRequestIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
    status: str
    risk: str
    risk_rationale: str | None = None
    submitted_at: datetime | None = None
    flows: list[FlowEntryOut] = []


class ApprovalIn(BaseModel):
    decision: str  # approve|reject|return
    comments: str | None = None


class ValidationIssue(BaseModel):
    severity: str
    code: str
    field: str | None = None
    flow_id: str | None = None
    message: str


class ValidationReport(BaseModel):
    request_id: str
    risk: str
    issues: list[ValidationIssue]
