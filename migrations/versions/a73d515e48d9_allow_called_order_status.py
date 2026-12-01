"""allow called order status

Revision ID: a73d515e48d9
Revises: 6769381eb65a
Create Date: 2026-11-30 20:30:44.430850

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a73d515e48d9'
down_revision = '6769381eb65a'
branch_labels = None
depends_on = None

def upgrade():
    op.drop_constraint("ck_orders_status", "orders", type_="check")
    op.create_check_constraint(
        "ck_orders_status",
        "orders",
        "status IN ('WAITING', 'CALLED', 'IN_TRANSIT', 'COMPLETE', 'CANCELLED')",
    )

    op.drop_constraint(
        "ck_order_status_history_status",
        "order_status_history",
        type_="check",
    )
    op.create_check_constraint(
        "ck_order_status_history_status",
        "order_status_history",
        "status IN ('WAITING', 'CALLED', 'IN_TRANSIT', 'COMPLETE', 'CANCELLED')",
    )


def downgrade():
    op.drop_constraint("ck_orders_status", "orders", type_="check")
    op.create_check_constraint(
        "ck_orders_status",
        "orders",
        "status IN ('WAITING', 'IN_TRANSIT', 'COMPLETE', 'CANCELLED')",
    )

    op.drop_constraint(
        "ck_order_status_history_status",
        "order_status_history",
        type_="check",
    )
    op.create_check_constraint(
        "ck_order_status_history_status",
        "order_status_history",
        "status IN ('WAITING', 'IN_TRANSIT', 'COMPLETE', 'CANCELLED')",
    )
