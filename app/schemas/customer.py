import uuid
from pydantic import BaseModel, EmailStr, Field

class CustomerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr

class CustomerUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    email: EmailStr | None = None

class CustomerResponse(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    model_config = {"from_attributes": True}