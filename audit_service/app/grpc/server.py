import logging
import uuid
from datetime import timezone

import grpc
from google.protobuf import json_format, struct_pb2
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
from app.grpc.generated.audit_service import (
    audit_service_pb2,
    audit_service_pb2_grpc,
)
from app.services import audit_service

logger = logging.getLogger(__name__)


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


def _to_proto(row) -> audit_service_pb2.AuditEvent:
    payload = struct_pb2.Struct()
    json_format.ParseDict(row.payload or {}, payload)
    return audit_service_pb2.AuditEvent(
        id=str(row.id),
        event_id=str(row.event_id),
        event_type=row.event_type,
        order_id=str(row.order_id),
        sku=row.sku,
        quantity=row.quantity,
        payload=payload,
        trace_id=row.trace_id or "",
        occurred_at=_to_timestamp(row.occurred_at),
        recorded_at=_to_timestamp(row.recorded_at),
    )


def _parse_order_id(raw_order_id: str) -> uuid.UUID:
    try:
        return uuid.UUID(raw_order_id)
    except (ValueError, AttributeError) as exc:
        raise BadRequestError("Invalid order_id") from exc


class AuditServiceServicer(audit_service_pb2_grpc.AuditServiceServicer):

    async def GetEventsByOrder(self, request, context):
        try:
            order_id = _parse_order_id(request.order_id)
            async with async_session() as db:
                rows = await audit_service.get_events_by_order(
                    db, order_id=order_id
                )
            return audit_service_pb2.AuditEventsResponse(
                events=[_to_proto(row) for row in rows]
            )
        except AppError as exc:
            await context.abort(_grpc_status_for_error(exc), exc.message)
        except Exception:
            logger.exception("GetEventsByOrder gRPC failed")
            await context.abort(
                grpc.StatusCode.INTERNAL, "Internal server error"
            )

    async def GetEventsByTimeRange(self, request, context):
        try:
            if not request.HasField("from_time") or not request.HasField("to_time"):
                raise BadRequestError("from_time and to_time are required")

            from_time = request.from_time.ToDatetime(tzinfo=timezone.utc)
            to_time = request.to_time.ToDatetime(tzinfo=timezone.utc)
            if from_time >= to_time:
                raise BadRequestError("from_time must be earlier than to_time")

            async with async_session() as db:
                rows = await audit_service.get_events_by_time_range(
                    db, from_time=from_time, to_time=to_time
                )
            return audit_service_pb2.AuditEventsResponse(
                events=[_to_proto(row) for row in rows]
            )
        except AppError as exc:
            await context.abort(_grpc_status_for_error(exc), exc.message)
        except Exception:
            logger.exception("GetEventsByTimeRange gRPC failed")
            await context.abort(
                grpc.StatusCode.INTERNAL, "Internal server error"
            )


async def start_grpc_server() -> grpc.aio.Server:
    server = grpc.aio.server()
    audit_service_pb2_grpc.add_AuditServiceServicer_to_server(
        AuditServiceServicer(), server
    )
    address = f"{settings.grpc_host}:{settings.grpc_port}"
    server.add_insecure_port(address)
    await server.start()
    logger.info("Audit gRPC server started on %s", address)
    return server


async def stop_grpc_server(server: grpc.aio.Server | None) -> None:
    if server is not None:
        await server.stop(grace=5)
        logger.info("Audit gRPC server stopped")
