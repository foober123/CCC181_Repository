"""SQL queries for the delivery queue."""

from sqlalchemy import text

from models import db

POSITION = text("""
    WITH line AS (
        SELECT
            id,
            ROW_NUMBER() OVER (
                ORDER BY created_at, id
            ) AS position,
            COUNT(*) OVER () AS in_line
        FROM orders
        WHERE status = 'WAITING'
    )
    SELECT position, in_line
    FROM line
    WHERE id = :order_id
""")

def queue_position(order_id):
    row = db.session.execute(
        POSITION, {"order_id": order_id}
    ).first()

    return (row.position, row.in_line) if row else (None, None)

def queue_position(order_id):
    row = db.session.execute(
        POSITION, {"order_id": order_id}
    ).first()

    return (row.position, row.in_line) if row else (None, None)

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


