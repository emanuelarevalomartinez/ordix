from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # Service
    host: str
    port: int

    # gRPC
    grpc_host: str
    grpc_port: int

    # Kafka
    kafka_bootstrap_servers: str
    kafka_topic_order_created: str

    # Database
    database_url: str

    # OpenTelemetry
    otlp_endpoint: str

    # Outbox relay
    outbox_relay_interval_seconds: float
    outbox_relay_batch_size: int

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
