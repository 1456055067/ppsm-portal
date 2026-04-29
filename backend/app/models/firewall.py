from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import JSON, Date, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models._common import IdMixin, TimestampMixin


class DeviceVendor(str, Enum):
    PALO_ALTO = "palo_alto_panorama"
    CISCO_ASA = "cisco_asa"
    CISCO_FMC = "cisco_fmc"
    FORTINET = "fortinet_fortimanager"
    IPTABLES = "iptables_nftables"
    MOCK = "mock"


class ChangeStatus(str, Enum):
    DRAFT = "draft"
    PREVIEW_READY = "preview_ready"
    AWAITING_IMPLEMENTER = "awaiting_implementer"
    SCHEDULED = "scheduled"
    APPLYING = "applying"
    APPLIED = "applied"
    VERIFIED = "verified"
    ROLLED_BACK = "rolled_back"
    FAILED = "failed"


class FirewallDevice(Base, IdMixin, TimestampMixin):
    __tablename__ = "firewall_devices"

    name: Mapped[str] = mapped_column(String(100), unique=True)
    vendor: Mapped[str] = mapped_column(String(40))
    hostname: Mapped[str] = mapped_column(String(254))
    api_version: Mapped[str | None] = mapped_column(String(20), nullable=True)
    # Encrypted at rest (AES-GCM); see app.core.crypto. SC-12/SC-13.
    encrypted_credentials: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class FirewallRuleSet(Base, IdMixin, TimestampMixin):
    """A collection of internal-model rules generated from one approved PPSM request."""

    __tablename__ = "firewall_rule_sets"

    request_id: Mapped[str] = mapped_column(String(36), ForeignKey("ppsm_requests.id"), index=True)
    device_id: Mapped[str] = mapped_column(String(36), ForeignKey("firewall_devices.id"))
    generated_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    payload: Mapped[dict] = mapped_column(JSON)
    payload_signature: Mapped[str] = mapped_column(String(128))

    rules = relationship("FirewallRule", back_populates="rule_set", cascade="all, delete-orphan")
    changes = relationship("FirewallChangeRequest", back_populates="rule_set")


class FirewallRule(Base, IdMixin, TimestampMixin):
    __tablename__ = "firewall_rules"

    rule_set_id: Mapped[str] = mapped_column(String(36), ForeignKey("firewall_rule_sets.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text)
    src_addresses: Mapped[list[str]] = mapped_column(JSON, default=list)
    dst_addresses: Mapped[list[str]] = mapped_column(JSON, default=list)
    src_zones: Mapped[list[str]] = mapped_column(JSON, default=list)
    dst_zones: Mapped[list[str]] = mapped_column(JSON, default=list)
    protocol: Mapped[str] = mapped_column(String(20))
    service: Mapped[str] = mapped_column(String(100))
    action: Mapped[str] = mapped_column(String(20), default="allow")
    log: Mapped[bool] = mapped_column(default=True)
    expiration_date: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    tags: Mapped[dict] = mapped_column(JSON, default=dict)

    rule_set = relationship("FirewallRuleSet", back_populates="rules")


class FirewallChangeRequest(Base, IdMixin, TimestampMixin):
    __tablename__ = "firewall_change_requests"

    rule_set_id: Mapped[str] = mapped_column(String(36), ForeignKey("firewall_rule_sets.id"))
    status: Mapped[str] = mapped_column(String(40), default=ChangeStatus.DRAFT.value, index=True)
    requested_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    implementer_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    change_window_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    change_window_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    diff: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    rollback_plan: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    ticket_ref: Mapped[str | None] = mapped_column(String(100), nullable=True)

    rule_set = relationship("FirewallRuleSet", back_populates="changes")
    implementations = relationship("ImplementationResult", back_populates="change_request")


class ImplementationResult(Base, IdMixin, TimestampMixin):
    __tablename__ = "implementation_results"

    change_request_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("firewall_change_requests.id"), index=True
    )
    phase: Mapped[str] = mapped_column(String(40))  # apply|verify|rollback
    success: Mapped[bool] = mapped_column(default=False)
    output: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    change_request = relationship("FirewallChangeRequest", back_populates="implementations")
