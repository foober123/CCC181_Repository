from flask import Blueprint, current_app, request, url_for
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload
from werkzeug.exceptions import HTTPException
from decimal import Decimal, InvalidOperation
from models import Order, OrderItem, OrderStatusHistory, db
from queries import call_next_order

api = Blueprint("api", __name__, url_prefix="/api/v1")


# Consistent JSON error response
def problem(status, title, errors=None):
    body = {"title": title, "status": status}

    if errors:
        body["errors"] = errors

    return body, status


@api.errorhandler(HTTPException)
def http_error(e):
    return problem(e.code, e.name)


@api.app_errorhandler(404)
@api.app_errorhandler(405)
def routing_error(e):
    if request.path.startswith(api.url_prefix):
        return problem(e.code, e.name)

    return e


@api.errorhandler(Exception)
def server_error(e):
    db.session.rollback()
    current_app.logger.exception(e)
    return problem(500, "Something went wrong.")


# Convert an Order model into JSON
def order_json(order):
    return {
        "id": order.id,
        "customer_name": order.customer_name,
        "address": order.address,
        "order_type": order.order_type,
        "status": order.status,
        "created_at": order.created_at.isoformat(),
      "items": [
            {
                "product_name": item.product_name,
                "quantity": item.quantity,
                "unit_price": str(item.unit_price),
            }
            for item in order.items
        ],
    }


STATUSES = {
    "WAITING",
    "CALLED",
    "IN_TRANSIT",
    "COMPLETE",
    "CANCELLED",
}


# Part 7: Read all orders
@api.get("/orders")
def list_orders():
    status = request.args.get("status", "WAITING")

    if status not in STATUSES:
        return problem(400, f"Unknown status '{status}'.")

    limit = min(max(request.args.get("limit", 20, type=int), 1), 100)
    offset = max(request.args.get("offset", 0, type=int), 0)

    base = select(Order).where(Order.status == status)

    total = db.session.scalar(
        select(func.count()).select_from(base.subquery())
    )

    items = db.session.scalars(
        base.options(selectinload(Order.items))
        .order_by(Order.created_at, Order.id)
        .limit(limit)
        .offset(offset)
    ).all()

    return {
        "items": [order_json(order) for order in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


# Part 7: Read one order
@api.get("/orders/<int:order_id>")
def get_order(order_id):
    order = db.get_or_404(
        Order,
        order_id,
        options=[selectinload(Order.items)],
    )

    return order_json(order)


# Validate new order data
def validate_order(data):
    errors = {}

    customer_name = data.get("customer_name")

    if (
        not isinstance(customer_name, str)
        or not customer_name.strip()
        or len(customer_name.strip()) > 120
    ):
        errors["customer_name"] = "Required, up to 120 characters."

    order_type = data.get("order_type")

    if order_type not in ("DELIVERY", "WALK_IN"):
        errors["order_type"] = "Must be DELIVERY or WALK_IN."

    address = data.get("address")

    if order_type == "DELIVERY":
        if not isinstance(address, str) or not address.strip():
            errors["address"] = "A delivery address is required."

    items = data.get("items")

    if not isinstance(items, list) or not items:
        errors["items"] = "At least one order item is required."
    else:
        for index, item in enumerate(items):
            if not isinstance(item, dict):
                errors[f"items.{index}"] = "Each item must be an object."
                continue

            product_name = item.get("product_name")
            quantity = item.get("quantity")
            unit_price = item.get("unit_price")

            if (
                not isinstance(product_name, str)
                or not product_name.strip()
                or len(product_name.strip()) > 120
            ):
                errors[f"items.{index}.product_name"] = (
                    "Required, up to 120 characters."
                )

            if (
                not isinstance(quantity, int)
                or isinstance(quantity, bool)
                or quantity <= 0
            ):
                errors[f"items.{index}.quantity"] = (
                    "Must be a positive integer."
                )

            try:
                if (
                    not isinstance(unit_price, (str, int, float))
                    or isinstance(unit_price, bool)
                ):
                    raise ValueError

                price = Decimal(str(unit_price))

                if (
                    not price.is_finite()
                    or price < 0
                    or price.as_tuple().exponent < -2
                    or price >= Decimal("100000000")
                ):
                    raise ValueError

            except (ValueError, InvalidOperation):
                errors[f"items.{index}.unit_price"] = (
                    "Must be a non-negative price with up to "
                    "two decimal places and no more than 8 integer digits."
                )

    return errors

# Part 8a: Create an order
@api.post("/orders")
def create_order():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return problem(400, "Body must be a JSON object.")

    errors = validate_order(data)

    if errors:
        return problem(422, "Invalid order.", errors)

    order_type = data["order_type"]

    order = Order(
        customer_name=data["customer_name"].strip(),
        order_type=order_type,
        address=(
            data["address"].strip()
            if order_type == "DELIVERY"
            else None
        ),
        status="WAITING",
        items=[
            OrderItem(
                product_name=item["product_name"].strip(),
                quantity=item["quantity"],
                unit_price=Decimal(str(item["unit_price"])),
            )
            for item in data["items"]
        ],
        status_history=[
            OrderStatusHistory(status="WAITING")
        ],
    )

    db.session.add(order)
    db.session.commit()

    return (
        order_json(order),
        201,
        {"Location": url_for("api.get_order", order_id=order.id)},
    )


# Allowed order status changes
NEXT = {
    "WAITING": {"CALLED", "CANCELLED"},
    "CALLED": {"IN_TRANSIT", "CANCELLED"},
    "IN_TRANSIT": {"COMPLETE", "CANCELLED"},
}


# Part 8b: Change an order's status
@api.patch("/orders/<int:order_id>")
def update_order(order_id):
    order = db.get_or_404(Order, order_id)

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or "status" not in data:
        return problem(
            422,
            "Invalid change.",
            {"status": "A status is required."},
        )

    new_status = data["status"]

    if not isinstance(new_status, str) or new_status not in STATUSES:
        return problem(
            422,
            "Invalid change.",
            {"status": f"Must be one of {sorted(STATUSES)}."},
        )

    if new_status not in NEXT.get(order.status, set()):
        return problem(
            409,
            f"Cannot change status from {order.status} to {new_status}.",
        )

    order.status = new_status
    order.status_history.append(
        OrderStatusHistory(status=new_status)
    )

    db.session.commit()

    return order_json(order)


# Part 8c: Delete an order
@api.delete("/orders/<int:order_id>")
def delete_order(order_id):
    order = db.get_or_404(Order, order_id)

    db.session.delete(order)
    db.session.commit()

    return "", 204


# Part 8c: Call the next waiting order
@api.post("/orders/call-next")
def api_call_next():
    order = call_next_order()

    if order is None:
        return problem(409, "There are no waiting orders.")

    return order_json(order)
