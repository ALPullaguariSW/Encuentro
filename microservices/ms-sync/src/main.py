"""
Main FastAPI application for the sync microservice
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
import uvicorn
import logging
import asyncio

from .core.config import settings
from .api import sync, status, config

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title=settings.service_name,
    description="Microservicio de Sincronización para la Plataforma Encuentro",
    version="0.1.0",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    openapi_url="/openapi.json" if settings.debug else None
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"]  # Configure appropriately for production
)

# Include routers
app.include_router(sync.router, prefix="/sync", tags=["sync"])
app.include_router(status.router, prefix="/status", tags=["status"])
app.include_router(config.router, prefix="/config", tags=["config"])

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": settings.service_name,
        "version": "0.1.0",
        "status": "running",
        "environment": settings.environment,
        "description": "Microservicio de Sincronización para la Plataforma Encuentro"
    }

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": settings.service_name,
        "timestamp": "2024-01-01T00:00:00Z"
    }

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info(f"Starting {settings.service_name} in {settings.environment} mode")
    try:
        # Aquí podrías inicializar servicios de sincronización
        # Por ejemplo, cargar configuración por defecto
        logger.info("Sincronización service initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize sync service: {e}")
        raise

# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup services on shutdown"""
    logger.info(f"Shutting down {settings.service_name}")
    try:
        # Aquí podrías limpiar recursos de sincronización
        logger.info("Sync service resources cleaned up")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.service_port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
