from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models._common import IdMixin, TimestampMixin


class JobQueue(Base, IdMixin, TimestampMixin):
    """Postgres-backed background job queue."""

    __tablename__ = "job_queue"

    job_type: Mapped[str] = mapped_column(String(80), index=True)
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="queued", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ImportJob(Base, IdMixin, TimestampMixin):
    __tablename__ = "import_jobs"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    package_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("ato_packages.id"), nullable=True)
    filename: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    errors: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("ppsm_requests.id"), nullable=True)


class ExportJob(Base, IdMixin, TimestampMixin):
    __tablename__ = "export_jobs"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    request_id: Mapped[str] = mapped_column(String(36), ForeignKey("ppsm_requests.id"))
    filename: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
