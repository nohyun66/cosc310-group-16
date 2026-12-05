import pytest

from app.api.routes import delivery_router
from app.core.auth import current_user
from app.main import app
from app.repositories.commerce_repository import CommerceRepository


PATH = "/orders/order-1/delivery"


@pytest.fixture
def delivery_repo(tmp_path, monkeypatch):
    repo = CommerceRepository(tmp_path / "commerce.json")
    repo.save({
        "customers": {},
        "carts": {},
        "orders": {
            "order-1": {
                "id": "order-1",
                "customer_id": "customer-1",
                "restaurant_id": "restaurant-1",
                "delivery_address": "Original address",
                "items": [],
                "subtotal_cents": 0,
                "total_cents": 0,
                "status": "ready",
                "created_at": "2026-12-04T12:00:00+00:00",
            },
        },
    })
    monkeypatch.setattr(delivery_router.service, "repo", repo)
    return repo


def test_delivery_progression_keeps_order_consistent(admin_client, delivery_repo):
    assert admin_client.post(PATH).status_code == 201
    assigned = admin_client.patch(PATH + "/driver", json={"driver_id": "driver-1"})
    assert assigned.status_code == 200
    assert assigned.json()["driver_id"] == "driver-1"

    for status in ("out_for_delivery", "delivered"):
        response = admin_client.patch(PATH + "/status", json={"status": status})
        assert response.status_code == 200
        data = delivery_repo.read()
        assert data["orders"]["order-1"]["status"] == status
        assert data["deliveries"]["order-1"]["status"] == status

    response = admin_client.get(PATH)
    assert response.status_code == 200
    assert response.json()["status"] == "delivered"
    before = delivery_repo.read()
    assert admin_client.patch(PATH + "/status", json={"status": "out_for_delivery"}).status_code == 409
    assert admin_client.patch(PATH + "/driver", json={"driver_id": "driver-2"}).status_code == 409
    assert delivery_repo.read() == before


@pytest.mark.parametrize("status", ["created", "confirmed", "preparing", "cancelled", "delivered"])
def test_delivery_requires_ready_order(admin_client, delivery_repo, status):
    data = delivery_repo.read()
    data["orders"]["order-1"]["status"] = status
    delivery_repo.save(data)
    assert admin_client.post(PATH).status_code == 409
    assert delivery_repo.read() == data


def test_delivery_rejects_duplicate_missing_driver_and_skipped_progress(admin_client, delivery_repo):
    assert admin_client.post(PATH).status_code == 201
    before = delivery_repo.read()
    assert admin_client.post(PATH).status_code == 409
    assert admin_client.patch(PATH + "/driver", json={"driver_id": "   "}).status_code == 422
    assert admin_client.patch(PATH + "/status", json={"status": "out_for_delivery"}).status_code == 409
    assert admin_client.patch(PATH + "/status", json={"status": "delivered"}).status_code == 409
    assert delivery_repo.read() == before


@pytest.mark.parametrize("target", ["out_for_delivery", "delivered"])
def test_failed_save_preserves_both_states(admin_client, delivery_repo, monkeypatch, target):
    assert admin_client.post(PATH).status_code == 201
    assert admin_client.patch(PATH + "/driver", json={"driver_id": "driver-1"}).status_code == 200
    if target == "delivered":
        assert admin_client.patch(PATH + "/status", json={"status": "out_for_delivery"}).status_code == 200
    before = delivery_repo.read()

    def fail_save(data):
        raise OSError("Simulated disk failure")

    monkeypatch.setattr(delivery_repo, "save", fail_save)
    response = admin_client.patch(PATH + "/status", json={"status": target})
    assert response.status_code == 503
    assert delivery_repo.read() == before


def test_customer_can_read_own_delivery_but_cannot_manage_it(admin_client, delivery_repo, monkeypatch):
    assert admin_client.post(PATH).status_code == 201
    monkeypatch.setitem(app.dependency_overrides, current_user, lambda: {"id": "customer-1", "role": "customer"})
    assert admin_client.get(PATH).status_code == 200
    assert admin_client.post(PATH).status_code == 403
    assert admin_client.patch(PATH + "/driver", json={"driver_id": "driver-1"}).status_code == 403
    assert admin_client.patch(PATH + "/status", json={"status": "out_for_delivery"}).status_code == 403
    monkeypatch.setitem(app.dependency_overrides, current_user, lambda: {"id": "customer-2", "role": "customer"})
    assert admin_client.get(PATH).status_code == 403
