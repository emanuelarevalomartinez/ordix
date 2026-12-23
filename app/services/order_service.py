from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.order import Order
from app.models.customer import Customer
from app.schemas.order import OrderCreate
from app.core.exceptions import NotFoundError

async def create_order(db: AsyncSession, data: OrderCreate) -> Order:
    customer = await db.get(Customer, data.customer_id)
    if not customer:
        raise NotFoundError(f"Customer {data.customer_id} not found")
    order = Order(customer_id=data.customer_id, product=data.product, amount=data.amount)
    db.add(order)
    await db.commit()
    await db.refresh(order)
    return order

async def list_orders_by_customer(db: AsyncSession, customer_id: int) -> list[Order]:
    result = await db.scalars(select(Order).where(Order.customer_id == customer_id))
    return list(result.all())