from pydantic import BaseModel
from app.schemas.cart import CartItemResponse
from typing import Literal

class OrderResponse(BaseModel):
    id: str
    customer_id: str
    restaurant_id: str
    restaurant_name: str | None = None
    delivery_address: str
    items: list[CartItemResponse]
    subtotal_cents: int
    total_cents: int
    status: str
    created_at: str

class OrderStatusUpdate(BaseModel):
    status: Literal[
        "created",
        "confirmed",
        "preparing",
        "ready",
        "out_for_delivery",
        "delivered",
        "cancelled",
    ]