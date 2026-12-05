from fastapi import APIRouter, Depends

from app.core.auth import current_user, require_admin
from app.schemas.order import OrderResponse, OrderStatusUpdate
from app.services.commerce_services import order_service


router = APIRouter(tags=["Orders"])
service = order_service

ERROR_401 = {401: {"description": "Authentication required or invalid credentials"}}
ERROR_403 = {403: {"description": "Account deactivated or access forbidden"}}
ERROR_404 = {404: {"description": "Requested resource not found"}}
ERROR_409 = {409: {"description": "Invalid order-state transition"}}


@router.get(
    "/orders",
    response_model=list[OrderResponse],
    responses={**ERROR_401, **ERROR_403},
)
def orders(user=Depends(current_user)):
    return service.list_orders(user["id"])


@router.get(
    "/orders/{order_id}",
    response_model=OrderResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_404},
)
def order(order_id: str, user=Depends(current_user)):
    return service.get_order(user["id"], order_id)

@router.patch(
    "/orders/{order_id}/status",
    response_model=OrderResponse,
    dependencies=[Depends(require_admin)],
    responses={**ERROR_401, **ERROR_403, **ERROR_404, **ERROR_409},
)
def update_order_status(order_id: str, update: OrderStatusUpdate):
    return service.update_order_status(order_id, update.status)


@router.post(
    "/orders/{order_id}/cancel",
    response_model=OrderResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_404, **ERROR_409},
)
def cancel_order(order_id: str, user=Depends(current_user)):
    return service.cancel_order(user["id"], order_id)
