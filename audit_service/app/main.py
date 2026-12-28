import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes.router import api_router
from app.graphql.router import graphql_router
from app.core.exception_handlers import register_exception_handlers
from app.core.telemetry import configure_telemetry
# from app.kafka.producer import kafka_producer
from app.kafka.consumer import kafka_consumer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("audit-service started")

    # Startup
    # await kafka_producer.start()
    await kafka_consumer.start()

    yield

    await kafka_consumer.stop()
    # await kafka_producer.stop()

    logger.info("audit-service stopped")


def create_app() -> FastAPI:
    app = FastAPI(
        title="audit-service",
        version="1.0.0",
        lifespan=lifespan,
    )

    register_exception_handlers(app)
    app.include_router(api_router)
    app.include_router(graphql_router, prefix="/graphql")
    configure_telemetry(app)

    return app


app = create_app()
