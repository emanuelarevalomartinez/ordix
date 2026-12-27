"""add trace_context to order_events_outbox

Revision ID: 0d7e0c3d1fc5
Revises: 77ae68c3e017
Create Date: 2026-12-27 01:37:34.071721

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '0d7e0c3d1fc5'
down_revision: Union[str, Sequence[str], None] = '77ae68c3e017'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "order_events_outbox",
        sa.Column(
            "trace_context",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("order_events_outbox", "trace_context")
