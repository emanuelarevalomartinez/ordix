import asyncio
import json
import logging
from typing import Any

from aiokafka import AIOKafkaConsumer
from opentelemetry import propagate, trace
from opentelemetry.trace import SpanKind, Status, StatusCode

from app.core.config import settings
from app.core.database import async_session
from app.schemas.events import (
    InventoryDeductedEvent,
    InventoryFailedEvent,
    OrderCreatedEvent,
)
from app.services import audit_service

logger = logging.getLogger(__name__)


def extract_context_from_headers(msg_headers):
    carrier = {}
    for key, value in msg_headers or []:
        if isinstance(value, bytes):
            carrier[key] = value.decode("utf-8")
        else:
            carrier[key] = value
    return propagate.extract(carrier)


EVENT_SCHEMAS = {
    "order.created": OrderCreatedEvent,
    "inventory.deducted": InventoryDeductedEvent,
    "inventory.failed": InventoryFailedEvent,
}


class KafkaConsumer:

    def __init__(self) -> None:
        self._consumer: AIOKafkaConsumer | None = None
        self._consume_task: asyncio.Task[None] | None = None
        self._connect_task: asyncio.Task[None] | None = None
        self._stopping = False

    @property
    def is_ready(self) -> bool:
        return self._consumer is not None

    async def start(self) -> None:
        self._stopping = False
        self._connect_task = asyncio.create_task(self._connect_loop())

    async def _connect_loop(self) -> None:
        while not self._stopping:
            try:
                consumer = AIOKafkaConsumer(
                    settings.kafka_topic_order_created,
                    settings.kafka_topic_inventory_deducted,
                    settings.kafka_topic_inventory_failed,
                    bootstrap_servers=settings.kafka_bootstrap_servers,
                    group_id=settings.kafka_group_id,
                    auto_offset_reset="earliest",
                    enable_auto_commit=False,
                    value_deserializer=lambda v: json.loads(v.decode("utf-8")),
                    key_deserializer=lambda k: k.decode("utf-8") if k else None,
                )
                await consumer.start()
                self._consumer = consumer
                self._consume_task = asyncio.create_task(self._consume_loop())
                logger.info(
                    "Audit Kafka consumer started (topics=%s group=%s)",
                    [
                        settings.kafka_topic_order_created,
                        settings.kafka_topic_inventory_deducted,
                        settings.kafka_topic_inventory_failed,
                    ],
                    settings.kafka_group_id,
                )
                return
            except Exception:
                logger.exception("Kafka consumer failed to connect, retrying in 5s")
                await asyncio.sleep(5)

    async def stop(self) -> None:
        self._stopping = True

        if self._connect_task is not None:
            self._connect_task.cancel()
            try:
                await self._connect_task
            except asyncio.CancelledError:
                pass
            self._connect_task = None

        if self._consume_task is not None:
            self._consume_task.cancel()
            try:
                await self._consume_task
            except asyncio.CancelledError:
                pass
            self._consume_task = None

        if self._consumer is not None:
            await self._consumer.stop()
            self._consumer = None
            logger.info("Audit Kafka consumer stopped")

    async def _consume_loop(self) -> None:
        assert self._consumer is not None
        tracer = trace.get_tracer(__name__)
        try:
            async for msg in self._consumer:
                ctx = extract_context_from_headers(msg.headers)

                succeeded = False
                with tracer.start_as_current_span(
                    f"consume {msg.topic}",
                    context=ctx,
                    kind=SpanKind.CONSUMER,
                    attributes={
                        "messaging.system": "kafka",
                        "messaging.destination.name": msg.topic,
                        "messaging.kafka.partition": msg.partition,
                        "messaging.kafka.offset": msg.offset,
                    },
                ) as span:
                    try:
                        await self._handle_message(msg.topic, msg.value)
                        succeeded = True
                    except Exception as exc:
                        logger.exception(
                            "Error handling message topic=%s partition=%s offset=%s",
                            msg.topic,
                            msg.partition,
                            msg.offset,
                        )
                        span.record_exception(exc)
                        span.set_status(Status(StatusCode.ERROR, str(exc)))

                if succeeded:
                    await self._consumer.commit()
        except asyncio.CancelledError:
            logger.info("Consumer loop cancelled")
            raise

    async def _handle_message(self, topic: str, payload: dict[str, Any]) -> None:
        event_type = payload.get("event_type")
        schema = EVENT_SCHEMAS.get(event_type)
        if schema is None:
            logger.warning("Unknown event_type=%s, skipping", event_type)
            return

        event = schema.model_validate(payload)

        quantity = getattr(event, "quantity", None)
        if quantity is None:
            quantity = getattr(event, "requested_quantity", 0)

        span_ctx = trace.get_current_span().get_span_context()
        trace_id = format(span_ctx.trace_id, "032x") if span_ctx.is_valid else None

        async with async_session() as db:
            await audit_service.record_event(
                db,
                event_id=event.event_id,
                event_type=event.event_type,
                order_id=event.order_id,
                sku=event.sku,
                quantity=quantity,
                payload=payload,
                trace_id=trace_id,
                occurred_at=event.occurred_at,
            )


kafka_consumer = KafkaConsumer()