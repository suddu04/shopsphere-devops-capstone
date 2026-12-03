import os
import time
from functools import wraps

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from prometheus_client import Counter, Histogram, generate_latest

app = Flask(__name__)
CORS(app)

app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL",
    "postgresql://shopsphere:shopsphere_password@localhost:5432/shopsphere"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

REQUEST_COUNT = Counter(
    "shopsphere_http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"]
)

REQUEST_LATENCY = Histogram(
    "shopsphere_http_request_duration_seconds",
    "HTTP request duration"
)


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Float, nullable=False)
    image = db.Column(db.String(500), nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, nullable=False)
    product_name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(50), nullable=False, default="PLACED")


def initialize_database():
    db.create_all()

    if Product.query.count() == 0:
        products = [
            Product(
                name="Laptop",
                description="High-performance laptop for work and gaming.",
                price=65000,
                image="https://placehold.co/600x400?text=Laptop",
                stock=10
            ),
            Product(
                name="Headphones",
                description="Wireless headphones with excellent sound.",
                price=2500,
                image="https://placehold.co/600x400?text=Headphones",
                stock=25
            ),
            Product(
                name="Smart Watch",
                description="Smart watch with fitness tracking.",
                price=4500,
                image="https://placehold.co/600x400?text=Smart+Watch",
                stock=15
            ),
            Product(
                name="Keyboard",
                description="Mechanical keyboard for productivity.",
                price=1800,
                image="https://placehold.co/600x400?text=Keyboard",
                stock=20
            ),
            Product(
                name="Mouse",
                description="Wireless ergonomic mouse.",
                price=1200,
                image="https://placehold.co/600x400?text=Mouse",
                stock=30
            ),
            Product(
                name="Monitor",
                description="Full HD monitor for daily work.",
                price=12000,
                image="https://placehold.co/600x400?text=Monitor",
                stock=8
            )
        ]

        db.session.add_all(products)
        db.session.commit()


def product_to_dict(product):
    return {
        "id": product.id,
        "name": product.name,
        "description": product.description,
        "price": product.price,
        "image": product.image,
        "stock": product.stock
    }


def order_to_dict(order):
    return {
        "id": order.id,
        "product_id": order.product_id,
        "product_name": order.product_name,
        "quantity": order.quantity,
        "total": order.total,
        "status": order.status
    }


@app.before_request
def record_request_start():
    request.start_time = time.time()


@app.after_request
def record_request_metrics(response):
    endpoint = request.endpoint or "unknown"

    REQUEST_COUNT.labels(
        request.method,
        endpoint,
        str(response.status_code)
    ).inc()

    if hasattr(request, "start_time"):
        REQUEST_LATENCY.observe(time.time() - request.start_time)

    return response


@app.route("/api/health", methods=["GET"])
def health():
    try:
        db.session.execute(db.text("SELECT 1"))
        return jsonify({
            "status": "healthy",
            "application": "ShopSphere",
            "database": "connected"
        }), 200
    except Exception:
        return jsonify({
            "status": "unhealthy",
            "database": "disconnected"
        }), 503


@app.route("/api/products", methods=["GET"])
def get_products():
    products = Product.query.order_by(Product.id).all()

    return jsonify([
        product_to_dict(product)
        for product in products
    ]), 200


@app.route("/api/products/<int:product_id>", methods=["GET"])
def get_product(product_id):
    product = db.session.get(Product, product_id)

    if not product:
        return jsonify({"error": "Product not found"}), 404

    return jsonify(product_to_dict(product)), 200


@app.route("/api/orders", methods=["POST"])
def create_order():
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "JSON body required"}), 400

    product_id = data.get("product_id")
    quantity = data.get("quantity")

    if not isinstance(product_id, int) or isinstance(product_id, bool):
        return jsonify({"error": "Valid product_id required"}), 400

    if not isinstance(quantity, int) or isinstance(quantity, bool):
        return jsonify({"error": "Valid quantity required"}), 400

    if quantity < 1 or quantity > 100:
        return jsonify({"error": "Quantity must be between 1 and 100"}), 400

    product = db.session.get(Product, product_id)

    if not product:
        return jsonify({"error": "Product not found"}), 404

    if product.stock < quantity:
        return jsonify({"error": "Insufficient stock"}), 400

    total = round(product.price * quantity, 2)

    product.stock -= quantity

    order = Order(
        product_id=product.id,
        product_name=product.name,
        quantity=quantity,
        total=total
    )

    db.session.add(order)
    db.session.commit()

    return jsonify({
        "message": "Order created successfully",
        "order": order_to_dict(order)
    }), 201


@app.route("/api/orders", methods=["GET"])
def get_orders():
    orders = Order.query.order_by(Order.id.desc()).all()

    return jsonify([
        order_to_dict(order)
        for order in orders
    ]), 200


@app.route("/metrics", methods=["GET"])
def metrics():
    return generate_latest(), 200, {
        "Content-Type": "text/plain; charset=utf-8"
    }


@app.route("/", methods=["GET"])
def root():
    return jsonify({
        "message": "Welcome to ShopSphere API",
        "health": "/api/health",
        "products": "/api/products",
        "orders": "/api/orders",
        "metrics": "/metrics"
    })


if __name__ == "__main__":
    with app.app_context():
        initialize_database()

    app.run(host="0.0.0.0", port=5000)
