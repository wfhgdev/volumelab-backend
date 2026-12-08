"""merge_all_heads

Revision ID: b52343f22000
Revises: 1cd13e65858c, f3a8b91c4d02
Create Date: 2026-11-27 12:20:42.803625

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b52343f22000'
down_revision: Union[str, Sequence[str], None] = ('1cd13e65858c', 'f3a8b91c4d02')


branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
