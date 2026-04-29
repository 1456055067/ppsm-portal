"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-04-29

Creates all tables from the SQLAlchemy metadata. Subsequent migrations should
be hand-written to make changes explicit.
"""
from alembic import op

from app.db.session import Base
import app.models  # noqa: F401  - register tables on Base.metadata

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind)
