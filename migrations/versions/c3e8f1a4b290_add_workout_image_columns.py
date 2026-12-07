from alembic import op
import sqlalchemy as sa


revision = "c3e8f1a4b290"
down_revision = "7b2d9e4a6c81"
branch_labels = None
depends_on = None

IMAGE_COLUMNS = ("image_start_url", "image_end_url")


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing = {column["name"]: column for column in inspector.get_columns("workout")}

    for column_name in IMAGE_COLUMNS:
        if column_name in existing:
            column = existing[column_name]
            if not isinstance(column["type"], sa.String) or not column["nullable"]:
                raise RuntimeError(f"The existing workout column {column_name} is incompatible")
            if getattr(column["type"], "length", None) not in (None, 500):
                raise RuntimeError(f"The existing workout.{column_name} must have a length of 500")
            continue
        op.add_column("workout", sa.Column(column_name, sa.String(500), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing = {column["name"] for column in inspector.get_columns("workout")}

    for column_name in reversed(IMAGE_COLUMNS):
        if column_name in existing:
            op.drop_column("workout", column_name)
