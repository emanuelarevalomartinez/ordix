import uuid
from datetime import datetime
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_event import AuditEvent
from app.models.processed_event import ProcessedEvent


async def record_event(
    db: AsyncSession,
    *,
    event_id: uuid.UUID,
    event_type: str,
    order_id: uuid.UUID,
    sku: str,
    quantity: int,
    payload: dict[str, Any],
    trace_id: str | None,
    occurred_at: datetime,
) -> None:
    if await db.get(ProcessedEvent, event_id):
        return

    db.add(
        AuditEvent(
            event_id=event_id,
            event_type=event_type,
            order_id=order_id,
            sku=sku,
            quantity=quantity,
            payload=payload,
            trace_id=trace_id,
            occurred_at=occurred_at,
        )
    )
    db.add(ProcessedEvent(event_id=event_id, event_type=event_type))

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
