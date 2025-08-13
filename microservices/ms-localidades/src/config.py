"""
Configuración del microservicio de localidades.
"""

from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configuraciones del microservicio."""
    
    # Configuración básica
    app_name: str = "MS-Localidades"
    version: str = "1.0.0"
    debug: bool = False
    environment: str = "development"
    
    # Configuración del servidor
    host: str = "0.0.0.0"
    port: int = 8002
    
    # Configuración de la base de datos
    database_url: str = "postgresql+asyncpg://encuentro_user:encuentro_password@localhost:5432/encuentro_db"
    database_pool_size: int = 20
    database_max_overflow: int = 30
    
    # Configuración de Redis
    redis_url: str = "redis://localhost:6379/0"
    redis_password: Optional[str] = None
    redis_db: int = 0
    
    # Configuración de RabbitMQ
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    rabbitmq_exchange: str = "encuentro"
    
    # Configuración de Consul
    consul_host: str = "localhost"
    consul_port: int = 8500
    consul_service_name: str = "ms-localidades"
    consul_service_id: str = "ms-localidades-1"
    
    # Configuración de servicios externos
    auth_service_url: str = "http://localhost:8000"
    eventos_service_url: str = "http://localhost:8001"
    compras_service_url: str = "http://localhost:8003"
    notificaciones_service_url: str = "http://localhost:8004"
    
    # Configuración de localidades
    max_reserva_tiempo: int = 300  # 5 minutos en segundos
    max_asientos_por_reserva: int = 10
    cleanup_interval: int = 60  # 1 minuto en segundos
    
    # Configuración de WebSockets
    websocket_ping_interval: int = 30
    websocket_ping_timeout: int = 10
    
    # Configuración de seguridad
    jwt_secret_key: str = "your-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 30
    
    # Configuración de rate limiting
    rate_limit_requests: int = 100
    rate_limit_window: int = 60
    
    # Configuración de logging
    log_level: str = "INFO"
    log_format: str = "json"
    
    # Configuración de métricas
    metrics_enabled: bool = True
    metrics_port: int = 9090
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Instancia global de configuración
settings = Settings()
