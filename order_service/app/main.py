import logging
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.telemetry import configure_telemetry
from app.grpc.server import start_grpc_server, stop_grpc_server
from app.kafka.producer import kafka_producer
from app.kafka.order_event_outbox_relay import order_event_outbox_relay_loop

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await kafka_producer.start()
    grpc_server = await start_grpc_server()
    logger.info("order-service started")

    relay_task = asyncio.create_task(order_event_outbox_relay_loop())
    logger.info("Outbox relay started")

    yield

    relay_task.cancel()
    try:
        await relay_task
    except asyncio.CancelledError:
        pass
    logger.info("Outbox relay stopped")

    # Shutdown
    await stop_grpc_server(grpc_server)
    await kafka_producer.stop()
    logger.info("order-service stopped")


def create_app() -> FastAPI:
    app = FastAPI(
        title="order-service",
        version="1.0.0",
        lifespan=lifespan,
    )

    configure_telemetry(app)

    return app


app = create_app()
