from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Configuración del servicio
    service_name: str = "API Gateway"
    service_port: int = 8000
    environment: str = "development"
    debug: bool = True
    log_level: str = "INFO"
    
    # Configuración de Consul
    consul_host: str = "consul"
    consul_port: int = 8500
    
    # Configuración de Redis
    redis_url: str = "redis://redis:6379"
    
    # Configuración de servicios
    auth_service_url: str = "http://ms-auth:8000"
    eventos_service_url: str = "http://ms-eventos:8000"
    localidades_service_url: str = "http://ms-localidades:8000"
    compras_service_url: str = "http://ms-compras:8000"
    notificaciones_service_url: str = "http://ms-notificaciones:8000"
    sync_service_url: str = "http://ms-sync:8000"
    
    # Configuración de rate limiting
    rate_limit_per_minute: int = 100
    rate_limit_per_hour: int = 1000
    
    # Configuración de timeout
    request_timeout: int = 30
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()
