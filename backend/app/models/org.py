from __future__ import annotations

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models._common import IdMixin, TimestampMixin


class Organization(Base, IdMixin, TimestampMixin):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(200), unique=True)
    short_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    users = relationship("User", back_populates="organization")
    systems = relationship("InformationSystem", back_populates="organization")


class InformationSystem(Base, IdMixin, TimestampMixin):
    __tablename__ = "information_systems"

    name: Mapped[str] = mapped_column(String(200))
    short_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    emass_id: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    ditpr_id: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    version_release: Mapped[str | None] = mapped_column(String(50), nullable=True)
    owner_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    poc_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    poc_phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    poc_email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id"))

    organization = relationship("Organization", back_populates="systems")
    ato_packages = relationship("ATOPackage", back_populates="system")
