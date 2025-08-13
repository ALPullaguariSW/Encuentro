"""
Configuración del microservicio de eventos.
"""

import os
from typing import List, Optional

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Configuraciones del microservicio de eventos."""

    # Configuración básica
    app_name: str = "MS-Eventos"
    version: str = "0.1.0"
    debug: bool = Field(default=False, env="DEBUG")
    environment: str = Field(default="development", env="ENVIRONMENT")

    # Configuración del servidor
    host: str = Field(default="0.0.0.0", env="HOST")
    port: int = Field(default=8001, env="SERVICE_PORT")

    # Configuración de la base de datos
    database_url: str = Field(..., env="DATABASE_URL")
    database_pool_size: int = Field(default=20, env="DATABASE_POOL_SIZE")
    database_max_overflow: int = Field(default=30, env="DATABASE_MAX_OVERFLOW")

    # Configuración de Redis
    redis_url: str = Field(default="redis://localhost:6379", env="REDIS_URL")
    redis_db: int = Field(default=0, env="REDIS_DB")
    redis_password: Optional[str] = Field(default=None, env="REDIS_PASSWORD")

    # Configuración de RabbitMQ
    rabbitmq_url: str = Field(default="amqp://guest:guest@localhost:5672/", env="RABBITMQ_URL")
    rabbitmq_exchange: str = Field(default="encuentro", env="RABBITMQ_EXCHANGE")

    # Configuración de Consul
    consul_host: str = Field(default="localhost", env="CONSUL_HOST")
    consul_port: int = Field(default=8500, env="CONSUL_PORT")
    consul_token: Optional[str] = Field(default=None, env="CONSUL_TOKEN")

    # Configuración de autenticación
    auth_service_url: str = Field(default="http://ms-auth:8000", env="AUTH_SERVICE_URL")
    auth_service_timeout: int = Field(default=30, env="AUTH_SERVICE_TIMEOUT")

    # Configuración de archivos
    upload_dir: str = Field(default="/app/uploads", env="UPLOAD_DIR")
    max_file_size: int = Field(default=10 * 1024 * 1024, env="MAX_FILE_SIZE")  # 10MB
    allowed_image_types: List[str] = Field(
        default=["image/jpeg", "image/png", "image/webp"], env="ALLOWED_IMAGE_TYPES"
    )
    allowed_document_types: List[str] = Field(
        default=["application/pdf", "application/msword", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"],
        env="ALLOWED_DOCUMENT_TYPES"
    )

    # Configuración de eventos
    max_events_per_organizer: int = Field(default=100, env="MAX_EVENTS_PER_ORGANIZER")
    max_categories_per_event: int = Field(default=5, env="MAX_CATEGORIES_PER_EVENT")
    max_images_per_event: int = Field(default=10, env="MAX_IMAGES_PER_EVENT")
    max_documents_per_event: int = Field(default=5, env="MAX_DOCUMENTS_PER_EVENT")

    # Configuración de búsqueda
    search_cache_ttl: int = Field(default=300, env="SEARCH_CACHE_TTL")  # 5 minutos
    max_search_results: int = Field(default=100, env="MAX_SEARCH_RESULTS")
    search_suggestions_limit: int = Field(default=10, env="SEARCH_SUGGESTIONS_LIMIT")

    # Configuración de WebSockets
    websocket_ping_interval: int = Field(default=20, env="WEBSOCKET_PING_INTERVAL")
    websocket_ping_timeout: int = Field(default=20, env="WEBSOCKET_PING_TIMEOUT")
    max_websocket_connections: int = Field(default=1000, env="MAX_WEBSOCKET_CONNECTIONS")

    # Configuración de notificaciones
    notification_service_url: str = Field(default="http://ms-notificaciones:8004", env="NOTIFICATION_SERVICE_URL")
    enable_real_time_updates: bool = Field(default=True, env="ENABLE_REAL_TIME_UPDATES")

    # Configuración de localidades
    locality_service_url: str = Field(default="http://ms-localidades:8002", env="LOCALITY_SERVICE_URL")
    locality_service_timeout: int = Field(default=30, env="LOCALITY_SERVICE_TIMEOUT")

    # Configuración de compras
    purchase_service_url: str = Field(default="http://ms-compras:8003", env="PURCHASE_SERVICE_URL")
    purchase_service_timeout: int = Field(default=30, env="PURCHASE_SERVICE_TIMEOUT")

    # Configuración de sincronización
    sync_service_url: str = Field(default="http://ms-sync:8005", env="SYNC_SERVICE_URL")
    sync_interval: int = Field(default=300, env="SYNC_INTERVAL")  # 5 minutos

    # Configuración de logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_format: str = Field(default="json", env="LOG_FORMAT")
    log_file: Optional[str] = Field(default=None, env="LOG_FILE")

    # Configuración de métricas
    enable_metrics: bool = Field(default=True, env="ENABLE_METRICS")
    metrics_port: int = Field(default=9090, env="METRICS_PORT")

    # Configuración de rate limiting
    rate_limit_requests: int = Field(default=100, env="RATE_LIMIT_REQUESTS")
    rate_limit_window: int = Field(default=3600, env="RATE_LIMIT_WINDOW")  # 1 hora

    # Configuración de CORS
    cors_origins: List[str] = Field(
        default=["*"], env="CORS_ORIGINS"
    )
    cors_allow_credentials: bool = Field(default=True, env="CORS_ALLOW_CREDENTIALS")
    cors_allow_methods: List[str] = Field(
        default=["GET", "POST", "PUT", "DELETE", "OPTIONS"], env="CORS_ALLOW_METHODS"
    )
    cors_allow_headers: List[str] = Field(
        default=["*"], env="CORS_ALLOW_HEADERS"
    )

    # Configuración de seguridad
    enable_https: bool = Field(default=False, env="ENABLE_HTTPS")
    ssl_certfile: Optional[str] = Field(default=None, env="SSL_CERTFILE")
    ssl_keyfile: Optional[str] = Field(default=None, env="SSL_KEYFILE")

    # Configuración de desarrollo
    reload: bool = Field(default=False, env="RELOAD")
    workers: int = Field(default=1, env="WORKERS")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Instancia global de configuración
settings = Settings()

# Configuración de directorios
UPLOAD_DIR = settings.upload_dir
EVENT_IMAGES_DIR = os.path.join(UPLOAD_DIR, "events", "images")
EVENT_DOCUMENTS_DIR = os.path.join(UPLOAD_DIR, "events", "documents")
TEMP_DIR = os.path.join(UPLOAD_DIR, "temp")

# Crear directorios si no existen
os.makedirs(EVENT_IMAGES_DIR, exist_ok=True)
os.makedirs(EVENT_DOCUMENTS_DIR, exist_ok=True)
os.makedirs(TEMP_DIR, exist_ok=True)
