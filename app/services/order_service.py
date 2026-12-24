from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.order import Order
from app.models.customer import Customer
from app.schemas.order import OrderCreate
from app.core.exceptions import NotFoundError


async def create_order(db: AsyncSession, data: OrderCreate) -> Order:

    customer = await db.get(Customer, data.customer_id)
    if not customer:
        raise NotFoundError(f"Customer {data.customer_id} not found")
    order = Order(
        customer_id=data.customer_id, product=data.product, amount=data.amount
    )

    db.add(order)
    await db.commit()
    await db.refresh(order)

    return order


async def get_order(db: AsyncSession, order_id: int) -> Order:
    order = await db.get(Order, order_id)
    if not order:
        raise NotFoundError(f"Order {order_id} not found")
    return order


async def list_orders_by_customer(
    db: AsyncSession, customer_id: int, page: int = 1, size: int = 10
) -> tuple[list[Order], int]:
    if page < 1:
        page = 1
    if size < 1:
        size = 10
    if size > 100:
        size = 100

    total = await db.scalar(
        select(func.count()).select_from(Order).where(Order.customer_id == customer_id)
    )
    offset = (page - 1) * size
    result = await db.scalars(
        select(Order)
        .where(Order.customer_id == customer_id)
        .order_by(Order.id)
        .offset(offset)
        .limit(size)
    )
    return list(result.all()), total

async def delete_order(db: AsyncSession, order_id: int) -> None:
    
    order = await get_order(db, order_id)
    
    await db.delete(order)
    await db.commit()
