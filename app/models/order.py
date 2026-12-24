import uuid
from sqlalchemy import ForeignKey, String, Numeric, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base

class Order(Base):
    __tablename__ = "orders"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), 
        primary_key=True, 
        default=uuid.uuid4
    )
    
    customer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("customers.id"), 
        index=True
    )
    
    product: Mapped[str] = mapped_column(String(200), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)

    customer: Mapped["Customer"] = relationship(
        back_populates="orders"
    )