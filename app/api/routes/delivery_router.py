from fastapi import APIRouter, Depends

from app.core.auth import current_user, require_admin
from app.schemas.delivery import (
    DeliveryDriverRequest,
    DeliveryResponse,
    DeliveryStatusRequest,
)
from app.services.delivery_service import DeliveryService


router = APIRouter(tags=["Deliveries"])
service = DeliveryService()


@router.post("/orders/{order_id}/delivery", response_model=DeliveryResponse, status_code=201)
def create_delivery(order_id: str, _admin=Depends(require_admin)):
    return service.create_delivery(order_id)


@router.get("/orders/{order_id}/delivery", response_model=DeliveryResponse)
def get_order_delivery(order_id: str, user=Depends(current_user)):
    return service.get_order_delivery_for_user(order_id, user)


@router.patch("/orders/{order_id}/delivery/driver", response_model=DeliveryResponse)
def assign_driver(
    order_id: str,
    payload: DeliveryDriverRequest,
    _admin=Depends(require_admin),
):
    return service.assign_driver(order_id, payload.driver_id)


@router.patch("/orders/{order_id}/delivery/status", response_model=DeliveryResponse)
def update_delivery_status(
    order_id: str,
    payload: DeliveryStatusRequest,
    _admin=Depends(require_admin),
):
    return service.update_status(order_id, payload.status)
