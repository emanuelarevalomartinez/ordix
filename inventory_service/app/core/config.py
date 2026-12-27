from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    
    database_url: str
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_topic_order_created: str = "order.created"
    kafka_topic_inventory_deducted: str = "inventory.deducted"
    kafka_topic_inventory_failed: str = "inventory.failed"
    kafka_group_id: str = "inventory-service"


settings = Settings()
