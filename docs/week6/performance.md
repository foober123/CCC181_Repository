# Database Performance Testing

## 1. Before Adding Indexes

The queue query was measured using `EXPLAIN ANALYZE` with approximately 200,000 orders in the development database.

**Query:**

```sql
EXPLAIN ANALYZE
SELECT id
FROM orders
WHERE status = 'WAITING'
ORDER BY created_at, id;
```

**Execution plan:**

```text
Sort  (cost=6476.14..6538.54 rows=24961 width=12) (actual time=105.332..110.233 rows=25046 loops=1)
  Sort Key: created_at, id
  Sort Method: quicksort  Memory: 1551kB
  ->  Seq Scan on orders  (cost=0.00..4653.06 rows=24961 width=12) (actual time=0.095..85.187 rows=25046 loops=1)
        Filter: ((status)::text = 'WAITING'::text)
        Rows Removed by Filter: 174959
Planning Time: 0.404 ms
Execution Time: 114.944 ms
```

**Observations:**

- PostgreSQL performed a sequential scan of the orders table.
- It returned 25,046 waiting orders and removed 174,959 rows that did not match the filter.
- It used quicksort to order the results by `created_at` and `id`.
- The total execution time was 114.944 ms.

This establishes the baseline performance before adding an index.

## 2. After Adding Indexes

After adding the partial index `ix_orders_waiting`, the same queue query was executed again.

**Execution plan:**

```text
Sort  (cost=4811.42..4873.82 rows=24961 width=12) (actual time=57.716..62.626 rows=25046 loops=1)
  Sort Key: created_at, id
  Sort Method: quicksort  Memory: 1551kB
  ->  Bitmap Heap Scan on orders  (cost=523.33..2988.35 rows=24961 width=12) (actual time=9.287..35.739 rows=25046 loops=1)
        Recheck Cond: ((status)::text = 'WAITING'::text)
        Heap Blocks: exact=2153
        ->  Bitmap Index Scan on ix_orders_waiting  (cost=0.00..517.09 rows=24961 width=0) (actual time=8.230..8.232 rows=25046 loops=1)
Planning Time: 1.335 ms
Execution Time: 67.462 ms
```

## 3. Comparison

Before adding the index, PostgreSQL used a sequential scan and sorting, with an execution time of 114.944 ms.

After adding `ix_orders_waiting`, PostgreSQL used a Bitmap Index Scan followed by a Bitmap Heap Scan. Execution time decreased to 67.462 ms, an improvement of approximately 41.3%.

PostgreSQL still performed a sort operation, but the index reduced the cost of finding the waiting orders. This demonstrates that a partial index can improve the performance of the application's queue query.
