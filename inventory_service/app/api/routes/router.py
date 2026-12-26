from fastapi import APIRouter

from app.api.routes.inventory import router as inventory_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(inventory_router)