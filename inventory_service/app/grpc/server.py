import logging
import re
from datetime import timezone

import grpc
from google.protobuf.timestamp_pb2 import Timestamp

from app.core.config import settings
from app.core.database import async_session
from app.core.exceptions import (
    AppError,
    BadRequestError,
    ConflictError,
    NotFoundError,
    ValidationError,
)
from app.grpc.generated.inventory_service import (
    inventory_service_pb2,
    inventory_service_pb2_grpc,
)
from app.services import inventory_service

logger = logging.getLogger(__name__)

SKU_RE = re.compile(r"^[A-Za-z0-9\-_]{1,64}$")


def _grpc_status_for_error(exc: AppError) -> grpc.StatusCode:
    if isinstance(exc, (BadRequestError, ValidationError)):
        return grpc.StatusCode.INVALID_ARGUMENT
    if isinstance(exc, NotFoundError):
        return grpc.StatusCode.NOT_FOUND
    if isinstance(exc, ConflictError):
        return grpc.StatusCode.ALREADY_EXISTS
    return grpc.StatusCode.INTERNAL


def _to_timestamp(value) -> Timestamp:
    timestamp = Timestamp()
    timestamp.FromDatetime(value.astimezone(timezone.utc))
    return timestamp


def _to_proto(item) -> inventory_service_pb2.InventoryResponse:
    return inventory_service_pb2.InventoryResponse(
        id=str(item.id),
        sku=item.sku,
        available_quantity=item.available_quantity,
        reserved_quantity=item.reserved_quantity,
        updated_at=_to_timestamp(item.updated_at),
    )


def _validate_sku(sku: str) -> None:
    if not SKU_RE.match(sku):
        raise BadRequestError("Invalid sku")


def _validate_create_request(
    request: inventory_service_pb2.CreateInventoryRequest,
) -> None:
    _validate_sku(request.sku)
    if request.available_quantity < 0:
        raise BadRequestError("available_quantity must be greater than or equal to 0")


class InventoryServiceServicer(inventory_service_pb2_grpc.InventoryServiceServicer):

    async def CreateInventory(self, request, context):
        try:
            _validate_create_request(request)
            async with async_session() as db:
                item = await inventory_service.create_inventory(
                    db,
                    sku=request.sku,
                    available_quantity=request.available_quantity,
                )
            return _to_proto(item)
        except AppError as exc:
            await context.abort(_grpc_status_for_error(exc), exc.message)
        except Exception:
            logger.exception("CreateInventory gRPC failed")
            await context.abort(
                grpc.StatusCode.INTERNAL, "Internal server error"
            )

    async def GetInventory(self, request, context):
        try:
            _validate_sku(request.sku)
            async with async_session() as db:
                item = await inventory_service.get_inventory_by_sku(
                    db, request.sku
                )
            return _to_proto(item)
        except AppError as exc:
            await context.abort(_grpc_status_for_error(exc), exc.message)
        except Exception:
            logger.exception("GetInventory gRPC failed")
            await context.abort(
                grpc.StatusCode.INTERNAL, "Internal server error"
            )


async def start_grpc_server() -> grpc.aio.Server:
    server = grpc.aio.server()
    inventory_service_pb2_grpc.add_InventoryServiceServicer_to_server(
        InventoryServiceServicer(), server
    )
    address = f"{settings.grpc_host}:{settings.grpc_port}"
    server.add_insecure_port(address)
    await server.start()
    logger.info("Inventory gRPC server started on %s", address)
    return server


async def stop_grpc_server(server: grpc.aio.Server | None) -> None:
    if server is not None:
        await server.stop(grace=5)
        logger.info("Inventory gRPC server stopped")
