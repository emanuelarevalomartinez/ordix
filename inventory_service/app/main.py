import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.telemetry import configure_telemetry
from app.grpc.server import start_grpc_server, stop_grpc_server
from app.kafka.producer import kafka_producer
from app.kafka.consumer import kafka_consumer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("inventory-service started")

    # Startup
    await kafka_producer.start()
    await kafka_consumer.start()
    grpc_server = await start_grpc_server()

    yield

    await stop_grpc_server(grpc_server)
    await kafka_consumer.stop()
    await kafka_producer.stop()

    logger.info("inventory-service stopped")


def create_app() -> FastAPI:
    app = FastAPI(
        title="inventory-service",
        version="1.0.0",
        lifespan=lifespan,
    )

    configure_telemetry(app)

    return app


app = create_app()
