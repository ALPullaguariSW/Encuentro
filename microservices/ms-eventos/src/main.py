"""
Aplicación principal del microservicio de eventos.
"""

import time
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import settings
from .database import init_database, close_database_connections
from .api import eventos, categorias, organizadores, admin, health

# Configurar logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Maneja el ciclo de vida de la aplicación.

    Args:
        app: Aplicación FastAPI
    """
    # Startup
    print("🚀 Iniciando microservicio de eventos...")

    try:
        # Inicializar base de datos
        await init_database()
        print("✅ Base de datos inicializada")

        # Inicializar otros servicios (Redis, RabbitMQ, Consul)
        # await init_redis()
        # await init_rabbitmq()
        # await init_consul()

        print("✅ Microservicio de eventos iniciado exitosamente")

    except Exception as e:
        print(f"❌ Error iniciando microservicio: {e}")
        raise

    yield

    # Shutdown
    print("🔄 Cerrando microservicio de eventos...")

    try:
        # Cerrar conexiones
        await close_database_connections()
        # await close_redis_connections()
        # await close_rabbitmq_connections()
        # await close_consul_connections()

        print("✅ Microservicio de eventos cerrado exitosamente")

    except Exception as e:
        print(f"❌ Error cerrando microservicio: {e}")


# Crear aplicación FastAPI
app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="Microservicio de gestión de eventos para la Plataforma Encuentro",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    openapi_url="/openapi.json" if settings.debug else None,
    lifespan=lifespan,
)

# =====================================================
# MIDDLEWARE
# =====================================================

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=settings.cors_allow_methods,
    allow_headers=settings.cors_allow_headers,
)

# Trusted Host
if settings.environment == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"]  # Configurar hosts permitidos en producción
    )

# =====================================================
# MIDDLEWARE PERSONALIZADO
# =====================================================

@app.middleware("http")
async def process_time_middleware(request: Request, call_next):
    """Middleware para medir tiempo de procesamiento."""
    start_time = time.time()
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    
    return response


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """Middleware para agregar ID de request."""
    import uuid
    
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    
    return response


# =====================================================
# MANEJADORES DE EXCEPCIONES GLOBALES
# =====================================================

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Maneja excepciones HTTP."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "request_id": getattr(request.state, "request_id", None)
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Maneja errores de validación de request."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Error de validación",
            "detail": exc.errors(),
            "request_id": getattr(request.state, "request_id", None)
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Maneja excepciones generales."""
    logger.error(f"Excepción no manejada: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Error interno del servidor",
            "detail": str(exc) if settings.debug else "Error interno del servidor",
            "request_id": getattr(request.state, "request_id", None)
        }
    )


# =====================================================
# ENDPOINTS PRINCIPALES
# =====================================================

@app.get("/")
async def root():
    """Endpoint raíz."""
    return {
        "message": "Microservicio de Eventos - Plataforma Encuentro",
        "version": settings.version,
        "status": "running",
        "timestamp": time.time()
    }


@app.get("/info")
async def info():
    """Información del microservicio."""
    return {
        "name": settings.app_name,
        "version": settings.version,
        "description": "Microservicio de gestión de eventos para la Plataforma Encuentro",
        "environment": settings.environment,
        "debug": settings.debug,
        "host": settings.host,
        "port": settings.port
    }


@app.get("/status")
async def status():
    """Estado del microservicio."""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.version,
        "timestamp": time.time(),
        "uptime": time.time()  # TODO: Implementar cálculo real de uptime
    }


# =====================================================
# INCLUIR ROUTERS
# =====================================================

# Router de eventos
app.include_router(
    eventos.router,
    prefix="/api/v1/eventos",
    tags=["Eventos"]
)

# Router de categorías
app.include_router(
    categorias.router,
    prefix="/api/v1/categorias",
    tags=["Categorías"]
)

# Router de organizadores
app.include_router(
    organizadores.router,
    prefix="/api/v1/organizadores",
    tags=["Organizadores"]
)

# Router de administración
app.include_router(
    admin.router,
    prefix="/api/v1/admin",
    tags=["Administración"]
)

# Router de health checks
app.include_router(
    health.router,
    prefix="/health",
    tags=["Health Checks"]
)


# =====================================================
# EVENTOS DE INICIO Y CIERRE
# =====================================================

@app.on_event("startup")
async def startup_event():
    """Evento de inicio de la aplicación."""
    logger.info("🚀 Microservicio de eventos iniciando...")
    
    # Configuraciones adicionales de inicio
    if settings.debug:
        logger.info("🔧 Modo debug activado")
    
    logger.info(f"🌍 Entorno: {settings.environment}")
    logger.info(f"📡 Puerto: {settings.port}")


@app.on_event("shutdown")
async def shutdown_event():
    """Evento de cierre de la aplicación."""
    logger.info("🔄 Microservicio de eventos cerrando...")
    
    # Limpieza adicional si es necesaria
    logger.info("✅ Microservicio de eventos cerrado")


# =====================================================
# CONFIGURACIÓN ADICIONAL
# =====================================================

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "ms_eventos.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        workers=settings.workers,
        log_level=settings.log_level.lower()
    )
