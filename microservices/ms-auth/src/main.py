"""
Aplicación principal del microservicio de autenticación.
"""

import asyncio
import time
from datetime import datetime
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import settings, get_cors_config
from .database import init_database, close_database_connections, health_check_database
from .schemas import (
    HealthCheckResponse,
    ErrorResponse,
    ValidationErrorResponse,
    MessageResponse,
)
from .api import auth, users, admin, health


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Maneja el ciclo de vida de la aplicación.
    
    Args:
        app: Aplicación FastAPI
    """
    # Startup
    print("🚀 Iniciando microservicio de autenticación...")
    
    try:
        # Inicializar base de datos
        await init_database()
        print("✅ Base de datos inicializada")
        
        # Inicializar otros servicios (Redis, RabbitMQ, Consul)
        # await init_redis()
        # await init_rabbitmq()
        # await init_consul()
        
        print("✅ Microservicio de autenticación iniciado exitosamente")
        
    except Exception as e:
        print(f"❌ Error iniciando microservicio: {e}")
        raise
    
    yield
    
    # Shutdown
    print("🔄 Cerrando microservicio de autenticación...")
    
    try:
        # Cerrar conexiones
        await close_database_connections()
        # await close_redis_connections()
        # await close_rabbitmq_connections()
        # await close_consul_connections()
        
        print("✅ Microservicio de autenticación cerrado exitosamente")
        
    except Exception as e:
        print(f"❌ Error cerrando microservicio: {e}")


# Crear aplicación FastAPI
app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="Microservicio de autenticación para la Plataforma Encuentro",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    openapi_url="/openapi.json" if settings.debug else None,
    lifespan=lifespan,
)

# Configurar CORS
cors_config = get_cors_config()
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_config["origins"],
    allow_credentials=cors_config["allow_credentials"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configurar middleware de hosts confiables
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"] if settings.debug else ["localhost", "127.0.0.1"]
)

# Configurar middleware de rate limiting
# app.add_middleware(RateLimitMiddleware)

# Configurar middleware de logging
# app.add_middleware(LoggingMiddleware)

# Configurar middleware de autenticación
# app.add_middleware(AuthMiddleware)


# =====================================================
# MANEJADORES DE ERRORES GLOBALES
# =====================================================

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """
    Maneja excepciones HTTP de Starlette.
    
    Args:
        request: Request de FastAPI
        exc: Excepción HTTP
        
    Returns:
        JSONResponse: Respuesta de error
    """
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error="HTTP Error",
            message=exc.detail,
            details={"status_code": exc.status_code},
            timestamp=datetime.utcnow().isoformat()
        ).dict(),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Maneja errores de validación de request.
    
    Args:
        request: Request de FastAPI
        exc: Error de validación
        
    Returns:
        JSONResponse: Respuesta de error de validación
    """
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=ValidationErrorResponse(
            details=[
                {
                    "field": error["loc"][-1] if error["loc"] else "unknown",
                    "message": error["msg"],
                    "type": error["type"],
                }
                for error in exc.errors()
            ],
            timestamp=datetime.utcnow().isoformat()
        ).dict(),
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """
    Maneja excepciones generales no capturadas.
    
    Args:
        request: Request de FastAPI
        exc: Excepción general
        
    Returns:
        JSONResponse: Respuesta de error interno
    """
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse(
            error="Internal Server Error",
            message="Ha ocurrido un error interno del servidor",
            details={"exception_type": type(exc).__name__},
            timestamp=datetime.utcnow().isoformat()
        ).dict(),
    )


# =====================================================
# MIDDLEWARE PERSONALIZADO
# =====================================================

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """
    Middleware para agregar header de tiempo de procesamiento.
    
    Args:
        request: Request de FastAPI
        call_next: Función para continuar el procesamiento
        
    Returns:
        Response: Respuesta con header de tiempo
    """
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


@app.middleware("http")
async def add_request_id_header(request: Request, call_next):
    """
    Middleware para agregar header de ID de request.
    
    Args:
        request: Request de FastAPI
        call_next: Función para continuar el procesamiento
        
    Returns:
        Response: Respuesta con header de ID
    """
    request_id = request.headers.get("X-Request-ID", f"req_{int(time.time() * 1000)}")
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


# =====================================================
# RUTAS DE LA APLICACIÓN
# =====================================================

# Incluir routers
app.include_router(auth.router, prefix="/auth", tags=["Autenticación"])
app.include_router(users.router, prefix="/users", tags=["Usuarios"])
app.include_router(admin.router, prefix="/admin", tags=["Administración"])
app.include_router(health.router, tags=["Salud"])


# =====================================================
# RUTAS PRINCIPALES
# =====================================================

@app.get("/", tags=["Principal"])
async def root():
    """
    Ruta raíz de la aplicación.
    
    Returns:
        dict: Información básica del servicio
    """
    return {
        "service": settings.app_name,
        "version": settings.version,
        "description": "Microservicio de autenticación para la Plataforma Encuentro",
        "status": "running",
        "timestamp": datetime.utcnow().isoformat(),
        "docs": "/docs" if settings.debug else None,
    }


@app.get("/info", tags=["Principal"])
async def get_service_info():
    """
    Obtiene información detallada del servicio.
    
    Returns:
        dict: Información detallada del servicio
    """
    return {
        "service": settings.app_name,
        "version": settings.version,
        "description": "Microservicio de autenticación para la Plataforma Encuentro",
        "environment": settings.environment,
        "debug": settings.debug,
        "host": settings.host,
        "port": settings.port,
        "database": {
            "pool_size": settings.database_pool_size,
            "max_overflow": settings.database_max_overflow,
        },
        "jwt": {
            "algorithm": settings.jwt_algorithm,
            "access_token_expire_minutes": settings.jwt_access_token_expire_minutes,
            "refresh_token_expire_days": settings.jwt_refresh_token_expire_days,
        },
        "security": {
            "bcrypt_rounds": settings.bcrypt_rounds,
            "password_min_length": settings.password_min_length,
            "max_login_attempts": settings.max_login_attempts,
            "lockout_duration_minutes": settings.lockout_duration_minutes,
        },
        "timestamp": datetime.utcnow().isoformat(),
    }


@app.get("/status", tags=["Principal"])
async def get_service_status():
    """
    Obtiene el estado del servicio.
    
    Returns:
        dict: Estado del servicio
    """
    try:
        # Verificar base de datos
        db_status = await health_check_database()
        
        # Verificar otros servicios
        # redis_status = await health_check_redis()
        # rabbitmq_status = await health_check_rabbitmq()
        # consul_status = await health_check_consul()
        
        overall_status = "healthy" if db_status["status"] == "healthy" else "unhealthy"
        
        return {
            "status": overall_status,
            "service": settings.app_name,
            "version": settings.version,
            "timestamp": datetime.utcnow().isoformat(),
            "components": {
                "database": db_status,
                # "redis": redis_status,
                # "rabbitmq": rabbitmq_status,
                # "consul": consul_status,
            },
        }
        
    except Exception as e:
        return {
            "status": "error",
            "service": settings.app_name,
            "version": settings.version,
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat(),
        }


# =====================================================
# RUTAS DE DESARROLLO
# =====================================================

if settings.debug:
    @app.get("/debug/config", tags=["Desarrollo"])
    async def get_debug_config():
        """
        Obtiene la configuración del servicio (solo en desarrollo).
        
        Returns:
            dict: Configuración del servicio
        """
        return {
            "service": settings.app_name,
            "version": settings.version,
            "environment": settings.environment,
            "debug": settings.debug,
            "database_url": settings.database_url.replace(
                settings.database_url.split("@")[0].split(":")[-1], 
                "***"
            ) if "@" in settings.database_url else "***",
            "redis_url": settings.redis_url.replace(
                settings.redis_url.split("@")[0].split(":")[-1], 
                "***"
            ) if "@" in settings.redis_url else "***",
            "rabbitmq_url": settings.rabbitmq_url.replace(
                settings.rabbitmq_url.split("@")[0].split(":")[-1], 
                "***"
            ) if "@" in settings.rabbitmq_url else "***",
            "jwt_secret_key": f"{settings.jwt_secret_key[:8]}..." if settings.jwt_secret_key else None,
            "timestamp": datetime.utcnow().isoformat(),
        }
    
    @app.get("/debug/test", tags=["Desarrollo"])
    async def test_endpoint():
        """
        Endpoint de prueba para desarrollo.
        
        Returns:
            dict: Respuesta de prueba
        """
        return {
            "message": "Endpoint de prueba funcionando correctamente",
            "service": settings.app_name,
            "timestamp": datetime.utcnow().isoformat(),
        }


# =====================================================
# MANEJADOR DE RUTAS NO ENCONTRADAS
# =====================================================

@app.get("/{full_path:path}", tags=["Error"])
async def catch_all(full_path: str):
    """
    Captura todas las rutas no encontradas.
    
    Args:
        full_path: Ruta completa solicitada
        
    Returns:
        JSONResponse: Respuesta de error 404
    """
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content=ErrorResponse(
            error="Not Found",
            message=f"La ruta '{full_path}' no fue encontrada",
            details={"requested_path": full_path},
            timestamp=datetime.utcnow().isoformat()
        ).dict(),
    )


# =====================================================
# FUNCIÓN PRINCIPAL
# =====================================================

if __name__ == "__main__":
    import uvicorn
    
    print(f"🚀 Iniciando {settings.app_name} v{settings.version}")
    print(f"🌍 Entorno: {settings.environment}")
    print(f"🔧 Debug: {settings.debug}")
    print(f"📡 Servidor: {settings.host}:{settings.port}")
    
    uvicorn.run(
        "ms_auth.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        access_log=True,
    )
