


    
  
import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api.routes.auth_router import service as auth_service
from app.api.routes.customer_router import service as customer_service
from app.api.routes.cart_router import service as cart_service
from app.api.routes.order_router import service as order_service
from app.repositories import item_repository, restaurant_repository, json_storage
from app.repositories.commerce_repository import CommerceRepository


@pytest.fixture
def checkout_case(tmp_path, monkeypatch, isolated_items, isolated_restaurants):
    repo = CommerceRepository(tmp_path / "commerce.json")
    for service in (auth_service, customer_service, cart_service, order_service):
        monkeypatch.setattr(service, "repo", repo)
    monkeypatch.setattr(auth_service, "sessions", {})
    with TestClient(app) as client:
        response = client.post("/customers/register", json={
            "name": "Checkout Test",
            "email": "checkout-m3@example.com",
            "password": "test-password-123",
            "address": "123 Original Street",
        })
        assert response.status_code == 201, response.text
        login = client.post("/customers/login", json={
            "email": "checkout-m3@example.com",
            "password": "test-password-123",
        })
        assert login.status_code == 200, login.text
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        customer_id = client.get("/customers/me", headers=headers).json()["id"]
        menu = client.get("/restaurants/1/menu")
        assert menu.status_code == 200, menu.text
        item = menu.json()[0]
        added = client.post("/cart/items", headers=headers, json={
            "item_id": item["id"], "quantity": 2,
        })
        assert added.status_code == 200, added.text
        yield client, headers, repo, customer_id, item


def test_checkout_uses_price_updated_after_adding_to_cart(checkout_case):
    client, headers, repo, customer_id, item = checkout_case
    rows = json.loads(item_repository.DATA_PATH.read_text(encoding="utf-8"))
    new_price = item["price"] + 350
    for row in rows:
        if row["id"] == item["id"]:
            row["price"] = new_price
    item_repository.DATA_PATH.write_text(json.dumps(rows), encoding="utf-8")

    response = client.post("/checkout", headers=headers)
    assert response.status_code == 201, response.text
    order = response.json()
    assert order["items"][0]["unit_price_cents"] == new_price
    assert order["items"][0]["line_total_cents"] == 2 * new_price
    assert order["subtotal_cents"] == order["total_cents"] == 2 * new_price
    saved = repo.read()
    assert saved["orders"][order["id"]]["total_cents"] == 2 * new_price
    assert customer_id not in saved["carts"]
    assert client.get("/cart", headers=headers).json()["items"] == []


def test_order_snapshot_survives_resource_changes_and_removal(checkout_case):
    client, headers, repo, customer_id, item = checkout_case
    restaurant_name = client.get("/restaurants/1").json()["name"]
    response = client.post("/checkout", headers=headers)
    assert response.status_code == 201, response.text
    original = response.json()
    assert original["restaurant_name"] == restaurant_name
    assert original["delivery_address"] == "123 Original Street"
    assert original["items"][0]["name"] == item["name"]
    persisted = repo.read()["orders"][original["id"]]

    items = json.loads(item_repository.DATA_PATH.read_text(encoding="utf-8"))
    for row in items:
        if row["id"] == item["id"]:
            row["name"] = "Renamed item"
            row["price"] += 750
            row["available"] = False
    item_repository.DATA_PATH.write_text(json.dumps(items), encoding="utf-8")
    restaurants = json.loads(restaurant_repository.DATA_PATH.read_text(encoding="utf-8"))
    for row in restaurants:
        if row["id"] == "1":
            row["name"] = "Renamed restaurant"
            row["is_open"] = False
    restaurant_repository.DATA_PATH.write_text(json.dumps(restaurants), encoding="utf-8")
    updated = client.patch("/customers/me", headers=headers, json={"address": "456 New Street"})
    assert updated.status_code == 200, updated.text

    retrieved = client.get(f"/orders/{original['id']}", headers=headers)
    assert retrieved.status_code == 200, retrieved.text
    assert retrieved.json() == original
    assert repo.read()["orders"][original["id"]] == persisted

    item_repository.DATA_PATH.write_text(
        json.dumps([row for row in items if row["id"] != item["id"]]), encoding="utf-8",
    )
    restaurant_repository.DATA_PATH.write_text(
        json.dumps([row for row in restaurants if row["id"] != "1"]), encoding="utf-8",
    )
    retrieved = client.get(f"/orders/{original['id']}", headers=headers)
    assert retrieved.status_code == 200, retrieved.text
    assert retrieved.json() == original


def test_checkout_replace_failure_preserves_cart_and_creates_no_order(checkout_case, monkeypatch):
    client, headers, repo, customer_id, item = checkout_case
    before = repo.path.read_bytes()

    def fail_replace(source, destination):
        raise OSError("Simulated disk replacement failure")

    monkeypatch.setattr(json_storage.os, "replace", fail_replace)
    response = client.post("/checkout", headers=headers)
    assert response.status_code == 503, response.text
    assert repo.path.read_bytes() == before
    assert repo.read()["orders"] == {}
    assert repo.read()["carts"][customer_id]["items"][item["id"]] == 2
    assert client.get("/cart", headers=headers).json()["items"][0]["quantity"] == 2


@pytest.mark.parametrize("quantity", [0, -1, 1.5, True, "two"])
def test_checkout_rejects_invalid_persisted_quantities(checkout_case, quantity):
    client, headers, repo, customer_id, item = checkout_case
    data = repo.read()
    data["carts"][customer_id]["items"][item["id"]] = quantity
    repo.save(data)
    before = repo.path.read_bytes()
    response = client.post("/checkout", headers=headers)
    assert response.status_code == 409, response.text
    assert repo.path.read_bytes() == before


def test_checkout_rejects_empty_cart_without_saving(checkout_case):
    client, headers, repo, customer_id, item = checkout_case
    data = repo.read()
    data["carts"][customer_id]["items"] = {}
    repo.save(data)
    before = repo.path.read_bytes()
    response = client.post("/checkout", headers=headers)
    assert response.status_code == 409, response.text
    assert repo.path.read_bytes() == before


@pytest.mark.parametrize("resource", ["item", "restaurant"])
def test_checkout_rejects_unavailability_without_partial_save(checkout_case, resource):
    client, headers, repo, customer_id, item = checkout_case
    if resource == "item":
        path, resource_id, flag = item_repository.DATA_PATH, item["id"], "available"
    else:
        path, resource_id, flag = restaurant_repository.DATA_PATH, "1", "is_open"
    rows = json.loads(path.read_text(encoding="utf-8"))
    for row in rows:
        if row["id"] == resource_id:
            row[flag] = False
    path.write_text(json.dumps(rows), encoding="utf-8")
    before = repo.path.read_bytes()
    response = client.post("/checkout", headers=headers)
    assert response.status_code == 409, response.text
    assert repo.path.read_bytes() == before


def test_checkout_rejects_blank_delivery_address(checkout_case):
    client, headers, repo, customer_id, item = checkout_case
    data = repo.read()
    data["customers"][customer_id]["address"] = "   "
    repo.save(data)
    before = repo.path.read_bytes()
    response = client.post("/checkout", headers=headers)
    assert response.status_code == 409, response.text
    assert repo.path.read_bytes() == before

