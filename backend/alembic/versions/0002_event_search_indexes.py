"""add event search indexes

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-11
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index("ix_events_ticket_price", "events", ["ticket_price"])
    op.create_index("ix_events_datetime_price", "events", ["event_datetime", "ticket_price"])


def downgrade() -> None:
    op.drop_index("ix_events_datetime_price", table_name="events")
    op.drop_index("ix_events_ticket_price", table_name="events")
