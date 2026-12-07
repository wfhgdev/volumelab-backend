"""drop test table

Revision ID: d9f2a1c4e810
Revises: c3e8f1a4b290, d3c8a51f9072, f3a8b91c4d02
Create Date: 2026-12-07 21:14:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "d9f2a1c4e810"
down_revision: Union[str, Sequence[str], None] = (
    "c3e8f1a4b290",
    "d3c8a51f9072",
    "f3a8b91c4d02",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Drop unused test table."""
    bind = op.get_bind()
    if sa.inspect(bind).has_table("test"):
        op.drop_index(op.f("ix_test_test_name"), table_name="test")
        op.drop_index(op.f("ix_test_id"), table_name="test")
        op.drop_table("test")


def downgrade() -> None:
    """Recreate test table."""
    op.create_table(
        "test",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("test_name", sa.String(), nullable=False),
        sa.Column("test_type", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_test_id"), "test", ["id"], unique=False)
    op.create_index(op.f("ix_test_test_name"), "test", ["test_name"], unique=True)
