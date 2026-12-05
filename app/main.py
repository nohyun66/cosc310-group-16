from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.api.routes.restaurant_router import router as restaurant_router
from app.api.routes.item_router import router as item_router
from app.api.routes.auth_router import router as auth_router
from app.api.routes.customer_router import router as customer_router
from app.api.routes.cart_router import router as cart_router
from app.api.routes.order_router import router as order_router
from app.api.routes.report_router import router as report_router
from app.api.routes.delivery_router import router as delivery_router

app = FastAPI(
    title="COSC 310 Group 16",
    version="0.1.0"
)

app.include_router(restaurant_router)
app.include_router(item_router)
app.include_router(auth_router)
app.include_router(customer_router)
app.include_router(cart_router)
app.include_router(order_router)
app.include_router(report_router)
app.include_router(delivery_router)

@app.get("/health")
def health():
    return {"status": "ok"}


app.mount(
    "/",
    StaticFiles(directory=Path(__file__).resolve().parents[1] / "web", html=True),
    name="web",
)