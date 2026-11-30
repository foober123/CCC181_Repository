"""SQL queries for the delivery queue."""

from sqlalchemy import text

from models import db


WAITING_LIST = text("""
    SELECT
        o.id,
        o.customer_name,
        o.address,
        o.order_type,
        o.status,
        o.created_at,
        COALESCE(
            json_agg(
                json_build_object(
                    'product_name', oi.product_name,
                    'quantity', oi.quantity
                )
                ORDER BY oi.id
            ) FILTER (WHERE oi.id IS NOT NULL),
            '[]'::json
        ) AS items
    FROM orders o
    LEFT JOIN order_items oi
        ON oi.order_id = o.id
    WHERE o.status IN ('WAITING', 'IN_TRANSIT')
      AND (
          CAST(:order_type AS varchar) IS NULL
          OR o.order_type = :order_type
      )
    GROUP BY o.id
    ORDER BY o.created_at, o.id
""")


def waiting_list(order_type=None):
    return db.session.execute(
        WAITING_LIST,
        {"order_type": order_type}
    ).mappings().all()
