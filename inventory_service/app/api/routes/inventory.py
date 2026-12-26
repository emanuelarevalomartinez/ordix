from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.schemas.inventory import InventoryItemCreate, InventoryResponse
from app.services import inventory_service

router = APIRouter(prefix="/inventory", tags=["inventory"])


@router.post(
    "/",
    response_model=InventoryResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_inventory(
    data: InventoryItemCreate,
    db: AsyncSession = Depends(get_db_session),
) -> InventoryResponse:

    item = await inventory_service.create_inventory(db, data)
    return InventoryResponse.model_validate(item)


@router.get(
    "/{sku}",
    response_model=InventoryResponse,
    status_code=status.HTTP_200_OK,
)
async def get_inventory(
    sku: str,
    db: AsyncSession = Depends(get_db_session),
) -> InventoryResponse:
    item = await inventory_service.get_inventory_by_sku(db, sku)
    return InventoryResponse.model_validate(item)