import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from app.api.routes.router import api_router
from app.core.exception_handlers import register_exception_handlers
from app.kafka.producer import kafka_producer
from app.kafka.consumer import kafka_consumer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

provider = TracerProvider()
provider.add_span_processor(
    BatchSpanProcessor(
        OTLPSpanExporter(
            endpoint=settings.otlp_endpoint,
            insecure=True,
        )
    )
)
trace.set_tracer_provider(provider)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("inventory-service started")

    # Startup
    await kafka_producer.start()
    await kafka_consumer.start()

    yield

    await kafka_consumer.stop()
    await kafka_producer.stop()

    logger.info("inventory-service stopped")


def create_app() -> FastAPI:
    app = FastAPI(
        title="inventory-service",
        version="1.0.0",
        lifespan=lifespan,
    )

    register_exception_handlers(app)
    app.include_router(api_router)

    return app


app = create_app()
FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)