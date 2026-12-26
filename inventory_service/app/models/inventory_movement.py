import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, func, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.enums.movement_reason import MovementReason
from app.models.base import Base


class InventoryMovement(Base):
    __tablename__ = "inventory_movements"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    sku: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("inventory_items.sku", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
    )

    delta: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    reason: Mapped[MovementReason] = mapped_column(
    Enum(
        MovementReason,
        name="movement_reason_enum",
        values_callable=lambda e: [m.value for m in e],
    ),
    nullable=False,
)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )

    __table_args__ = (
        Index("ix_inventory_movements_order_created", "order_id", "created_at"),
    )

    def __repr__(self) -> str:
        return (
            f"<InventoryMovement sku={self.sku} order={self.order_id} "
            f"delta={self.delta} reason={self.reason}>"
        )
