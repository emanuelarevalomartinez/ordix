from fastapi import APIRouter

from app.api.routes.orders import router as orders_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(orders_router)