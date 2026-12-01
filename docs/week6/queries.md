## 4.a daily summary 

```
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

```

## 4.b Orders Today  

```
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

```

## Numbers by hand

| Query                  | Expected (by hand)                     | Actual                                              | Match? |
|------------------------|----------------------------------------|-----------------------------------------------------|--------|
| Daily summary, today   | Joined 5, completed 2, cancelled 1,40% | Joined 5, completed 2, cancelled 1,completed_pct 40 | Yes    |
| Today's orders by type | DELIVERY 3, WALK_IN 2                  | Delivery 2, Walk_In 3                               | Yes    |
