"""
Configuration settings for the sync microservice
"""
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings"""
    
    # Service Configuration
    service_name: str = Field(default="ms-sync", env="SERVICE_NAME")
    service_port: int = Field(default=8000, env="SERVICE_PORT")
    environment: str = Field(default="development", env="ENVIRONMENT")
    debug: bool = Field(default=False, env="DEBUG")
    
    # Database
    database_url: str = Field(..., env="DATABASE_URL")
    
    # Redis
    redis_url: str = Field(..., env="REDIS_URL")
    
    # RabbitMQ
    rabbitmq_url: str = Field(..., env="RABBITMQ_URL")
    
    # Service Discovery
    consul_host: str = Field(default="localhost", env="CONSUL_HOST")
    consul_port: int = Field(default=8500, env="CONSUL_PORT")
    
    # Sync Configuration
    sync_interval_minutes: int = Field(default=5, env="SYNC_INTERVAL_MINUTES")
    batch_size: int = Field(default=100, env="BATCH_SIZE")
    max_retries: int = Field(default=3, env="MAX_RETRIES")
    retry_delay_seconds: int = Field(default=60, env="RETRY_DELAY_SECONDS")
    
    # External Services
    auth_service_url: str = Field(..., env="AUTH_SERVICE_URL")
    eventos_service_url: str = Field(..., env="EVENTOS_SERVICE_URL")
    localidades_service_url: str = Field(..., env="LOCALIDADES_SERVICE_URL")
    compras_service_url: str = Field(..., env="COMPRAS_SERVICE_URL")
    notificaciones_service_url: str = Field(..., env="NOTIFICACIONES_SERVICE_URL")
    
    # Sync Jobs
    enable_event_sync: bool = Field(default=True, env="ENABLE_EVENT_SYNC")
    enable_location_sync: bool = Field(default=True, env="ENABLE_LOCATION_SYNC")
    enable_purchase_sync: bool = Field(default=True, env="ENABLE_PURCHASE_SYNC")
    enable_user_sync: bool = Field(default=True, env="ENABLE_USER_SYNC")
    
    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    # Monitoring
    metrics_enabled: bool = Field(default=True, env="METRICS_ENABLED")
    prometheus_port: int = Field(default=9090, env="PROMETHEUS_PORT")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
