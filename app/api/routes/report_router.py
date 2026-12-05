from fastapi import APIRouter, Depends

from app.core.auth import require_admin
from app.schemas.report import (
    MostOrderedItem,
    OrderStatusCount,
    RestaurantRevenue,
)
from app.services.commerce_services import report_service


router = APIRouter(
    prefix="/reports",
    tags=["Reports"],
    dependencies=[Depends(require_admin)],
    responses={
        401: {"description": "Authentication required or invalid credentials"},
        403: {"description": "Admin access required"},
    },
)
service = report_service


@router.get(
    "/revenue",
    response_model=list[RestaurantRevenue],
    summary="Delivered-order revenue by restaurant",
    description="Sum stored order totals in cents for delivered orders only.",
)
def revenue():
    return service.revenue_by_restaurant()


@router.get(
    "/top-items",
    response_model=list[MostOrderedItem],
    summary="Most-ordered menu items",
    description=(
        "Sum item quantities across non-cancelled orders. "
        "Sort by descending quantity, breaking ties by item ID."
    ),
)
def top_items():
    return service.most_ordered_items()


@router.get(
    "/order-counts",
    response_model=list[OrderStatusCount],
    summary="Order counts by status",
    description=(
        "Count all persisted orders, including cancelled orders. "
        "Return statuses present in the data, sorted by status name."
    ),
)
def order_counts():
    return service.order_counts_by_status()