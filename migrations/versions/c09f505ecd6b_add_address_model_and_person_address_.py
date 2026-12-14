"""Create persons and addresses tables

Revision ID: c09f505ecd6b
Revises:
"""

from alembic import op
import sqlalchemy as sa

revision = 'c09f505ecd6b'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'persons',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('personal_id', sa.String(50), nullable=False),
        sa.Column('first_name', sa.String(100), nullable=False),
        sa.Column('middle_name', sa.String(100), nullable=False, server_default=''),
        sa.Column('last_name', sa.String(100), nullable=False),
        sa.Column('occupation', sa.String(100), nullable=False, server_default=''),
        sa.UniqueConstraint('personal_id')
    )

    op.create_table(
        'addresses',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('country', sa.String(100), nullable=False),
        sa.Column('town', sa.String(100), nullable=False),
        sa.Column('street', sa.String(150), nullable=False),
        sa.Column('house_number', sa.String(20), nullable=False),
        sa.Column('postal_code', sa.String(20), nullable=False),
        sa.Column('municipality', sa.String(100), nullable=False)
    )


def downgrade():
    op.drop_table('addresses')
    op.drop_table('persons')
