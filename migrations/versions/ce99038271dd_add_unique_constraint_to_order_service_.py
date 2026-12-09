"""add unique constraint to order service financial entry

Revision ID: ce99038271dd
Revises: abb88e4fe6b9
Create Date: 2026-12-08 21:16:48.571516

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ce99038271dd'
down_revision = 'abb88e4fe6b9'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('order_service', schema=None) as batch_op:
        batch_op.create_unique_constraint(
            'uq_order_service_financial_entry_id',
            ['financial_entry_id']
        )


def downgrade():
    with op.batch_alter_table('order_service', schema=None) as batch_op:
        batch_op.drop_constraint(
            'uq_order_service_financial_entry_id',
            type_='unique'
        )
