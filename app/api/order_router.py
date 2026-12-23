from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db
from app.schemas.order import OrderCreate, OrderResponse
from app.services import order_service

router = APIRouter(prefix="/orders", tags=["orders"])

@router.post("/", response_model=OrderResponse, status_code=201)
async def create_order(data: OrderCreate, db: AsyncSession = Depends(get_db)):
    return await order_service.create_order(db, data)

@router.get("/customer/{customer_id}", response_model=list[OrderResponse])
async def list_orders(customer_id: int, db: AsyncSession = Depends(get_db)):
    return await order_service.list_orders_by_customer(db, customer_id)