import asyncio
import json
import logging
from typing import Any

from aiokafka import AIOKafkaProducer
from opentelemetry import propagate, trace
from opentelemetry.trace import SpanKind

from app.core.config import settings

logger = logging.getLogger(__name__)


class KafkaProducer:

    def __init__(self) -> None:
        self._producer: AIOKafkaProducer | None = None
        self._connect_task: asyncio.Task[None] | None = None
        self._stopping = False

    @property
    def is_ready(self) -> bool:
        return self._producer is not None

    async def start(self) -> None:
        self._stopping = False
        self._connect_task = asyncio.create_task(self._connect_loop())

    async def _connect_loop(self) -> None:
        while not self._stopping:
            try:
                producer = AIOKafkaProducer(
                    bootstrap_servers=settings.kafka_bootstrap_servers,
                    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                    key_serializer=lambda k: k.encode("utf-8") if k else None,
                    acks="all",
                    enable_idempotence=True,
                )
                await producer.start()
                self._producer = producer
                logger.info(
                    "Kafka producer started (bootstrap=%s)",
                    settings.kafka_bootstrap_servers,
                )
                return
            except Exception:
                logger.exception(
                    "Kafka producer failed to connect, retrying in 5s"
                )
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

        if self._producer is not None:
            await self._producer.stop()
            self._producer = None
            logger.info("Kafka producer stopped")

    async def send(
        self,
        topic: str,
        value: dict[str, Any],
        key: str | None = None,
    ) -> None:
        if self._producer is None:
            raise RuntimeError("Kafka producer not started")

        tracer = trace.get_tracer(__name__)
        with tracer.start_as_current_span(
            f"publish {topic}",
            kind=SpanKind.PRODUCER,
            attributes={
                "messaging.system": "kafka",
                "messaging.destination.name": topic,
                "messaging.message.key": key or "",
            },
        ):
            carrier: dict[str, str] = {}
            propagate.inject(carrier)

            kafka_headers = [
                (k, v.encode("utf-8") if isinstance(v, str) else v)
                for k, v in carrier.items()
            ]

            await self._producer.send_and_wait(
                topic,
                value=value,
                key=key,
                headers=kafka_headers,
            )
        logger.info("Event published topic=%s key=%s", topic, key)


kafka_producer = KafkaProducer()