## Questions my app asks

| Question                                                | Who Asks       | Requirement | Kind of Query                 |
|---------------------------------------------------------|----------------|-------------|-------------------------------|
| Which orders belong to a customer with a given name?    | Owner-Operator | FR-11       | Filtering (`ILIKE`)           |
| Which orders were placed within a specified date range? | Owner-Operator | FR-12       | Date filtering                |
| Which products are ordered most frequently?             | Owner-Operator | FR-13       | JOIN, GROUP BY, SUM, ORDER BY |
| How many items were ordered within a specified period?  | Owner-Operator | FR-14       | JOIN, SUM, date filtering     |
|                                                         |                |             |                               |

## API Endpoints

| Method and Path                          | Purpose                                                  | Success                               | Errors                                                                      | Requirements            |
|------------------------------------------|----------------------------------------------------------|---------------------------------------|-----------------------------------------------------------------------------|-------------------------|
| GET `/`                                  | Display orders with optional status filtering            | `200 OK` – Staff dashboard            | Invalid filters fall back to default                                        | FR-02, FR-09            |
| GET `/queue/<ticket_id>`                 | Display an individual order and queue position           | `200 OK` – Ticket page                | `404 Not Found` – Order does not exist                                      | FR-03                   |
| GET `/api/tickets/<ticket_id>/status`    | Retrieve order status and people ahead as JSON           | `200 OK` – JSON response              | `404 Not Found` – Order does not exist                                      | FR-02, FR-09            |
| GET `/staff`                             | Display active orders with optional order-type filtering | `200 OK` – Staff dashboard            | Invalid order type is ignored                                               | FR-02, FR-09            |
| GET `/join`                              | Display the order registration form                      | `200 OK` – Registration form          | None explicitly handled                                                     | FR-01                   |
| POST `/join`                             | Register an order and its items                          | `302 Found` – Redirect to ticket      | `400 Bad Request` – Invalid form; `409 Conflict` – Database integrity error | FR-01, FR-07, FR-10     |
| POST `/tickets/<ticket_id>/in-transit`   | Mark a delivery order as in transit                      | `302 Found` – Redirect after update   | `404 Not Found` – Missing order; `400 Bad Request` – Walk-in order          | FR-06, FR-08            |
| POST `/tickets/<ticket_id>/complete`     | Mark an order as complete                                | `302 Found` – Redirect after update   | `404 Not Found` – Missing order                                             | FR-04                   |
| POST `/tickets/<ticket_id>/cancel`       | Mark an order as cancelled                               | `302 Found` – Redirect after update   | `404 Not Found` – Missing order                                             | FR-05                   |
| POST `/staff/tickets/<ticket_id>/delete` | Permanently delete an order and associated records       | `302 Found` – Redirect after deletion | `404 Not Found` – Missing order                                             | Hard-delete requirement |
| GET `/hello`                             | Display a test response                                  | `200 OK` – Hello message              | None explicitly handled                                                     | N/A                     |

