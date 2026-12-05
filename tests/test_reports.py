import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api.routes import report_router
from app.core.auth import current_user
from app.repositories.commerce_repository import CommerceRepository
from app.services.report_service import ReportService


REPORT_PATHS = [
    "/reports/revenue",
    "/reports/top-items",
    "/reports/order-counts",
]

def _line(item_id, name, quantity, price):
    return {
        "item_id": item_id,
        "name": name,
        "quantity": quantity,
        "unit_price_cents": price,
        "line_total_cents": quantity * price,
    }


def _order(order_id, restaurant_id, status, items):
    total = sum(item["line_total_cents"] for item in items)
    return {
        "id": order_id,
        "customer_id": "buyer-1",
        "restaurant_id": restaurant_id,
        "delivery_address": "123 Demo Street",
        "items": items,
        "subtotal_cents": total,
        "total_cents": total,
        "status": status,
        "created_at": "2026-12-01T12:00:00+00:00",
    }


def _sample_orders():
    return {
        "delivered-3": _order(
            "delivered-3",
            "2",
            "delivered",
            [_line("R2-curry", "Curry", 2, 900)],
        ),
        "delivered-1": _order(
            "delivered-1",
            "1",
            "delivered",
            [
                _line("R1-tea", "Tea", 1, 300),
                _line("R1-beef-pie", "Beef pie", 2, 500),
            ],
        ),
        "delivered-2": _order(
            "delivered-2",
            "1",
            "delivered",
            [_line("R1-beef-pie", "Beef pie", 1, 600)],
        ),
        "created-1": _order(
            "created-1",
            "1",
            "created",
            [_line("R1-tea", "Tea", 2, 300)],
        ),
        "cancelled-1": _order(
            "cancelled-1",
            "1",
            "cancelled",
            [_line("R1-beef-pie", "Beef pie", 100, 500)],
        ),
    }


@pytest.fixture
def report_api(tmp_path, monkeypatch):
    repo = CommerceRepository(path=tmp_path / "commerce.json")
    repo.save({
        "customers": {},
        "carts": {},
        "orders": _sample_orders(),
    })

    monkeypatch.setattr(
        report_router, "service", ReportService(repo=repo)
    )

    user = {"id": "admin-1", "role": "admin", "active": True}
    monkeypatch.setitem(
        app.dependency_overrides, current_user, lambda: user
    )

    with TestClient(app) as client:
        yield client, repo, user


def test_revenue_uses_delivered_order_totals(report_api):
    client, _, _ = report_api

    response = client.get("/reports/revenue")

    assert response.status_code == 200
    assert response.json() == [
        {"restaurant_id": "1", "revenue_cents": 1900},
        {"restaurant_id": "2", "revenue_cents": 1800},
    ]


def test_popularity_sums_quantities_and_breaks_ties_by_id(report_api):
    client, _, _ = report_api

    response = client.get("/reports/top-items")

    assert response.status_code == 200
    assert response.json() == [
        {
            "item_id": "R1-beef-pie",
            "name": "Beef pie",
            "quantity_ordered": 3,
        },
        {
            "item_id": "R1-tea",
            "name": "Tea",
            "quantity_ordered": 3,
        },
        {
            "item_id": "R2-curry",
            "name": "Curry",
            "quantity_ordered": 2,
        },
    ]


def test_status_counts_include_cancelled_orders(report_api):
    client, _, _ = report_api

    response = client.get("/reports/order-counts")

    assert response.status_code == 200
    assert response.json() == [
        {"status": "cancelled", "count": 1},
        {"status": "created", "count": 1},
        {"status": "delivered", "count": 3},
    ]


@pytest.mark.parametrize("path", REPORT_PATHS)
def test_empty_order_data_returns_empty_report(report_api, path):
    client, repo, _ = report_api
    db = repo.read()
    db["orders"] = {}
    repo.save(db)

    response = client.get(path)

    assert response.status_code == 200
    assert response.json() == []


def test_cancelled_orders_do_not_add_revenue_or_popularity(report_api):
    client, repo, _ = report_api
    db = repo.read()
    cancelled = db["orders"]["cancelled-1"]
    db["orders"] = {cancelled["id"]: cancelled}
    repo.save(db)

    assert client.get("/reports/revenue").json() == []
    assert client.get("/reports/top-items").json() == []
    assert client.get("/reports/order-counts").json() == [
        {"status": "cancelled", "count": 1}
    ]


@pytest.mark.parametrize("path", REPORT_PATHS)
def test_reports_require_authentication(report_api, monkeypatch, path):
    client, _, _ = report_api
    monkeypatch.delitem(app.dependency_overrides, current_user)

    response = client.get(path)

    assert response.status_code == 401


@pytest.mark.parametrize("role", ["customer", "restaurant"])
@pytest.mark.parametrize("path", REPORT_PATHS)
def test_platform_reports_require_admin(report_api, role, path):
    client, _, user = report_api
    user["role"] = role

    response = client.get(path)

    assert response.status_code == 403


def test_reports_do_not_write_to_storage(report_api, monkeypatch):
    client, repo, _ = report_api
    before = repo.path.read_bytes()

    def reject_write(data):
        raise AssertionError("Report requests must not save data")

    monkeypatch.setattr(repo, "save", reject_write)

    for path in REPORT_PATHS:
        assert client.get(path).status_code == 200

    assert repo.path.read_bytes() == before


def test_reports_use_stored_item_names_and_prices(report_api):
    client, repo, _ = report_api
    historic = _order(
        "historic",
        "1",
        "delivered",
        [_line("R1-beef-pie", "Original pie name", 2, 500)],
    )
    db = repo.read()
    db["orders"] = {historic["id"]: historic}
    repo.save(db)

    assert client.get("/reports/revenue").json() == [
        {"restaurant_id": "1", "revenue_cents": 1000}
    ]
    assert client.get("/reports/top-items").json() == [
        {
            "item_id": "R1-beef-pie",
            "name": "Original pie name",
            "quantity_ordered": 2,
        }
    ]