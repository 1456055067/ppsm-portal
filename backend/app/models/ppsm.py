from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models._common import IdMixin, TimestampMixin


class RequestStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    SECURITY_REVIEW = "security_review"
    NETWORK_REVIEW = "network_review"
    ISSM_REVIEW = "issm_review"
    AO_APPROVAL = "ao_approval"
    APPROVED_FOR_IMPLEMENTATION = "approved_for_implementation"
    IMPLEMENTATION_PENDING = "implementation_pending"
    IMPLEMENTED = "implemented"
    VALIDATION_PENDING = "validation_pending"
    VALIDATED = "validated"
    REJECTED = "rejected"
    RETURNED_FOR_REWORK = "returned_for_rework"
    EXPIRED = "expired"
    DECOMMISSIONED = "decommissioned"


class RiskLevel(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class ATOPackage(Base, IdMixin, TimestampMixin):
    __tablename__ = "ato_packages"

    name: Mapped[str] = mapped_column(String(200))
    system_id: Mapped[str] = mapped_column(String(36), ForeignKey("information_systems.id"))
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    system = relationship("InformationSystem", back_populates="ato_packages")
    requests = relationship("PPSMRequest", back_populates="package")


class PPSMRequest(Base, IdMixin, TimestampMixin):
    __tablename__ = "ppsm_requests"

    title: Mapped[str] = mapped_column(String(200))
    package_id: Mapped[str] = mapped_column(String(36), ForeignKey("ato_packages.id"))
    requester_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(40), default=RequestStatus.DRAFT.value, index=True)
    risk: Mapped[str] = mapped_column(String(20), default=RiskLevel.LOW.value)
    risk_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Header / metadata block from the PPSM workbook
    office_org: Mapped[str | None] = mapped_column(String(200), nullable=True)
    info_system_owner: Mapped[str | None] = mapped_column(String(200), nullable=True)
    poc_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    poc_phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    poc_email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    system_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    emass_system_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    ditpr_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    system_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    date_reviewed_updated: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    reviewed_updated_by: Mapped[str | None] = mapped_column(String(200), nullable=True)
    extra_metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    review_date: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    expiration_date: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    package = relationship("ATOPackage", back_populates="requests")
    requester = relationship("User")
    flows = relationship(
        "FlowEntry", back_populates="request", cascade="all, delete-orphan", order_by="FlowEntry.row_no"
    )
    approvals = relationship(
        "ApprovalAction", back_populates="request", order_by="ApprovalAction.created_at"
    )
    validations = relationship("ValidationResult", back_populates="request")


class FlowEntry(Base, IdMixin, TimestampMixin):
    """One row of the PPSMList table."""

    __tablename__ = "flow_entries"

    request_id: Mapped[str] = mapped_column(String(36), ForeignKey("ppsm_requests.id"), index=True)
    row_no: Mapped[int] = mapped_column(Integer, default=1)
    import_row_no: Mapped[int | None] = mapped_column(Integer, nullable=True)

    type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    application_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    protocol: Mapped[str | None] = mapped_column(String(20), nullable=True)
    data_service: Mapped[str | None] = mapped_column(String(100), nullable=True)
    port: Mapped[str | None] = mapped_column(String(100), nullable=True)
    boundary: Mapped[str | None] = mapped_column(String(100), nullable=True)

    src_device: Mapped[str | None] = mapped_column(String(200), nullable=True)
    src_location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    src_ip: Mapped[str | None] = mapped_column(String(100), nullable=True)
    src_fqdn: Mapped[str | None] = mapped_column(String(254), nullable=True)
    src_logical_point: Mapped[str | None] = mapped_column(String(100), nullable=True)

    dst_device: Mapped[str | None] = mapped_column(String(200), nullable=True)
    dst_location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    dst_ip: Mapped[str | None] = mapped_column(String(100), nullable=True)
    dst_fqdn: Mapped[str | None] = mapped_column(String(254), nullable=True)
    dst_logical_point: Mapped[str | None] = mapped_column(String(100), nullable=True)

    vpn_encrypted: Mapped[str | None] = mapped_column(String(10), nullable=True)
    vpn_tunnel_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    purpose: Mapped[str | None] = mapped_column(Text, nullable=True)

    risk: Mapped[str] = mapped_column(String(20), default=RiskLevel.LOW.value)
    risk_factors: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)

    request = relationship("PPSMRequest", back_populates="flows")


class ApprovalAction(Base, IdMixin, TimestampMixin):
    __tablename__ = "approval_actions"

    request_id: Mapped[str] = mapped_column(String(36), ForeignKey("ppsm_requests.id"), index=True)
    actor_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    role: Mapped[str] = mapped_column(String(50))
    decision: Mapped[str] = mapped_column(String(40))  # approve/reject/return
    previous_status: Mapped[str] = mapped_column(String(40))
    new_status: Mapped[str] = mapped_column(String(40))
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)

    request = relationship("PPSMRequest", back_populates="approvals")
    actor = relationship("User")


class ValidationResult(Base, IdMixin, TimestampMixin):
    __tablename__ = "validation_results"

    request_id: Mapped[str] = mapped_column(String(36), ForeignKey("ppsm_requests.id"), index=True)
    flow_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("flow_entries.id"), nullable=True)
    severity: Mapped[str] = mapped_column(String(20))  # info|warning|error
    code: Mapped[str] = mapped_column(String(80))
    field: Mapped[str | None] = mapped_column(String(80), nullable=True)
    message: Mapped[str] = mapped_column(Text)

    request = relationship("PPSMRequest", back_populates="validations")
