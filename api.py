from flask import Blueprint, current_app, request
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload
from werkzeug.exceptions import HTTPException

from models import Order, db

api = Blueprint("api", __name__, url_prefix="/api/v1")


# Consistent JSON error response
def problem(status, title, errors=None):
    body = {
        "title": title,
        "status": status,
    }

    if errors:
        body["errors"] = errors

    return body, status


@api.errorhandler(HTTPException)
def http_error(e):
    return problem(e.code, e.name)


@api.app_errorhandler(404)
@api.app_errorhandler(405)
def routing_error(e):
    # Return JSON errors for API URLs only.
    if request.path.startswith(api.url_prefix):
        return problem(e.code, e.name)

    # Keep normal Flask HTML errors for other pages.
    return e


@api.errorhandler(Exception)
def server_error(e):
    db.session.rollback()
    current_app.logger.exception(e)
    return problem(500, "Something went wrong.")


# Convert an Order model into JSON-compatible data.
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
            }
            for item in order.items
        ],
    }


# Allowed statuses from the existing database model.
STATUSES = {
    "WAITING",
    "CALLED",
    "IN_TRANSIT",
    "COMPLETE",
    "CANCELLED",
}


# GET /api/v1/orders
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


# GET /api/v1/orders/<id>
@api.get("/orders/<int:order_id>")
def get_order(order_id):
    order = db.get_or_404(
        Order,
        order_id,
        options=[selectinload(Order.items)],
    )

    return order_json(order)
