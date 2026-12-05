from typing import Literal

from pydantic import BaseModel, Field


class DeliveryDriverRequest(BaseModel):
    driver_id: str = Field(min_length=1)


class DeliveryStatusRequest(BaseModel):
    status: Literal["out_for_delivery", "delivered"]


class DeliveryResponse(BaseModel):
    order_id: str
    driver_id: str | None
    status: Literal["created", "out_for_delivery", "delivered"]