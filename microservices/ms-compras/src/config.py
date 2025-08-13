from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Configuración básica de la aplicación
    app_name: str = "MS-Compras"
    version: str = "1.0.0"
    debug: bool = False
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = 8003
    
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
    
    # URLs de servicios externos
    auth_service_url: str = "http://localhost:8000"
    eventos_service_url: str = "http://localhost:8001"
    localidades_service_url: str = "http://localhost:8002"
    notificaciones_service_url: str = "http://localhost:8004"
    
    # Configuración de pagos
    stripe_secret_key: str = "sk_test_..."
    stripe_publishable_key: str = "pk_test_..."
    paypal_client_id: str = "client_id_..."
    paypal_client_secret: str = "client_secret_..."
    paypal_mode: str = "sandbox"  # sandbox o live
    
    # Configuración de transacciones
    max_carrito_items: int = 10
    max_carrito_tiempo: int = 1800  # 30 minutos
    max_intentos_pago: int = 3
    tiempo_confirmacion_pago: int = 300  # 5 minutos
    
    # Configuración de WebSockets
    websocket_ping_interval: int = 30
    websocket_ping_timeout: int = 10
    
    # Configuración de seguridad
    jwt_secret_key: str = "your-secret-key"
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 30
    
    # Configuración de rate limiting
    rate_limit_requests: int = 100
    rate_limit_window: int = 60  # segundos
    
    # Configuración de logging
    log_level: str = "INFO"
    log_format: str = "json"
    
    # Configuración de métricas
    metrics_enabled: bool = True
    metrics_port: int = 9090
    
    # Configuración de notificaciones
    email_enabled: bool = False
    sms_enabled: bool = False
    telegram_enabled: bool = True
    
    # Configuración de moneda
    moneda_default: str = "USD"
    monedas_soportadas: list = ["USD", "EUR", "PEN", "COP", "MXN"]
    
    # Configuración de impuestos
    iva_porcentaje: float = 12.0
    iva_habilitado: bool = True
    
    # Configuración de descuentos
    max_descuento_porcentaje: float = 50.0
    descuentos_habilitados: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Instancia global de configuración
settings = Settings()
