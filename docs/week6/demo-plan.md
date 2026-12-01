# Week 6 Initial Demo Plan

**Application:** Delivery Queue  
**Setting:** Small shop handling walk-in and delivery orders  
**Presenter:** Charlson Fabrigar  
**Student ID:** 2024-0796  
**Section:** CS3A   
**Presentation date:** December 2, 2026

## 1. Presentation Schedule

| Time | Part | What I will show |
|---|---|---|
| 0:00–1:00 | **Problem** | Introduce the small-shop setting, the staff and customer personas, and the problem of manually tracking orders. Explain the MVP: customers can join the queue and staff can manage order progress. |
| 1:00–3:00 | **User Flow** | Open the application at phone width. Demonstrate submitting a walk-in or delivery order, viewing the ticket and queue position, then switch to the staff dashboard to call an order and update its status. |
| 3:00–4:00 | **Data** | Show the ERD and explain the relationships between orders, order items, and order status history. Show a sample database row using psql, then open the Reports page. |
| 4:00–6:00 | **API** | Run the Postman Collection Runner and show the automated test results. Demonstrate one failure response, such as an invalid order price returning HTTP 422 or an invalid status transition returning HTTP 409. |
| 6:00–7:00 | **Code** | Open the `call_next_order()` query and explain how it selects the oldest waiting order and uses `FOR UPDATE SKIP LOCKED` to prevent two staff members from calling the same order. |

## 2. Failure Plan

Before my presentation:

- Start Docker and ensure the PostgreSQL container is running.
- Start the Flask application and verify that the database connection works.
- Run the seed command and prepare sample orders.
- Verify that the staff dashboard, customer order form, Reports page, and API are working.
- Prepare screenshots of the application, database records, reports, and Postman test results.
- Keep screenshots available locally in case the network or live demonstration fails.

If the live demonstration fails, I will explain the intended workflow using the prepared screenshots and describe the relevant implementation.

## 3. Anticipated Questions and Answers

### Data: Why these tables and keys? What happens on delete?

The database uses three main tables:

- `orders` stores the customer information, order type, status, and creation timestamp.
- `order_items` stores the individual items belonging to an order, including quantity and unit price.
- `order_status_history` records the status changes and when they occurred.

Each table has its own primary key. The item and status history tables reference `orders.id` through foreign keys.

Deleting an order through the ORM also deletes its associated order items and status history because the relationships use cascading deletion.

### Queries: Walk me through this join. Where is your index used?

The join connects orders with their related order items or status history using their foreign keys. This allows the application to retrieve information belonging to an order without duplicating the data across tables.

The waiting-orders index is a partial PostgreSQL index on `created_at` and `id`, restricted to rows where the status is `WAITING`.

It helps queries that retrieve waiting orders in queue order. The performance comparison showed an improvement after introducing the index.

### Concurrency: What if two users do this at the same moment?

The `call_next_order()` query uses `SELECT FOR UPDATE SKIP LOCKED`.

When one staff member selects a waiting order, PostgreSQL locks that row. Another staff member attempting the same operation skips the locked row instead of selecting the same order.

This prevents two staff members from simultaneously calling the same waiting order.

### API Design: Why this status code? Why PATCH and not PUT?

The API uses HTTP status codes to communicate the outcome of a request.

- `200` indicates a successful request.
- `201` indicates that an order was created.
- `204` indicates successful deletion without a response body.
- `400` indicates invalid request parameters.
- `404` indicates that the requested order does not exist.
- `409` indicates a conflict, such as an invalid status transition or an empty queue.
- `422` indicates invalid input data.

PATCH is used because the client only needs to change specific fields, such as an order's status, rather than replace the entire order resource.

### Validation: What stops bad data if someone skips your form?

Validation is performed in the application and reinforced by PostgreSQL constraints.

The API validates submitted values, including customer information, order type, item quantities, and unit prices.

The database also enforces constraints such as valid order statuses, positive item quantities, non-negative prices, and the address requirements for delivery and walk-in orders.

This means invalid data cannot simply bypass the application's form validation and enter the database unchecked.

### Order Management: Why can't staff edit existing orders?
The application treats orders as fixed tickets once submitted. If an order contains incorrect information, staff can delete it and create a replacement instead of modifying the existing ticket.

This keeps the workflow simple and avoids introducing additional editing functionality that isn't necessary for the application's intended use. Order status can still be updated throughout its lifecycle.

### Process: Show the issue, branch and pull request for this feature.

I will open the GitHub issue associated with the Week 6 work, show the `feature/week6-api` branch, and demonstrate the corresponding pull request and its changes.

