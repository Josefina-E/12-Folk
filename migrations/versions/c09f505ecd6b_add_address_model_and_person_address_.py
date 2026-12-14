
"""Add address model and person address relationship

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
        'addresses',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('country', sa.String(100), nullable=False),
        sa.Column('town', sa.String(100), nullable=False),
        sa.Column('street', sa.String(150), nullable=False),
        sa.Column('house_number', sa.String(20), nullable=False),
        sa.Column('postal_code', sa.String(20), nullable=False),
        sa.Column('municipality', sa.String(100), nullable=False)
    )

    with op.batch_alter_table('persons') as batch_op:
        batch_op.add_column(
            sa.Column('address_id', sa.Integer(), nullable=True)
        )
        batch_op.create_foreign_key(
            'fk_persons_address_id',
            'addresses',
            ['address_id'],
            ['id']
        )


def downgrade():
    with op.batch_alter_table('persons') as batch_op:
        batch_op.drop_constraint(
            'fk_persons_address_id',
            type_='foreignkey'
        )
        batch_op.drop_column('address_id')

    op.drop_table('addresses')
