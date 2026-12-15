"""Add stored birth information for the Akstovan person-lookup response.

Revision ID: d5f61215b001
Revises: 3266173d6d7b
"""

from alembic import op
import sqlalchemy as sa

revision = "d5f61215b001"
down_revision = "3266173d6d7b"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("persons") as batch_op:
        batch_op.add_column(sa.Column("date_of_birth", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("place_of_birth", sa.String(150), nullable=True))


def downgrade():
    with op.batch_alter_table("persons") as batch_op:
        batch_op.drop_column("place_of_birth")
        batch_op.drop_column("date_of_birth")
