from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )
    
    app_name: str = "WebSocket Notification Server"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1
    
    shutdown_timeout_minutes: int = 30
    shutdown_check_interval_seconds: int = 5
    notification_interval_seconds: int = 10
    
    redis_url: str | None = None
    redis_port: int = 6379


@lru_cache
def get_settings() -> Settings:
    return Settings()

