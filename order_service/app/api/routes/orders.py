import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.schemas.order import OrderCreate, OrderResponse
from app.services import order_service

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post(
    "/",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_order(
    data: OrderCreate,
    db: AsyncSession = Depends(get_db_session),
) -> OrderResponse:

    order = await order_service.create_order(db, data)
    return OrderResponse.model_validate(order)

@router.get(
    "/generate-uuid",
    status_code=status.HTTP_200_OK,
)
async def generate_uuid() -> dict[str, str]:
    return {"uuid": str(uuid.uuid4())}


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    status_code=status.HTTP_200_OK,
)
async def get_order(
    order_id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
) -> OrderResponse:
    order = await order_service.get_order_by_id(db, order_id)
    return OrderResponse.model_validate(order)