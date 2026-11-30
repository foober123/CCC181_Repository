"""SQL queries for the delivery queue and staff reports."""

from sqlalchemy import select, text

from models import db, Order, OrderStatusHistory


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
        POSITION,
        {"order_id": order_id}
    ).first()

    return (row.position, row.in_line) if row else (None, None)



WAITING_LIST = text("""
    WITH first_progress AS (
        SELECT
            order_id,
            MIN(changed_at) FILTER (
                WHERE status IN ('IN_TRANSIT', 'COMPLETE')
            ) AS first_progress_at
        FROM order_status_history
        GROUP BY order_id
    )

    SELECT
        o.id,
        o.customer_name,
        o.address,
        o.order_type,
        o.status,
        o.created_at,

        (
            o.created_at < now() - (
                SELECT AVG(
                    fp.first_progress_at - previous_order.created_at
                )
                FROM first_progress fp
                JOIN orders previous_order
                    ON previous_order.id = fp.order_id
                WHERE fp.first_progress_at IS NOT NULL
            )
        ) AS waiting_long,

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

    WHERE o.status IN ('WAITING', 'CALLED', 'IN_TRANSIT')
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



DAILY_SUMMARY = text("""
    WITH daily AS (
        SELECT
            (created_at AT TIME ZONE 'Asia/Manila')::date AS day,
            COUNT(*) AS joined,

            COUNT(*) FILTER (
                WHERE status = 'COMPLETE'
            ) AS completed,

            COUNT(*) FILTER (
                WHERE status = 'CANCELLED'
            ) AS cancelled

        FROM orders
        GROUP BY 1
    )

    SELECT
        day,
        joined,
        completed,
        cancelled,

        ROUND(
            100.0 * completed / NULLIF(joined, 0),
            1
        ) AS completed_pct

    FROM daily
    ORDER BY day DESC
    LIMIT 7
""")


def daily_summary():
    return db.session.execute(
        DAILY_SUMMARY
    ).mappings().all()



ORDERS_TODAY = text("""
    WITH order_types(order_type) AS (
        VALUES
            ('DELIVERY'),
            ('WALK_IN')
    ),

    first_progress AS (
        SELECT
            order_id,
            MIN(changed_at) FILTER (
                WHERE status IN ('IN_TRANSIT', 'COMPLETE')
            ) AS first_progress_at
        FROM order_status_history
        GROUP BY order_id
    )

    SELECT
        ot.order_type,
        COUNT(o.id) AS orders,

        AVG(
            fp.first_progress_at - o.created_at
        ) AS avg_wait

    FROM order_types ot

    LEFT JOIN orders o
        ON o.order_type = ot.order_type
        AND (
            (o.created_at AT TIME ZONE 'Asia/Manila')::date
            =
            (now() AT TIME ZONE 'Asia/Manila')::date
        )

    LEFT JOIN first_progress fp
        ON fp.order_id = o.id

    GROUP BY ot.order_type

    ORDER BY orders DESC, ot.order_type
""")


def orders_today():
    return db.session.execute(
        ORDERS_TODAY
    ).mappings().all()



def call_next_order():
    """Lock and call the next available waiting order."""

    statement = (
        select(Order)
        .where(Order.status == "WAITING")
        .order_by(Order.created_at, Order.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )

    order = db.session.scalar(statement)

    if order is None:
        return None

    order.status = "CALLED"

    order.status_history.append(
        OrderStatusHistory(status="CALLED")
    )

    db.session.commit()

    return order
