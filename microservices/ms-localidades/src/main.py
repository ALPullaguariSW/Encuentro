"""
Aplicación principal del microservicio de localidades.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import logging
import time
from contextlib import asynccontextmanager

from .config import settings
from .database import init_db, close_db
from .api import (
    venues,
    salas,
    secciones,
    filas,
    asientos,
    localidades,
    reservas,
    configuraciones,
    admin,
    health
)

# Configurar logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Maneja el ciclo de vida de la aplicación.
    """
    # Inicialización
    logger.info("🚀 Iniciando Microservicio de Localidades")
    logger.info(f"📊 Versión: {settings.version}")
    logger.info(f"🌍 Entorno: {settings.environment}")
    
    try:
        # Inicializar base de datos
        await init_db()
        logger.info("✅ Base de datos inicializada")
        
        # TODO: Inicializar Redis
        # TODO: Inicializar RabbitMQ
        # TODO: Registrar en Consul
        
        logger.info("✅ Microservicio iniciado correctamente")
        
    except Exception as e:
        logger.error(f"❌ Error iniciando microservicio: {e}")
        raise
    
    yield
    
    # Limpieza
    logger.info("🔄 Cerrando Microservicio de Localidades")
    
    try:
        # Cerrar base de datos
        await close_db()
        logger.info("✅ Base de datos cerrada")
        
        # TODO: Cerrar Redis
        # TODO: Cerrar RabbitMQ
        # TODO: Desregistrar de Consul
        
        logger.info("✅ Microservicio cerrado correctamente")
        
    except Exception as e:
        logger.error(f"❌ Error cerrando microservicio: {e}")


# Crear aplicación FastAPI
app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="Microservicio de Localidades para la Plataforma Encuentro",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    openapi_url="/openapi.json" if settings.debug else None,
    lifespan=lifespan
)

# Configurar middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configurar en producción
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"]  # Configurar en producción
)


# Middleware de logging
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """
    Middleware para logging de requests.
    """
    start_time = time.time()
    
    # Log del request
    logger.info(
        f"Request: {request.method} {request.url.path} "
        f"from {request.client.host if request.client else 'unknown'}"
    )
    
    # Procesar request
    response = await call_next(request)
    
    # Calcular tiempo de respuesta
    process_time = time.time() - start_time
    
    # Log de la respuesta
    logger.info(
        f"Response: {response.status_code} "
        f"took {process_time:.4f}s"
    )
    
    # Agregar header de tiempo de procesamiento
    response.headers["X-Process-Time"] = str(process_time)
    
    return response


# Middleware de manejo de errores
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Manejador global de excepciones.
    """
    logger.error(f"Error no manejado: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Error interno del servidor",
            "detail": str(exc) if settings.debug else "Error interno del servidor",
            "timestamp": time.time()
        }
    )


# Incluir routers
app.include_router(
    venues.router,
    prefix="/venues",
    tags=["Venues"]
)

app.include_router(
    salas.router,
    prefix="/salas",
    tags=["Salas"]
)

app.include_router(
    secciones.router,
    prefix="/secciones",
    tags=["Secciones"]
)

app.include_router(
    filas.router,
    prefix="/filas",
    tags=["Filas"]
)

app.include_router(
    asientos.router,
    prefix="/asientos",
    tags=["Asientos"]
)

app.include_router(
    localidades.router,
    prefix="/localidades",
    tags=["Localidades"]
)

app.include_router(
    reservas.router,
    prefix="/reservas",
    tags=["Reservas"]
)

app.include_router(
    configuraciones.router,
    prefix="/configuraciones",
    tags=["Configuraciones"]
)

app.include_router(
    admin.router,
    prefix="/admin",
    tags=["Administración"]
)

app.include_router(
    health.router,
    prefix="/health",
    tags=["Salud"]
)


# Ruta raíz
@app.get("/")
async def root():
    """
    Ruta raíz del microservicio.
    """
    return {
        "service": settings.app_name,
        "version": settings.version,
        "environment": settings.environment,
        "status": "running",
        "timestamp": time.time()
    }


# Ruta de información del servicio
@app.get("/info")
async def service_info():
    """
    Información del servicio.
    """
    return {
        "service": settings.app_name,
        "version": settings.version,
        "description": "Microservicio de Localidades para la Plataforma Encuentro",
        "environment": settings.environment,
        "debug": settings.debug,
        "database_url": settings.database_url.split("@")[1] if "@" in settings.database_url else "Configurada",
        "redis_url": settings.redis_url,
        "rabbitmq_url": settings.rabbitmq_url,
        "consul_host": f"{settings.consul_host}:{settings.consul_port}",
        "timestamp": time.time()
    }


# Ruta de estado del servicio
@app.get("/status")
async def service_status():
    """
    Estado del servicio.
    """
    return {
        "service": settings.app_name,
        "status": "healthy",
        "version": settings.version,
        "timestamp": time.time()
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "ms_localidades.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
