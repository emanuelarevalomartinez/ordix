import uuid
from pydantic import BaseModel, Field


class OrderCreate(BaseModel):
    customer_id: uuid.UUID
    product: str = Field(..., min_length=1, max_length=200)
    amount: float = Field(..., gt=0)


class OrderResponse(BaseModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    product: str
    amount: float
    model_config = {"from_attributes": True}
