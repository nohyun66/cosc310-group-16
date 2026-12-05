from app.repositories.commerce_repository import CommerceRepository
from app.services.util import fail


class OrderService:
    STATUS_TRANSITIONS = {
        "created": {"confirmed"},
        "confirmed": {"preparing"},
        "preparing": {"ready"},
    }
    CANCELLABLE_STATUSES = {"created", "confirmed"}

    def __init__(self, repo=None):
        self.repo = repo or CommerceRepository()

    def get_order(self, customer_id, order_id):
        order = self.repo.read()["orders"].get(order_id)
        if not order:
            fail(404, "Order not found")
        if order["customer_id"] != customer_id:
            fail(403, "Order belongs to another customer")
        return order

    def list_orders(self, customer_id):
        return [
            order
            for order in self.repo.read()["orders"].values()
            if order["customer_id"] == customer_id
        ]

    def update_order_status(self, order_id, status):
        with self.repo.lock:
            db = self.repo.read()
            order = db["orders"].get(order_id)

            if not order:
                fail(404, "Order not found")

            allowed = self.STATUS_TRANSITIONS.get(order["status"], set())
            if status not in allowed:
                fail(
                    409,
                    f"Cannot change order from {order['status']} to {status}",
                )

            order["status"] = status
            self.repo.save(db)
            return order

    def cancel_order(self, customer_id, order_id):
        with self.repo.lock:
            db = self.repo.read()
            order = db["orders"].get(order_id)

            if not order:
                fail(404, "Order not found")
            if order["customer_id"] != customer_id:
                fail(403, "Order belongs to another customer")
            if order["status"] not in self.CANCELLABLE_STATUSES:
                fail(409, "Order can only be cancelled before preparation")

            order["status"] = "cancelled"
            self.repo.save(db)
            return order