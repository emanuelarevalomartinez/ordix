import uuid
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field

EVENT_TYPE = Annotated[
    str,
    Field(
        min_length=1,
        max_length=50,
        pattern=r"^[a-z0-9._]+$",
        description="Event type, e.g. order.created, inventory.deducted",
    ),
]

SKU = Annotated[
    str,
    Field(
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z0-9\-_]+$",
        description="Product SKU",
    ),
]

TRACE_ID = Annotated[
    str,
    Field(
        min_length=1,
        max_length=32,
        pattern=r"^[a-f0-9]+$",
        description="OpenTelemetry trace id (hex)",
    ),
]


class AuditEventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    event_id: uuid.UUID
    event_type: EVENT_TYPE
    order_id: uuid.UUID
    sku: SKU
    quantity: int = Field(..., ge=0)
    payload: dict[str, Any]
    trace_id: TRACE_ID | None = None
    occurred_at: datetime


class AuditEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    event_id: uuid.UUID
    event_type: str
    order_id: uuid.UUID
    sku: str
    quantity: int
    payload: dict[str, Any]
    trace_id: str | None
    occurred_at: datetime
    recorded_at: datetime


class AuditEventFilter(BaseModel):

    model_config = ConfigDict(extra="forbid")

    order_id: uuid.UUID | None = None
    event_type: EVENT_TYPE | None = None
    sku: SKU | None = None
    from_: datetime | None = Field(default=None, alias="from")
    to: datetime | None = None