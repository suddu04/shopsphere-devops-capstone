import os
import pytest

os.environ["DATABASE_URL"] = "sqlite://"

from app import app, db, Product, Order


@pytest.fixture()
def client():
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite://"
    app.config["TESTING"] = True

    with app.app_context():
        db.create_all()

        db.session.add(
            Product(
                name="Test Product",
                description="Testing",
                price=100,
                image="test.jpg",
                stock=10
            )
        )

        db.session.commit()

        yield app.test_client()

        db.session.remove()
        db.drop_all()


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200


def test_products(client):
    response = client.get("/api/products")
    assert response.status_code == 200
    assert len(response.json) == 1


def test_create_order(client):
    response = client.post(
        "/api/orders",
        json={"product_id": 1, "quantity": 2}
    )

    assert response.status_code == 201
    assert response.json["order"]["total"] == 200


def test_invalid_quantity(client):
    response = client.post(
        "/api/orders",
        json={"product_id": 1, "quantity": 0}
    )

    assert response.status_code == 400