## Title Details
**Application:** Delivery Queue  
**Setting:** Small shop handling walk-in and delivery orders  
**Name:** Charlson Fabrigar  
**Student ID:** 2024-0796  
**Section:**  CS3A  
**Presentation date:** December 2, 2026


## Plan

The planned owner-operator queries and application endpoints are listed in [plan.md](plan.md).

The REST API was implemented separately under /api/v1. Its endpoints, request formats, response examples, and error handling are documented in [api.md](.../api.md).

## Queries and Reports

The required database queries and reports are documented in [queries.md](queries.md).

The document includes:
- A join query combining order and order-item data.
- A window function query.
- Two reports using aggregated order data.
- A subquery.
- A persona-based report for the shop owner.

Reports Page Screenshot (Requirements served: FR-13):
![a](screenshots/reports_page.png)

## Correctness

| Query                  | Expected (by hand)                     | Actual                                              | Match? |
|------------------------|----------------------------------------|-----------------------------------------------------|--------|
| Daily summary, today   | Joined 5, completed 2, cancelled 1,40% | Joined 5, completed 2, cancelled 1,completed_pct 40 | Yes    |
| Today's orders by type | DELIVERY 3, WALK_IN 2                  | Delivery 2, Walk_In 3                               | Yes    |

## Concurrency

The queue's Call Next operation was tested to ensure that simultaneous staff requests do not assign the same waiting order to multiple staff members.

The implementation uses PostgreSQL's `SELECT FOR UPDATE SKIP LOCKED` to lock the selected order while allowing concurrent transactions to select other available waiting orders.

The test setup, execution, and results are documented in [concurrency.md](concurrency.md).

## Performance

Performance testing measured the queue query using `EXPLAIN ANALYZE` against approximately 200,000 orders.

A partial index, `ix_orders_waiting`, was added for orders with `status = 'WAITING'`.

| Measurement             |    Before index |                          After index |
|-------------------------|----------------:|-------------------------------------:|
| Execution time          |      114.944 ms |                            67.462 ms |
| Waiting orders returned |          25,046 |                               25,046 |
| Query plan              | Sequential Scan | Bitmap Index Scan + Bitmap Heap Scan |

Execution time decreased by approximately **41.3%** after adding the index. PostgreSQL still performed a sort, but finding the matching waiting orders became faster.

The full SQL query, execution plans, and comparison are documented in [`performance.md`](performance.md).

## API Implementation and Testing

The application exposes a REST API under `/api/v1` for order creation, retrieval, status updates, deletion, and queue operations.

The endpoint documentation, including request formats, response examples, and HTTP status codes, is available in [`api.md`](../api.md).

The API uses the following status codes:

| Status | Meaning                                           |
|--------|---------------------------------------------------|
| 200    | Request successful                                |
| 201    | Order created                                     |
| 204    | Order deleted successfully                        |
| 400    | Invalid request parameters or JSON                |
| 404    | Order not found                                   |
| 409    | Request conflicts with the current resource state |
| 422    | Submitted data failed validation                  |

Successful Reponse:
![success](screenshots/api_success.png)

Error Response:
![failure](screenshots/api_failure.png)


## Automated API Tests
A Postman collection was created to test the REST API endpoints using both successful and unsuccessful requests.

The collection was run using Postman's Collection Runner. The screenshots below show the test results.

![1](screenshots/postman_test_1.png)
![2](screenshots/postman_test_2.png)


## Reflection
### Lessons Learned
The hardest part of the activity was balancing documentation and development. The implementation is only a fraction. Documentation took considerable time

Managing scope creep was also challenge because one small change would affect more parts than i thought it would. I've made changes to the API and frontend to accomodate a unit price for my items

Before moving on to the flutter application using the API, i would improve error handling and validation. standardized error formats would make it more user-friendly by displaying clear reasons for failure

### Database Schema Refinements
After the initial database design in Week 4, the schema was refined to support additional functionality and improve data integrity.

The following changes were made:

- Added `unit_price` to `order_items` using PostgreSQL's `NUMERIC(10,2)` type to support accurate monetary values.
- Added a non-negative price constraint and a default value of `0.00`.
- Updated order status constraints to include the `CALLED` status.
- Added a partial index on waiting orders to improve queue retrieval performance.
- Maintained the existing relationships between orders, order items, and order status history.

The updated database structure is documented in the current `schema.md`. The original Week 4 schema documentation remains unchanged as a record of the initial design.

## Declaration
GPT-6 was used throughout completing Week 6. including but not limited to web development boilerplate, SQL query development and binding, and preparing curl scripts for API testing. The generated material was adapted to fit the project. 
