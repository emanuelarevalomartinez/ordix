import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db
from app.schemas.customer import CustomerCreate, CustomerUpdate, CustomerResponse
from app.schemas.pagination import Page
from app.services import customer_service

router = APIRouter(prefix="/customers", tags=["customers"])


@router.post("/", response_model=CustomerResponse, status_code=201)
async def create_customer(data: CustomerCreate, db: AsyncSession = Depends(get_db)):
    return await customer_service.create_customer(db, data)


@router.get("/", response_model=Page[CustomerResponse])
async def list_customers(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    items, total = await customer_service.list_customers(db, page=page, size=size)

    return Page[CustomerResponse](
        items=[CustomerResponse.model_validate(c) for c in items],
        total=total,
        page=page,
        size=size,
        pages=(total + size - 1) // size,
    )


@router.get("/{customer_id}", response_model=CustomerResponse)
async def get_customer(customer_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    return await customer_service.get_customer(db, customer_id)


@router.patch("/{customer_id}", response_model=CustomerResponse)
async def update_customer(
    customer_id: uuid.UUID, data: CustomerUpdate, db: AsyncSession = Depends(get_db)
):
    return await customer_service.update_customer(db, customer_id, data)


@router.delete("/{customer_id}", status_code=204)
async def delete_customer(customer_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    await customer_service.delete_customer(db, customer_id)
