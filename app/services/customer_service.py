from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.customer import Customer
from app.schemas.customer import CustomerCreate, CustomerUpdate
from app.core.exceptions import NotFoundError, ConflictError

async def create_customer(db: AsyncSession, data: CustomerCreate) -> Customer:
    existing = await db.scalar(select(Customer).where(Customer.email == data.email))
    if existing:
        raise ConflictError(f"Email {data.email} already registered")
    customer = Customer(name=data.name, email=data.email)
    db.add(customer)
    await db.commit()
    await db.refresh(customer)
    return customer

async def get_customer(db: AsyncSession, customer_id: int) -> Customer:
    customer = await db.get(Customer, customer_id)
    if not customer:
        raise NotFoundError(f"Customer {customer_id} not found")
    return customer

async def update_customer(db: AsyncSession, customer_id: int, data: CustomerUpdate) -> Customer:
    customer = await get_customer(db, customer_id)
    if data.name is not None:
        customer.name = data.name
    if data.email is not None:
        customer.email = data.email
    await db.commit()
    await db.refresh(customer)
    return customer