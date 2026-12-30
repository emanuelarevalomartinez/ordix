import logging
import re
import uuid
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
from app.grpc.generated.order_service import (
    order_service_pb2,
    order_service_pb2_grpc,
)
from app.services import order_service

logger = logging.getLogger(__name__)

CUSTOMER_ID_RE = re.compile(r"^[A-Za-z0-9\-_]{1,64}$")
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


def _to_proto(order) -> order_service_pb2.OrderResponse:
    status = getattr(order.status, "value", order.status)
    return order_service_pb2.OrderResponse(
        id=str(order.id),
        customer_id=order.customer_id,
        sku=order.sku,
        quantity=order.quantity,
        status=status,
        created_at=_to_timestamp(order.created_at),
        updated_at=_to_timestamp(order.updated_at),
    )


def _validate_create_request(request: order_service_pb2.CreateOrderRequest) -> None:
    if not CUSTOMER_ID_RE.match(request.customer_id):
        raise BadRequestError("Invalid customer_id")
    if not SKU_RE.match(request.sku):
        raise BadRequestError("Invalid sku")
    if request.quantity <= 0 or request.quantity > 10_000:
        raise BadRequestError("quantity must be between 1 and 10000")


def _parse_order_id(raw_order_id: str) -> uuid.UUID:
    try:
        return uuid.UUID(raw_order_id)
    except (ValueError, AttributeError) as exc:
        raise BadRequestError("Invalid order_id") from exc


class OrderServiceServicer(order_service_pb2_grpc.OrderServiceServicer):

    async def CreateOrder(self, request, context):
        try:
            _validate_create_request(request)
            async with async_session() as db:
                order = await order_service.create_order(
                    db,
                    customer_id=request.customer_id,
                    sku=request.sku,
                    quantity=request.quantity,
                )
            return _to_proto(order)
        except AppError as exc:
            await context.abort(_grpc_status_for_error(exc), exc.message)
        except Exception:
            logger.exception("CreateOrder gRPC failed")
            await context.abort(
                grpc.StatusCode.INTERNAL, "Internal server error"
            )

    async def GetOrder(self, request, context):
        try:
            order_id = _parse_order_id(request.order_id)
            async with async_session() as db:
                order = await order_service.get_order_by_id(db, order_id)
            return _to_proto(order)
        except AppError as exc:
            await context.abort(_grpc_status_for_error(exc), exc.message)
        except Exception:
            logger.exception("GetOrder gRPC failed")
            await context.abort(
                grpc.StatusCode.INTERNAL, "Internal server error"
            )


async def start_grpc_server() -> grpc.aio.Server:
    server = grpc.aio.server()
    order_service_pb2_grpc.add_OrderServiceServicer_to_server(
        OrderServiceServicer(), server
    )
    address = f"{settings.grpc_host}:{settings.grpc_port}"
    server.add_insecure_port(address)
    await server.start()
    logger.info("Order gRPC server started on %s", address)
    return server


async def stop_grpc_server(server: grpc.aio.Server | None) -> None:
    if server is not None:
        await server.stop(grace=5)
        logger.info("Order gRPC server stopped")
