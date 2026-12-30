from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # Service
    host: str
    port: int

    # GraphQL
    graphql_host: str
    graphql_port: int
    graphql_path: str

    # gRPC upstream services
    order_service_grpc_host: str
    order_service_grpc_port: int
    inventory_service_grpc_host: str
    inventory_service_grpc_port: int
    audit_service_grpc_host: str
    audit_service_grpc_port: int

    # OpenTelemetry
    otlp_endpoint: str

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
