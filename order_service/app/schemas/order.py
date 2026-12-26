import uuid
from datetime import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from app.enums.order_status import OrderStatus

SKU = Annotated[
    str,
    Field(
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z0-9\-_]+$",
        description="Product SKU (alphanumeric, hyphens and underscores)",
    ),
]

CustomerId = Annotated[
    str,
    Field(
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z0-9\-_]+$",
        description="Customer ID (logical reference)",
    ),
]


class OrderCreate(BaseModel):
    """Payload for POST /orders."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    customer_id: CustomerId
    sku: SKU
    quantity: int = Field(
        ...,
        gt=0,
        le=10_000,
        description="Requested quantity (positive integer)",
    )

    @field_validator("sku", "customer_id", mode="after")
    @classmethod
    def _not_empty_after_strip(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("must not be empty or contain only whitespace")
        return v


class OrderUpdateStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: OrderStatus
    
class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    customer_id: str
    sku: str
    quantity: int
    status: OrderStatus
    created_at: datetime
    updated_at: datetime


class OrderRead(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: uuid.UUID
    customer_id: str
    sku: str
    quantity: int
    status: OrderStatus
    created_at: datetime
    updated_at: datetime


class OrderListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    items: list[OrderRead]
    total: int
    limit: int
    offset: int
