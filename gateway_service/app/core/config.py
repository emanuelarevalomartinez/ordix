from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    
    # OpenTelemetry
    otlp_endpoint: str
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
