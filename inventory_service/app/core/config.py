from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    
    # Database
    database_url: str
    
    # Kafka
    kafka_bootstrap_servers: str
    kafka_topic_order_created: str
    kafka_topic_inventory_deducted: str
    kafka_topic_inventory_failed: str
    kafka_group_id: str
    
    # OpenTelemetry
    otlp_endpoint: str
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
