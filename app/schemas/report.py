from pydantic import BaseModel, Field


class RestaurantRevenue(BaseModel):
    restaurant_id: str
    revenue_cents: int = Field(ge=0)


class MostOrderedItem(BaseModel):
    item_id: str
    name: str
    quantity_ordered: int = Field(gt=0)


class OrderStatusCount(BaseModel):
    status: str
    count: int = Field(ge=0)