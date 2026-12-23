from pydantic import BaseModel, Field

class OrderCreate(BaseModel):
    customer_id: int
    product: str = Field(..., min_length=1, max_length=200)
    amount: float = Field(..., gt=0)

class OrderResponse(BaseModel):
    id: int
    customer_id: int
    product: str
    amount: float
    model_config = {"from_attributes": True}