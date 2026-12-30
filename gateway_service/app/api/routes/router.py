from fastapi import APIRouter

from app.api.routes.order_routes.orders import router as orders_router
from app.api.routes.inventory_routes.inventory import router as inventory_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(orders_router)
api_router.include_router(inventory_router)