import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api.routes import order_router
from app.core.auth import current_user
from app.repositories.commerce_repository import CommerceRepository
from app.services.order_service import OrderService


@pytest.fixture
def order_api(tmp_path, monkeypatch):
    repo = CommerceRepository(path=tmp_path / "commerce.json")

    order = {
        "id": "order-1",
        "customer_id": "customer-1",
        "restaurant_id": "1",
        "restaurant_name": "Test Restaurant",
        "delivery_address": "123 Demo Street",
        "items": [
            {
                "item_id": "R1-beef-pie",
                "name": "Beef pie",
                "quantity": 1,
                "unit_price_cents": 1299,
                "line_total_cents": 1299,
            }
        ],
        "subtotal_cents": 1299,
        "total_cents": 1299,
        "status": "created",
        "created_at": "2026-12-01T12:00:00+00:00",
    }

    repo.save({
        "customers": {},
        "carts": {},
        "orders": {"order-1": order},
    })

    monkeypatch.setattr(
        order_router, "service", OrderService(repo=repo)
    )

    user = {
        "id": "customer-1",
        "role": "customer",
        "active": True,
    }
    monkeypatch.setitem(
        app.dependency_overrides, current_user, lambda: user
    )

    with TestClient(app) as client:
        yield client, repo, user


def test_admin_progresses_order_without_changing_details(order_api):
    client, repo, user = order_api
    user["role"] = "admin"
    expected = repo.read()["orders"]["order-1"]

    for status in ("confirmed", "preparing", "ready"):
        response = client.patch(
            "/orders/order-1/status",
            json={"status": status},
        )

        assert response.status_code == 200
        expected["status"] = status
        assert response.json() == expected

    saved = CommerceRepository(path=repo.path).read()
    assert saved["orders"]["order-1"] == expected


@pytest.mark.parametrize(
    "initial, requested, expected_code",
    [
        ("created", "ready", 409),
        ("created", "created", 409),
        ("confirmed", "created", 409),
        ("preparing", "confirmed", 409),
        ("ready", "out_for_delivery", 409),
        ("delivered", "confirmed", 409),
        ("cancelled", "confirmed", 409),
        ("created", "unknown", 422),
    ],
)
def test_invalid_transition_preserves_saved_data(
    order_api, initial, requested, expected_code
):
    client, repo, user = order_api
    user["role"] = "admin"

    db = repo.read()
    db["orders"]["order-1"]["status"] = initial
    repo.save(db)
    before = repo.path.read_bytes()

    response = client.patch(
        "/orders/order-1/status",
        json={"status": requested},
    )

    assert response.status_code == expected_code
    assert repo.path.read_bytes() == before


def test_customer_cannot_progress_order(order_api):
    client, repo, _ = order_api
    before = repo.path.read_bytes()

    response = client.patch(
        "/orders/order-1/status",
        json={"status": "confirmed"},
    )

    assert response.status_code == 403
    assert repo.path.read_bytes() == before


@pytest.mark.parametrize("initial", ["created", "confirmed"])
def test_owner_can_cancel_and_retrieve_order(order_api, initial):
    client, repo, _ = order_api

    db = repo.read()
    db["orders"]["order-1"]["status"] = initial
    repo.save(db)
    expected = db["orders"]["order-1"].copy()
    expected["status"] = "cancelled"

    response = client.post("/orders/order-1/cancel")

    assert response.status_code == 200
    assert response.json() == expected
    assert repo.read()["orders"]["order-1"] == expected
    assert client.get("/orders/order-1").json() == expected
    assert client.get("/orders").json() == [expected]


@pytest.mark.parametrize(
    "initial",
    ["preparing", "ready", "out_for_delivery", "delivered", "cancelled"],
)
def test_ineligible_cancellation_preserves_saved_data(order_api, initial):
    client, repo, _ = order_api

    db = repo.read()
    db["orders"]["order-1"]["status"] = initial
    repo.save(db)
    before = repo.path.read_bytes()

    response = client.post("/orders/order-1/cancel")

    assert response.status_code == 409
    assert repo.path.read_bytes() == before


def test_customer_cannot_cancel_another_customers_order(order_api):
    client, repo, user = order_api
    user["id"] = "customer-2"
    before = repo.path.read_bytes()

    response = client.post("/orders/order-1/cancel")

    assert response.status_code == 403
    assert repo.path.read_bytes() == before


def test_changes_require_authentication(order_api, monkeypatch):
    client, repo, _ = order_api
    monkeypatch.delitem(app.dependency_overrides, current_user)
    before = repo.path.read_bytes()

    progress = client.patch(
        "/orders/order-1/status",
        json={"status": "confirmed"},
    )
    cancel = client.post("/orders/order-1/cancel")

    assert progress.status_code == 401
    assert cancel.status_code == 401
    assert repo.path.read_bytes() == before


def test_missing_order_returns_404(order_api):
    client, repo, user = order_api
    user["role"] = "admin"
    before = repo.path.read_bytes()

    progress = client.patch(
        "/orders/missing/status",
        json={"status": "confirmed"},
    )
    cancel = client.post("/orders/missing/cancel")

    assert progress.status_code == 404
    assert cancel.status_code == 404
    assert repo.path.read_bytes() == before