import json

from fastapi import HTTPException

from app.repositories.commerce_repository import CommerceRepository


class DeliveryService:
    def __init__(self, repo=None):
        self.repo = repo or CommerceRepository()

    def _read(self):
        try:
            data = self.repo.read()
            data.setdefault("deliveries", {})
            return data
        except (OSError, json.JSONDecodeError) as exc:
            raise HTTPException(503, "Commerce data is unavailable") from exc

    def _save(self, data):
        try:
            self.repo.save(data)
        except OSError as exc:
            raise HTTPException(503, "Could not save delivery") from exc

    @staticmethod
    def _order(data, order_id):
        order = data["orders"].get(order_id)
        if order is None:
            raise HTTPException(404, "Order not found")
        return order

    @staticmethod
    def _delivery(data, order_id):
        delivery = data["deliveries"].get(order_id)
        if delivery is None:
            raise HTTPException(404, "Delivery not found")
        return delivery

    def create_delivery(self, order_id):
        with self.repo.lock:
            data = self._read()
            order = self._order(data, order_id)
            if order["status"] != "ready":
                raise HTTPException(409, "Order must be ready before delivery")
            if order_id in data["deliveries"]:
                raise HTTPException(409, "A delivery already exists for this order")

            delivery = {
                "order_id": order_id,
                "driver_id": None,
                "status": "created",
            }
            data["deliveries"][order_id] = delivery
            self._save(data)
            return delivery

    def get_order_delivery_for_user(self, order_id, user):
        data = self._read()
        order = self._order(data, order_id)
        if user.get("role") != "admin" and order["customer_id"] != user["id"]:
            raise HTTPException(403, "Order belongs to another customer")
        return self._delivery(data, order_id)

    def assign_driver(self, order_id, driver_id):
        driver_id = driver_id.strip()
        if not driver_id:
            raise HTTPException(422, "Driver ID cannot be blank")
        with self.repo.lock:
            data = self._read()
            order = self._order(data, order_id)
            delivery = self._delivery(data, order_id)
            if order["status"] != "ready" or delivery["status"] != "created":
                raise HTTPException(409, "Driver can only be assigned before dispatch")
            delivery["driver_id"] = driver_id
            self._save(data)
            return delivery

    def update_status(self, order_id, status):
        with self.repo.lock:
            data = self._read()
            order = self._order(data, order_id)
            delivery = self._delivery(data, order_id)

            if status == "out_for_delivery":
                if order["status"] != "ready" or delivery["status"] != "created":
                    raise HTTPException(409, "Order and delivery are not ready for dispatch")
            elif status == "delivered":
                if order["status"] != "out_for_delivery" or delivery["status"] != "out_for_delivery":
                    raise HTTPException(409, "Order and delivery must be out for delivery first")
            else:
                raise HTTPException(422, "Unsupported delivery status")

            if not delivery["driver_id"]:
                raise HTTPException(409, "Assign a driver before dispatch")

            # Persist both state changes together in the same JSON replacement.
            delivery["status"] = status
            order["status"] = status
            self._save(data)
            return delivery

