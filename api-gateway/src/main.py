from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import logging
import httpx
import asyncio
from typing import Dict, Any

from .core.config import settings
from .middleware.auth import AuthMiddleware
from .middleware.rate_limiter import RateLimiterMiddleware
from .routes import auth, eventos, localidades, compras, notificaciones, sync

# Configurar logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.service_name,
    description="API Gateway para la Plataforma Encuentro",
    version="0.1.0",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    openapi_url="/openapi.json" if settings.debug else None
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"]
)

app.add_middleware(AuthMiddleware)
app.add_middleware(RateLimiterMiddleware)

# Incluir routers
app.include_router(auth.router, prefix="/auth", tags=["authentication"])
app.include_router(eventos.router, prefix="/eventos", tags=["eventos"])
app.include_router(localidades.router, prefix="/localidades", tags=["localidades"])
app.include_router(compras.router, prefix="/compras", tags=["compras"])
app.include_router(notificaciones.router, prefix="/notificaciones", tags=["notificaciones"])
app.include_router(sync.router, prefix="/sync", tags=["sync"])

@app.get("/")
async def root():
    return {
        "service": settings.service_name,
        "version": "0.1.0",
        "status": "running",
        "environment": settings.environment,
        "description": "API Gateway para la Plataforma Encuentro"
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": settings.service_name,
        "timestamp": "2024-01-01T00:00:00Z"
    }

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.service_port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
