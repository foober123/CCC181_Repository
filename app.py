import os

from dotenv import load_dotenv
from flask import (
    Flask, abort, flash, redirect,
    render_template, request, url_for, jsonify
)
from flask_migrate import Migrate
from sqlalchemy import and_, or_
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timedelta, timezone
from models import Order, OrderItem, OrderStatusHistory, db
import random
from sqlalchemy import text
from decimal import Decimal, InvalidOperation


from sqlalchemy import func, select
from zoneinfo import ZoneInfo

from queries import (
    daily_summary,
    orders_today,
    queue_position,
    waiting_list,
    call_next_order
)

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]
app.config["SQLALCHEMY_ECHO"] = os.environ.get("SQLALCHEMY_ECHO") == "1"

db.init_app(app)
migrate = Migrate(app, db)

from api import api

app.register_blueprint(api)

PH_TIME = timezone(timedelta(hours=8))



def get_dashboard_counts():
    waiting_count = db.session.scalar(
        select(func.count()).select_from(Order)
        .where(Order.status == "WAITING")
    )

    called_count = db.session.scalar(
        select(func.count()).select_from(Order)
        .where(Order.status == "CALLED")
    )

    transit_count = db.session.scalar(
        select(func.count()).select_from(Order)
        .where(Order.status == "IN_TRANSIT")
    )

    today_start = datetime.now(
        ZoneInfo("Asia/Manila")
    ).replace(hour=0, minute=0, second=0, microsecond=0)

    completed_today = db.session.scalar(
        select(func.count(func.distinct(OrderStatusHistory.order_id)))
        .where(
            OrderStatusHistory.status == "COMPLETE",
            OrderStatusHistory.changed_at >= today_start
        )
    )

    return {
        "waiting_count": waiting_count,
        "called_count": called_count,
        "transit_count": transit_count,
        "completed_today": completed_today
    }

@app.post("/staff/call-next")
def staff_call_next():
    order = call_next_order()

    if order is None:
        flash("There are no waiting orders.", "info")
    else:
        flash(f"Order #{order.id} has been called.", "success")

    return redirect(url_for("staff_dashboard"))

@app.template_filter("local")
def local_time(value):
    """Display timestamps in Philippine time."""
    return (
        value.astimezone(PH_TIME).strftime("%b %d, %I:%M %p")
        if value else ""
    )

@app.get("/staff/reports")
def staff_reports():
    return render_template(
        "reports.html",
        days=daily_summary(),
        order_types=orders_today(),
    )

@app.route("/")
def index():
    filter_status = request.args.get("filter", "progress")

    query = Order.query

    if filter_status == "progress":
        query = query.filter(
            Order.status.in_(["WAITING", "CALLED", "IN_TRANSIT"])
        )

    elif filter_status == "1":
        query = query.filter(Order.status == "WAITING")

    elif filter_status == "2":
        query = query.filter(Order.status == "IN_TRANSIT")

    elif filter_status != "all":
        filter_status = "progress"
        query = query.filter(
            Order.status.in_(["WAITING", "IN_TRANSIT"])
        )

    orders = query.order_by(Order.created_at.asc(), Order.id.asc()).all()

    return render_template(
        "staff.html",
        name="Admin",
        tickets=orders,
        filter_status=filter_status,
        **get_dashboard_counts()
    )


@app.get("/queue/<int:ticket_id>")
def ticket(ticket_id):
    t = db.get_or_404(Order, ticket_id)

    position, in_line = queue_position(t.id)

    order_total = sum(
        (item.unit_price * item.quantity for item in t.items),
        Decimal("0.00")
    )

    return render_template(
        "ticket.html",
        ticket=t,
        position=position,
        in_line=in_line,
        order_total=order_total
    )

@app.get("/api/tickets/<int:ticket_id>/status")
def ticket_status(ticket_id):
    t = db.get_or_404(Order, ticket_id)

    position, in_line = queue_position(t.id)

    return jsonify({
        "ticket_number": t.id,
        "name": t.customer_name,
        "status": t.status,
        "position": position,
        "in_line": in_line
    })

@app.get("/staff")
def staff_dashboard():
    order_type = request.args.get("order_type")

    if order_type not in ("DELIVERY", "WALK_IN"):
        order_type = None

    queue = waiting_list(order_type)

    # Current order counts
    waiting_count = db.session.scalar(
        select(func.count()).select_from(Order)
        .where(Order.status == "WAITING")
    )

    called_count = db.session.scalar(
        select(func.count()).select_from(Order)
        .where(Order.status == "CALLED")
    )

    transit_count = db.session.scalar(
        select(func.count()).select_from(Order)
        .where(Order.status == "IN_TRANSIT")
    )

    # Orders that transitioned to COMPLETE today
    today_start = datetime.now(
        ZoneInfo("Asia/Manila")
    ).replace(hour=0, minute=0, second=0, microsecond=0)

    completed_today = db.session.scalar(
        select(func.count(func.distinct(OrderStatusHistory.order_id)))
        .where(
            OrderStatusHistory.status == "COMPLETE",
            OrderStatusHistory.changed_at >= today_start
        )
    )

    return render_template(
        "staff.html",
        name="Admin",
        tickets=orders,
        filter_status=filter_status,
        **get_dashboard_counts()
    )

@app.post("/tickets/<int:ticket_id>/<action>")
def update_ticket(ticket_id, action):
    order = db.session.get(Order, ticket_id)

    if order is None:
        abort(404)

    new_status = {
        "call": "CALLED",
        "in-transit": "IN_TRANSIT",
        "complete": "COMPLETE",
        "cancel": "CANCELLED"
    }.get(action)

    if new_status is None:
        abort(404)

    # Only waiting orders can be called
    if action == "call" and order.status != "WAITING":
        abort(400)

    # Only delivery orders can be marked in transit
    if action == "in-transit":
        if order.order_type != "DELIVERY" or order.status != "CALLED":
            abort(400)

    # Update status
    order.status = new_status

    # Save status history
    history = OrderStatusHistory(
        order_id=order.id,
        status=new_status
    )

    db.session.add(history)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("Unable to update order status.", "danger")
        return redirect(url_for("index"))

    flash(
        f"Order #{ticket_id} marked as {new_status}.",
        "success"
    )

    return redirect(url_for("index"))


@app.get("/join")
def join_form():
    return render_template("join.html", form={})


@app.post("/join")
def join():
    form = request.form

    name = form.get("name", "").strip().upper()
    order_type = form.get("order_type", "").strip().upper()
    address = form.get("address", "").strip() or None

    errors = {}

    if not name or len(name) > 120:
        errors["name"] = "Enter your name (up to 120 characters)."

    if order_type not in ["DELIVERY", "WALK_IN"]:
        errors["order_type"] = "Choose a valid order type."

    if order_type == "DELIVERY" and not address:
        errors["address"] = "Enter your delivery address."

    if address and order_type == "WALK_IN":
        address = None

    # Collect order items
    items = form.getlist("item[]")
    quantities = form.getlist("quantity[]")
    prices = form.getlist("price[]")

    order_items = []

    if len(items) != len(quantities) or len(items) != len(prices):
        errors["orders"] = "Invalid order items."

    else:
        for item, quantity, price in zip(items, quantities, prices):
            item = item.strip()
            price = price.strip()

            # Ignore completely empty rows
            if not item and not quantity and not price:
                continue

            if not item:
                errors["orders"] = "Enter a product name."
                break

            if len(item) > 120:
                errors["orders"] = "Product names must be 120 characters or less."
                break

            if not quantity.isdigit() or int(quantity) <= 0:
                errors["orders"] = "Enter a valid quantity."
                break

            try:
                unit_price = Decimal(price)
                if not unit_price.is_finite() or unit_price < 0:
                    raise ValueError
                if unit_price.as_tuple().exponent < -2:
                    raise ValueError
            except (ValueError, InvalidOperation):
                errors["orders"] = "Enter a valid price with up to two decimal places."
                break

            order_items.append(
                OrderItem(
                    product_name=item,
                    quantity=int(quantity),
                    unit_price=unit_price,
                )
            )

    if not order_items:
        errors["orders"] = "Add at least one order item."

    if errors:
        flash("Please fix the highlighted fields.", "danger")

        return render_template(
            "join.html",
            form=form,
            errors=errors
        ), 400

    new_order = Order(
        customer_name=name,
        order_type=order_type,
        address=address,
        status="WAITING",
        items=order_items,
        status_history=[
            OrderStatusHistory(status="WAITING")
        ]
    )

    db.session.add(new_order)

    try:
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        flash("Something went wrong saving your order. Please try again.", "danger")

        return render_template(
            "join.html",
            form=form,
            errors={}
        ), 409

    flash(
        f"You joined the queue. Your order is #{new_order.id}.",
        "success"
    )

    return redirect(url_for("ticket", ticket_id=new_order.id))

@app.post("/staff/tickets/<int:ticket_id>/delete")
def delete_ticket(ticket_id):
    order = db.session.get(Order, ticket_id)

    if order is None:
        abort(404)

    db.session.delete(order)

    try:
        db.session.commit()
        flash(f"Order #{ticket_id} was deleted.", "warning")

    except IntegrityError:
        db.session.rollback()
        flash("Unable to delete this order.", "danger")

    return redirect(url_for("index"))




# --------------------------------------------------
# HELLO
# --------------------------------------------------

@app.route("/hello")
def hello():
    return "Hello, CCC181!"


# --------------------------------------------------
# DATABASE SEED
# --------------------------------------------------

@app.cli.command("seed")
def seed():
    """Add sample orders if they don't already exist."""

    samples = [
        {
            "customer_name": "$RESTAURANT",
            "order_type": "DELIVERY",
            "address": "123 Main Street",
            "items": [
                ("Cola 1L", 5)
            ]
        },
        {
            "customer_name": "$BAR",
            "order_type": "DELIVERY",
            "address": "456 Bar Street",
            "items": [
                ("Vodka Case", 2)
            ]
        }
    ]

    for sample in samples:

        exists = db.session.scalar(
            db.select(Order).filter_by(
                customer_name=sample["customer_name"]
            )
        )

        if exists is not None:
            continue

        order = Order(
            customer_name=sample["customer_name"],
            order_type=sample["order_type"],
            address=sample["address"],
            status="WAITING",
            items=[
                OrderItem(
                    product_name=item,
                    quantity=quantity
                )
                for item, quantity in sample["items"]
            ],
            status_history=[
                OrderStatusHistory(status="WAITING")
            ]
        )

        db.session.add(order)

    try:
        db.session.commit()
        print("Sample orders and items are ready.")

    except IntegrityError:
        db.session.rollback()
        print("Unable to seed sample orders.")


@app.cli.command("seed-performance")
def seed_performance():
    """Generate temporary orders for database performance testing."""

    total_orders = 200_000
    batch_size = 5_000

    # Avoid accidentally generating duplicate test datasets.
    existing = db.session.scalar(
        db.select(db.func.count())
        .select_from(Order)
        .where(Order.customer_name.like("PERF TEST %"))
    )

    if existing:
        print("Performance test data already exists. Aborting.")
        return

    statuses = [
        "WAITING",
        "CALLED",
        "IN_TRANSIT",
        "COMPLETE",
        "COMPLETE",
        "COMPLETE",
        "COMPLETE",
        "CANCELLED",
    ]

    now = datetime.now(timezone.utc)

    try:
        for start in range(0, total_orders, batch_size):
            batch = []

            for n in range(start, min(start + batch_size, total_orders)):
                order_type = random.choice(["DELIVERY", "WALK_IN"])

                batch.append({
                    "customer_name": f"PERF TEST {n + 1}",
                    "order_type": order_type,
                    "address": (
                        f"Test Address {n + 1}"
                        if order_type == "DELIVERY"
                        else None
                    ),
                    "status": random.choice(statuses),
                    "created_at": now - timedelta(
                        seconds=random.randint(0, 90 * 24 * 60 * 60)
                    ),
                })

            db.session.execute(Order.__table__.insert(), batch)
            db.session.commit()

            print(f"Generated {start + len(batch)} / {total_orders} orders")

        db.session.execute(text("ANALYZE orders"))
        db.session.commit()

        print("Performance test data generated successfully.")

    except Exception:
        db.session.rollback()
        print("Error generating performance test data.")
        raise

# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
