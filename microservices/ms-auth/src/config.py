"""
Configuración del microservicio de autenticación.
"""

import os
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configuraciones del microservicio."""
    
    # Configuración básica
    app_name: str = "MS-Auth"
    version: str = "0.1.0"
    debug: bool = Field(default=False, env="DEBUG")
    environment: str = Field(default="development", env="ENVIRONMENT")
    
    # Configuración del servidor
    host: str = Field(default="0.0.0.0", env="HOST")
    port: int = Field(default=8000, env="SERVICE_PORT")
    
    # Configuración de la base de datos
    database_url: str = Field(..., env="DATABASE_URL")
    database_pool_size: int = Field(default=20, env="DATABASE_POOL_SIZE")
    database_max_overflow: int = Field(default=30, env="DATABASE_MAX_OVERFLOW")
    
    # Configuración de Redis
    redis_url: str = Field(..., env="REDIS_URL")
    redis_db: int = Field(default=0, env="REDIS_DB")
    redis_password: Optional[str] = Field(default=None, env="REDIS_PASSWORD")
    
    # Configuración de RabbitMQ
    rabbitmq_url: str = Field(..., env="RABBITMQ_URL")
    rabbitmq_queue_prefix: str = Field(default="auth", env="RABBITMQ_QUEUE_PREFIX")
    
    # Configuración de Consul
    consul_host: str = Field(..., env="CONSUL_HOST")
    consul_port: int = Field(default=8500, env="CONSUL_PORT")
    service_name: str = Field(..., env="SERVICE_NAME")
    service_id: str = Field(default="ms-auth-1", env="SERVICE_ID")
    
    # Configuración de JWT
    jwt_secret_key: str = Field(..., env="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", env="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(default=30, env="JWT_ACCESS_TOKEN_EXPIRE_MINUTES")
    jwt_refresh_token_expire_days: int = Field(default=7, env="JWT_REFRESH_TOKEN_EXPIRE_DAYS")
    
    # Configuración de seguridad
    bcrypt_rounds: int = Field(default=12, env="BCRYPT_ROUNDS")
    password_min_length: int = Field(default=8, env="PASSWORD_MIN_LENGTH")
    max_login_attempts: int = Field(default=5, env="MAX_LOGIN_ATTEMPTS")
    lockout_duration_minutes: int = Field(default=15, env="LOCKOUT_DURATION_MINUTES")
    
    # Configuración de verificación
    email_verification_required: bool = Field(default=True, env="EMAIL_VERIFICATION_REQUIRED")
    phone_verification_required: bool = Field(default=False, env="PHONE_VERIFICATION_REQUIRED")
    verification_code_expire_minutes: int = Field(default=15, env="VERIFICATION_CODE_EXPIRE_MINUTES")
    
    # Configuración de sesiones
    session_timeout_minutes: int = Field(default=60, env="SESSION_TIMEOUT_MINUTES")
    max_concurrent_sessions: int = Field(default=5, env="MAX_CONCURRENT_SESSIONS")
    
    # Configuración de logs
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_format: str = Field(default="json", env="LOG_FORMAT")
    
    # Configuración de rate limiting
    rate_limit_requests: int = Field(default=100, env="RATE_LIMIT_REQUESTS")
    rate_limit_window_seconds: int = Field(default=60, env="RATE_LIMIT_WINDOW_SECONDS")
    
    # Configuración de CORS
    cors_origins: list[str] = Field(default=["*"], env="CORS_ORIGINS")
    cors_allow_credentials: bool = Field(default=True, env="CORS_ALLOW_CREDENTIALS")
    
    # Configuración de health check
    health_check_interval: int = Field(default=30, env="HEALTH_CHECK_INTERVAL")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Instancia global de configuración
settings = Settings()

# Configuraciones adicionales derivadas
def get_database_config() -> dict:
    """Obtiene la configuración de la base de datos."""
    return {
        "url": settings.database_url,
        "pool_size": settings.database_pool_size,
        "max_overflow": settings.database_max_overflow,
        "echo": settings.debug,
        "echo_pool": settings.debug,
    }


def get_redis_config() -> dict:
    """Obtiene la configuración de Redis."""
    return {
        "url": settings.redis_url,
        "db": settings.redis_db,
        "password": settings.redis_password,
        "decode_responses": True,
    }


def get_rabbitmq_config() -> dict:
    """Obtiene la configuración de RabbitMQ."""
    return {
        "url": settings.rabbitmq_url,
        "queue_prefix": settings.rabbitmq_queue_prefix,
    }


def get_consul_config() -> dict:
    """Obtiene la configuración de Consul."""
    return {
        "host": settings.consul_host,
        "port": settings.consul_port,
        "service_name": settings.service_name,
        "service_id": settings.service_id,
    }


def get_jwt_config() -> dict:
    """Obtiene la configuración de JWT."""
    return {
        "secret_key": settings.jwt_secret_key,
        "algorithm": settings.jwt_algorithm,
        "access_token_expire_minutes": settings.jwt_access_token_expire_minutes,
        "refresh_token_expire_days": settings.jwt_refresh_token_expire_days,
    }


def get_security_config() -> dict:
    """Obtiene la configuración de seguridad."""
    return {
        "bcrypt_rounds": settings.bcrypt_rounds,
        "password_min_length": settings.password_min_length,
        "max_login_attempts": settings.max_login_attempts,
        "lockout_duration_minutes": settings.lockout_duration_minutes,
    }


def get_verification_config() -> dict:
    """Obtiene la configuración de verificación."""
    return {
        "email_required": settings.email_verification_required,
        "phone_required": settings.phone_verification_required,
        "code_expire_minutes": settings.verification_code_expire_minutes,
    }


def get_session_config() -> dict:
    """Obtiene la configuración de sesiones."""
    return {
        "timeout_minutes": settings.session_timeout_minutes,
        "max_concurrent": settings.max_concurrent_sessions,
    }


def get_rate_limit_config() -> dict:
    """Obtiene la configuración de rate limiting."""
    return {
        "requests": settings.rate_limit_requests,
        "window_seconds": settings.rate_limit_window_seconds,
    }


def get_cors_config() -> dict:
    """Obtiene la configuración de CORS."""
    return {
        "origins": settings.cors_origins,
        "allow_credentials": settings.cors_allow_credentials,
    }
