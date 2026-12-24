import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db
from app.schemas.order import OrderCreate, OrderResponse
from app.schemas.pagination import Page
from app.services import order_service

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("/", response_model=OrderResponse, status_code=201)
async def create_order(data: OrderCreate, db: AsyncSession = Depends(get_db)):
    return await order_service.create_order(db, data)

@router.get("/customer/{customer_id}", response_model=Page[OrderResponse])
async def list_orders(
    customer_id: uuid.UUID,
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    items, total = await order_service.list_orders_by_customer(
        db, customer_id, page=page, size=size
    )
    return Page[OrderResponse](
        items=[OrderResponse.model_validate(o) for o in items],
        total=total,
        page=page,
        size=size,
        pages=(total + size - 1) // size,
    )

@router.get("/customer/{customer_id}", response_model=list[OrderResponse])
async def list_orders(customer_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    return await order_service.list_orders_by_customer(db, customer_id)

@router.delete("/{order_id}", status_code=204)
async def delete_order(order_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    await order_service.delete_order(db, order_id)
