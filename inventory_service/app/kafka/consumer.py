import json
import logging
import asyncio
from typing import Any

from aiokafka import AIOKafkaConsumer

from app.core.config import settings
from app.core.database import async_session
from app.schemas.events import OrderCreatedEvent
from app.services import inventory_service
from app.kafka.producer import kafka_producer
from app.schemas.events import InventoryDeductedEvent
from datetime import datetime, timezone
from app.schemas.events import InventoryFailedEvent
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class KafkaConsumer:

    def __init__(self) -> None:
        self._consumer: AIOKafkaConsumer | None = None
        self._task: "asyncio.Task[None] | None" = None

    async def start(self) -> None:

        self._consumer = AIOKafkaConsumer(
            settings.kafka_topic_order_created,
            bootstrap_servers=settings.kafka_bootstrap_servers,
            group_id=settings.kafka_group_id,
            auto_offset_reset="earliest",
            enable_auto_commit=False,
            value_deserializer=lambda v: json.loads(v.decode("utf-8")),
            key_deserializer=lambda k: k.decode("utf-8") if k else None,
        )
        await self._consumer.start()
        self._task = asyncio.create_task(self._consume_loop())
        logger.info(
            "Kafka consumer started (topic=%s group=%s)",
            settings.kafka_topic_order_created,
            settings.kafka_group_id,
        )

    async def stop(self) -> None:

        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

        if self._consumer is not None:
            await self._consumer.stop()
            self._consumer = None
            logger.info("Kafka consumer stopped")

    async def _consume_loop(self) -> None:

        assert self._consumer is not None
        try:
            async for msg in self._consumer:
                try:
                    await self._handle_message(msg.value)
                except Exception:
                    logger.exception(
                        "Error handling message topic=%s partition=%s offset=%s",
                        msg.topic,
                        msg.partition,
                        msg.offset,
                    )
                    continue

                await self._consumer.commit()
        except asyncio.CancelledError:
            logger.info("Consumer loop cancelled")
            raise

    async def _handle_message(self, payload: dict[str, Any]) -> None:
        event = OrderCreatedEvent.model_validate(payload)

        async with async_session() as db:
            deducted, remaining_or_available, already_processed = await inventory_service.deduct_stock(
                db,
                event_id=event.event_id,
                event_type=event.event_type,
                order_id=event.order_id,
                sku=event.sku,
                quantity=event.quantity,
            )
            
        if already_processed:
            logger.info("Event already processed event_id=%s, skipping publish", event.event_id)
            return

        if deducted:

            result_event = InventoryDeductedEvent(
                occurred_at=datetime.now(timezone.utc),
                order_id=event.order_id,
                sku=event.sku,
                quantity=event.quantity,
                remaining_stock=remaining_or_available,
            )
            await kafka_producer.send(
                topic=settings.kafka_topic_inventory_deducted,
                value=result_event.model_dump(mode="json"),
                key=str(event.order_id),
            )
        else:

            result_event = InventoryFailedEvent(
                occurred_at=datetime.now(timezone.utc),
                order_id=event.order_id,
                sku=event.sku,
                requested_quantity=event.quantity,
                available_stock=remaining_or_available,
            )
            await kafka_producer.send(
                topic=settings.kafka_topic_inventory_failed,
                value=result_event.model_dump(mode="json"),
                key=str(event.order_id),
            )


kafka_consumer = KafkaConsumer()