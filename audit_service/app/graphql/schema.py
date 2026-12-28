import uuid
from datetime import datetime
from typing import Optional

from typing import Annotated
import strawberry

from app.core.database import async_session
from app.models.audit_event import AuditEvent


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


@strawberry.type
class Query:

    @strawberry.field
    async def events_by_order(self, order_id: uuid.UUID) -> list[AuditEventType]:

        async with async_session() as db:
            from sqlalchemy import select

            stmt = (
                select(AuditEvent)
                .where(AuditEvent.order_id == order_id)
                .order_by(AuditEvent.occurred_at.asc())
            )
            result = await db.execute(stmt)
            rows = result.scalars().all()
            return [AuditEventType.from_model(row) for row in rows]

    @strawberry.field
    async def events_by_time_range(
        self,
        from_: Annotated[datetime, strawberry.argument(name="from")],
        to: Annotated[datetime, strawberry.argument(name="to")],
    ) -> list[AuditEventType]:

        async with async_session() as db:
            from sqlalchemy import select

            stmt = (
                select(AuditEvent)
                .where(AuditEvent.occurred_at >= from_)
                .where(AuditEvent.occurred_at < to)
                .order_by(AuditEvent.occurred_at.asc())
            )
            result = await db.execute(stmt)
            rows = result.scalars().all()
            return [AuditEventType.from_model(row) for row in rows]


@classmethod
def _from_model(cls, row: AuditEvent) -> "AuditEventType":
    return cls(
        id=row.id,
        event_id=row.event_id,
        event_type=row.event_type,
        order_id=row.order_id,
        sku=row.sku,
        quantity=row.quantity,
        payload=row.payload,
        trace_id=row.trace_id,
        occurred_at=row.occurred_at,
        recorded_at=row.recorded_at,
    )


AuditEventType.from_model = _from_model

schema = strawberry.Schema(query=Query)
