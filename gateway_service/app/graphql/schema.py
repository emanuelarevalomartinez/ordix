import uuid
from datetime import datetime, timezone
from typing import Annotated, Optional

import strawberry
from google.protobuf import json_format, timestamp_pb2
from graphql import GraphQLError

from app.core.exceptions import AppError
from app.grpc.clients import call_grpc, grpc_clients
from app.grpc.generated.audit_service import audit_service_pb2


@strawberry.type
class AuditEventType:
    id: uuid.UUID
    event_id: uuid.UUID
    event_type: str
    order_id: uuid.UUID
    sku: str
    quantity: int
    payload: strawberry.scalars.JSON
    trace_id: Optional[str]
    occurred_at: datetime
    recorded_at: datetime


def _to_timestamp(value: datetime) -> timestamp_pb2.Timestamp:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    timestamp = timestamp_pb2.Timestamp()
    timestamp.FromDatetime(value.astimezone(timezone.utc))
    return timestamp


def _proto_to_audit_event(
    item: audit_service_pb2.AuditEvent,
) -> AuditEventType:
    payload = (
        json_format.MessageToDict(item.payload)
        if item.HasField("payload")
        else {}
    )
    return AuditEventType(
        id=uuid.UUID(item.id),
        event_id=uuid.UUID(item.event_id),
        event_type=item.event_type,
        order_id=uuid.UUID(item.order_id),
        sku=item.sku,
        quantity=item.quantity,
        payload=payload,
        trace_id=item.trace_id or None,
        occurred_at=item.occurred_at.ToDatetime(tzinfo=timezone.utc),
        recorded_at=item.recorded_at.ToDatetime(tzinfo=timezone.utc),
    )


async def _call_audit(rpc, request):
    try:
        return await call_grpc(rpc, request)
    except AppError as exc:
        raise GraphQLError(
            exc.message,
            extensions={
                "code": exc.code,
                "status_code": exc.status_code,
            },
        ) from exc


@strawberry.type
class Query:

    @strawberry.field
    async def events_by_order(self, order_id: uuid.UUID) -> list[AuditEventType]:
        reply = await _call_audit(
            grpc_clients.audit_stub.GetEventsByOrder,
            audit_service_pb2.GetEventsByOrderRequest(order_id=str(order_id)),
        )
        return [_proto_to_audit_event(item) for item in reply.events]

    @strawberry.field
    async def events_by_time_range(
        self,
        from_: Annotated[datetime, strawberry.argument(name="from")],
        to: Annotated[datetime, strawberry.argument(name="to")],
    ) -> list[AuditEventType]:
        request = audit_service_pb2.GetEventsByTimeRangeRequest(
            from_time=_to_timestamp(from_),
            to_time=_to_timestamp(to),
        )
        reply = await _call_audit(
            grpc_clients.audit_stub.GetEventsByTimeRange,
            request,
        )
        return [_proto_to_audit_event(item) for item in reply.events]


schema = strawberry.Schema(query=Query)
