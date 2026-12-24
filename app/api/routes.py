from fastapi import APIRouter
from app.api import customer_router, order_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(customer_router.router)
api_router.include_router(order_router.router)