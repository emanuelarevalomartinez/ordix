import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, func, Enum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.enums.order_event_type import OrderEventType


class OrderEventOutbox(Base):
    __tablename__ = "order_events_outbox"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    aggregate_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    event_type: Mapped[OrderEventType] = mapped_column(
        Enum(
            OrderEventType,
            name="order_event_type",
            native_enum=False,
            values_callable=lambda e: [m.value for m in e],
            length=50,
        ),
        nullable=False,
        index=True,
    )

    payload: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
    )

    trace_context: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    published: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    __table_args__ = (
        Index("ix_outbox_pending", "published", "created_at"),
    )

    def __repr__(self) -> str:
        return (
            f"<OrderEventOutbox id={self.id} "
            f"type={self.event_type} published={self.published}>"
        )