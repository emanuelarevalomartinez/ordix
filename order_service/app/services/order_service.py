import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone

from app.core.config import settings
from app.enums.order_status import OrderStatus
from app.core.exceptions import NotFoundError
from app.models.order import Order
from app.schemas.order import OrderCreate
from app.schemas.events import OrderCreatedEvent
from app.kafka.producer import kafka_producer

logger = logging.getLogger(__name__)


async def create_order(db: AsyncSession, data: OrderCreate) -> Order:
    
    order = Order(
        customer_id=data.customer_id,
        sku=data.sku,
        quantity=data.quantity,
        status=OrderStatus.PENDING,
    )
    
    db.add(order)
    await db.commit()
    await db.refresh(order)
    
    logger.info("Order created id=%s sku=%s qty=%s", order.id, order.sku, order.quantity)
    
    event = OrderCreatedEvent(
        occurred_at=datetime.now(timezone.utc),
        order_id=order.id,
        customer_id=order.customer_id,
        sku=order.sku,
        quantity=order.quantity,
        status=order.status,
    )
    
    await kafka_producer.send(
        topic=settings.kafka_topic_order_created,
        value=event.model_dump(mode="json"),
        key=str(order.id),
    )
    
    return order


async def get_order_by_id(db: AsyncSession, order_id: uuid.UUID) -> Order:
    order = await db.get(Order, order_id)
    if order is None:
        raise NotFoundError(f"Order {order_id} not found")
    return order