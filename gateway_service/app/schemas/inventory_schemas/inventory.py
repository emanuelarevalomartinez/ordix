import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime

SKU = Annotated[
    str,
    Field(
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z0-9\-_]+$",
        description="Product SKU",
    ),
]


class InventoryItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    sku: SKU
    available_quantity: int = Field(..., ge=0)


class InventoryItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    sku: str
    available_quantity: int
    reserved_quantity: int
    updated_at: datetime


class InventoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    sku: str
    available_quantity: int
    reserved_quantity: int
    updated_at: datetime