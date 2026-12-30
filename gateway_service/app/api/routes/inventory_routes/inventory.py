import uuid
from datetime import timezone

from fastapi import APIRouter, status

from app.core.exceptions import BadRequestError
from app.grpc.clients import call_grpc, grpc_clients
from app.grpc.generated.inventory_service import inventory_service_pb2
from app.schemas.inventory_schemas.inventory import (
    InventoryItemCreate,
    InventoryResponse,
)

router = APIRouter(prefix="/inventory", tags=["inventory"])


def _to_inventory_response(
    message: inventory_service_pb2.InventoryResponse,
) -> InventoryResponse:
    try:
        item_id = uuid.UUID(message.id)
        updated_at = message.updated_at.ToDatetime(tzinfo=timezone.utc)
    except (ValueError, AttributeError) as exc:
        raise BadRequestError(
            "Invalid inventory response from inventory_service"
        ) from exc

    return InventoryResponse(
        id=item_id,
        sku=message.sku,
        available_quantity=message.available_quantity,
        reserved_quantity=message.reserved_quantity,
        updated_at=updated_at,
    )


@router.post(
    "/",
    response_model=InventoryResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_inventory(data: InventoryItemCreate) -> InventoryResponse:
    request = inventory_service_pb2.CreateInventoryRequest(
        sku=data.sku,
        available_quantity=data.available_quantity,
    )
    reply = await call_grpc(
        grpc_clients.inventory_stub.CreateInventory, request
    )
    return _to_inventory_response(reply)


@router.get(
    "/{sku}",
    response_model=InventoryResponse,
    status_code=status.HTTP_200_OK,
)
async def get_inventory(sku: str) -> InventoryResponse:
    request = inventory_service_pb2.GetInventoryRequest(sku=sku)
    reply = await call_grpc(grpc_clients.inventory_stub.GetInventory, request)
    return _to_inventory_response(reply)
