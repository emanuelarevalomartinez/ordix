import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes.router import api_router
from app.core.config import settings
from app.core.exception_handlers import register_exception_handlers
from app.core.telemetry import configure_telemetry
from app.graphql.router import graphql_router
from app.grpc.clients import grpc_clients

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await grpc_clients.start()
    logger.info("gateway-service started")

    yield

    await grpc_clients.stop()
    logger.info("gateway-service stopped")


def create_app() -> FastAPI:
    app = FastAPI(
        title="gateway-service",
        version="1.0.0",
        lifespan=lifespan,
    )

    register_exception_handlers(app)
    app.include_router(api_router)
    app.include_router(graphql_router, prefix=settings.graphql_path)
    configure_telemetry(app)

    return app


app = create_app()
