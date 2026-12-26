import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.enums.inventory_event_type import InventoryEventType


class OrderCreatedEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: uuid.UUID
    event_type: str
    occurred_at: datetime

    order_id: uuid.UUID
    customer_id: str
    sku: str
    quantity: int = Field(gt=0)
    status: str


class InventoryDeductedEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    event_type: InventoryEventType = InventoryEventType.INVENTORY_DEDUCTED
    occurred_at: datetime

    order_id: uuid.UUID
    sku: str
    quantity: int
    remaining_stock: int


class InventoryFailedEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    event_type: InventoryEventType = InventoryEventType.INVENTORY_FAILED
    occurred_at: datetime

    order_id: uuid.UUID
    sku: str
    requested_quantity: int
    available_stock: int
    reason: str = Field(default="INSUFFICIENT_STOCK")
