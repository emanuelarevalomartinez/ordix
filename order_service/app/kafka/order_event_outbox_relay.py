import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select

from opentelemetry import context, propagate

from app.core.config import settings
from app.core.database import async_session
from app.kafka.producer import kafka_producer
from app.models.order_event_outbox import OrderEventOutbox

logger = logging.getLogger(__name__)


async def order_event_outbox_relay_loop() -> None:
    while True:
        try:
            async with async_session() as db:
                result = await db.execute(
                    select(OrderEventOutbox)
                    .where(OrderEventOutbox.published.is_(False))
                    .order_by(OrderEventOutbox.created_at)
                    .limit(settings.outbox_relay_batch_size)
                    .with_for_update(skip_locked=True)
                )
                rows = result.scalars().all()

                for row in rows:
                    trace_ctx = propagate.extract(row.trace_context or {})
                    token = context.attach(trace_ctx)
                    try:
                        await kafka_producer.send(
                            topic=settings.kafka_topic_order_created,
                            value=row.payload,
                            key=str(row.aggregate_id),
                        )
                    finally:
                        context.detach(token)
                    row.published = True
                    row.published_at = datetime.now(timezone.utc)

                await db.commit()

                if rows:
                    logger.info("Outbox relay published %d events", len(rows))

        except asyncio.CancelledError:
            logger.info("Outbox relay loop cancelled")
            raise
        except Exception:
            logger.exception("Outbox relay error, retrying in 1s")

        await asyncio.sleep(settings.outbox_relay_interval_seconds)