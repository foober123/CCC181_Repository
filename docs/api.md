# API Documentation

**Base URL:** `/api/v1`

All request and response bodies use JSON unless otherwise specified.

## Order Statuses

| Status | Description |
|---|---|
| `WAITING` | Order is waiting to be processed. |
| `CALLED` | Order has been called by staff. |
| `IN_TRANSIT` | Delivery is on its way. |
| `COMPLETE` | Order has been completed. |
| `CANCELLED` | Order has been cancelled. |

## GET /api/v1/orders

Retrieve orders filtered by status.

**Query Parameters**

| Parameter | Description | Default |
|---|---|---|
| `status` | Filter by order status. | `WAITING` |
| `limit` | Maximum number of orders returned (1–100). | `20` |
| `offset` | Number of records to skip. | `0` |

**Example**

```http
GET /api/v1/orders?status=WAITING&limit=20&offset=0
```

**200 OK**

```json
{
  "items": [
    {
      "id": 1,
      "customer_name": "Juan",
      "address": "123 Main Street",
      "order_type": "DELIVERY",
      "status": "WAITING",
      "created_at": "2026-11-03T00:15:02+00:00",
      "items": [
        {
          "product_name": "Cola",
          "quantity": 2,
          "unit_price": "50.00"
        }
      ]
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0
}
```

**400 Bad Request**

```json
{
  "title": "Unknown status 'INVALID'.",
  "status": 400
}
```

## GET /api/v1/orders/{order_id}

Retrieve a specific order and its items.

**Example**

```http
GET /api/v1/orders/1
```

**200 OK**

```json
{
  "id": 1,
  "customer_name": "Juan",
  "address": "123 Main Street",
  "order_type": "DELIVERY",
  "status": "WAITING",
  "created_at": "2026-11-03T00:15:02+00:00",
  "items": [
    {
      "product_name": "Cola",
      "quantity": 2,
      "unit_price": "50.00"
    }
  ]
}
```

**404 Not Found**

```json
{
  "title": "Not Found",
  "status": 404
}
```

## POST /api/v1/orders

Create a new order and add it to the queue.

**Body**

```json
{
  "customer_name": "Juan",
  "order_type": "DELIVERY",
  "address": "123 Main Street",
  "items": [
    {
      "product_name": "Cola",
      "quantity": 2,
      "unit_price": "50.00"
    },
    {
      "product_name": "Bread",
      "quantity": 3,
      "unit_price": "15.50"
    }
  ]
}
```

For walk-in orders, use `"order_type": "WALK_IN"` and omit the address.

**201 Created** · `Location: /api/v1/orders/1`

```json
{
  "id": 1,
  "customer_name": "Juan",
  "address": "123 Main Street",
  "order_type": "DELIVERY",
  "status": "WAITING",
  "created_at": "2026-11-03T00:15:02+00:00",
  "items": [
    {
      "product_name": "Cola",
      "quantity": 2,
      "unit_price": "50.00"
    },
    {
      "product_name": "Bread",
      "quantity": 3,
      "unit_price": "15.50"
    }
  ]
}
```

**400 Bad Request**

```json
{
  "title": "Body must be a JSON object.",
  "status": 400
}
```

**422 Unprocessable Entity**

```json
{
  "title": "Invalid order.",
  "status": 422,
  "errors": {
    "customer_name": "Required, up to 120 characters."
  }
}
```

Other validation errors may include invalid order types, missing delivery addresses, empty item lists, invalid product names, non-positive quantities, and invalid unit prices.

## PATCH /api/v1/orders/{order_id}

Change the status of an existing order.

**Body**

```json
{
  "status": "CALLED"
}
```

**Allowed Status Transitions**

| Current Status | Allowed Next Statuses |
|---|---|
| `WAITING` | `CALLED`, `CANCELLED` |
| `CALLED` | `IN_TRANSIT`, `CANCELLED` |
| `IN_TRANSIT` | `COMPLETE`, `CANCELLED` |
| `COMPLETE` | None |
| `CANCELLED` | None |

**200 OK**

Returns the updated order, including its items.

**409 Conflict**

Returned when an invalid status transition is attempted.

```json
{
  "title": "Cannot change status from CALLED to COMPLETE.",
  "status": 409
}
```

**422 Unprocessable Entity**

```json
{
  "title": "Invalid change.",
  "status": 422,
  "errors": {
    "status": "A status is required."
  }
}
```

Every successful status change is recorded in `order_status_history`.

## DELETE /api/v1/orders/{order_id}

Delete an existing order.

**Example**

```http
DELETE /api/v1/orders/1
```

**204 No Content**

The order is deleted successfully. Its associated order items and status history are also deleted through the configured ORM cascade.

**404 Not Found**

Returned if the specified order does not exist.

## POST /api/v1/orders/call-next

Call the next available waiting order.

The system selects the oldest waiting order using its creation time and ID. Concurrent requests use row locking with `SKIP LOCKED` to prevent staff from calling the same order simultaneously.

**Example**

```http
POST /api/v1/orders/call-next
```

No request body is required.

**200 OK**

Returns the selected order with its updated `CALLED` status.

**409 Conflict**

```json
{
  "title": "There are no waiting orders.",
  "status": 409
}
```

## Error Responses

| HTTP Status | Meaning |
|---|---|
| `400` | Invalid JSON body or unknown order status filter. |
| `404` | Requested order or API endpoint was not found. |
| `405` | HTTP method is not allowed for the endpoint. |
| `409` | Invalid status transition or no waiting orders available. |
| `422` | Request data failed validation. |
| `500` | Unexpected server error. |

## Notes

- All order items require a product name, positive quantity, and non-negative unit price with up to two decimal places.
- Prices are represented as strings in JSON responses to preserve decimal precision.
- Order totals are calculated from item quantities and unit prices; they are not stored as a separate database field.
- New orders automatically begin with the `WAITING` status.
- The API records the initial status and subsequent successful status changes in the order status history.
