import time
import logging
from typing import Dict

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db, health_check_db, get_db_stats
from ..dependencies import check_service_health
from ..config import settings

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/", status_code=status.HTTP_200_OK)
async def health_check(db: AsyncSession = Depends(get_db)):
    """Endpoint básico de health check."""
    try:
        start_time = time.time()
        
        # Verificar base de datos
        db_status = await health_check_db()
        
        # Verificar servicios externos
        auth_health = await check_service_health("auth", settings.auth_service_url)
        eventos_health = await check_service_health("eventos", settings.eventos_service_url)
        localidades_health = await check_service_health("localidades", settings.localidades_service_url)
        notificaciones_health = await check_service_health("notificaciones", settings.notificaciones_service_url)
        
        # Calcular tiempo de respuesta
        response_time = (time.time() - start_time) * 1000
        
        # Determinar estado general
        overall_status = "healthy"
        if db_status["status"] != "healthy":
            overall_status = "unhealthy"
        
        return {
            "status": overall_status,
            "timestamp": time.time(),
            "service": settings.app_name,
            "version": settings.version,
            "environment": settings.environment,
            "database": db_status["status"],
            "auth_service": auth_health["status"],
            "eventos_service": eventos_health["status"],
            "localidades_service": localidades_health["status"],
            "notificaciones_service": notificaciones_health["status"],
            "response_time_ms": response_time
        }
        
    except Exception as e:
        logger.error(f"Error en health check: {e}")
        return {
            "status": "error",
            "timestamp": time.time(),
            "service": settings.app_name,
            "version": settings.version,
            "environment": settings.environment,
            "error": str(e)
        }


@router.get("/database", status_code=status.HTTP_200_OK)
async def health_check_database():
    """Health check específico de la base de datos."""
    try:
        db_status = await health_check_db()
        return {
            "component": "database",
            "status": db_status["status"],
            "message": db_status["message"],
            "details": db_status.get("details"),
            "timestamp": time.time()
        }
    except Exception as e:
        logger.error(f"Error en health check de base de datos: {e}")
        return {
            "component": "database",
            "status": "error",
            "message": "Error verificando base de datos",
            "error": str(e),
            "timestamp": time.time()
        }


@router.get("/services", status_code=status.HTTP_200_OK)
async def health_check_services():
    """Health check de todos los servicios externos."""
    try:
        services = {
            "auth": settings.auth_service_url,
            "eventos": settings.eventos_service_url,
            "localidades": settings.localidades_service_url,
            "notificaciones": settings.notificaciones_service_url
        }
        
        health_results = {}
        for service_name, service_url in services.items():
            health_results[service_name] = await check_service_health(service_name, service_url)
        
        return {
            "component": "external_services",
            "timestamp": time.time(),
            "services": health_results
        }
        
    except Exception as e:
        logger.error(f"Error en health check de servicios: {e}")
        return {
            "component": "external_services",
            "status": "error",
            "error": str(e),
            "timestamp": time.time()
        }


@router.get("/detailed", status_code=status.HTTP_200_OK)
async def detailed_health_check(db: AsyncSession = Depends(get_db)):
    """Health check detallado con métricas adicionales."""
    try:
        start_time = time.time()
        
        # Verificaciones básicas
        db_status = await health_check_db()
        
        # Estadísticas de la base de datos
        db_stats = await get_db_stats()
        
        # Verificar servicios externos
        services_health = {}
        services = {
            "auth": settings.auth_service_url,
            "eventos": settings.eventos_service_url,
            "localidades": settings.localidades_service_url,
            "notificaciones": settings.notificaciones_service_url
        }
        
        for service_name, service_url in services.items():
            services_health[service_name] = await check_service_health(service_name, service_url)
        
        # Calcular tiempo de respuesta
        response_time = (time.time() - start_time) * 1000
        
        # Determinar estado general
        overall_status = "healthy"
        if db_status["status"] != "healthy":
            overall_status = "unhealthy"
        
        # Verificar si algún servicio externo está fallando
        for service_name, health in services_health.items():
            if health["status"] not in ["healthy", "unreachable"]:
                overall_status = "degraded"
        
        return {
            "status": overall_status,
            "timestamp": time.time(),
            "service": settings.app_name,
            "version": settings.version,
            "environment": settings.environment,
            "response_time_ms": response_time,
            "database": {
                "status": db_status["status"],
                "message": db_status["message"],
                "details": db_status.get("details"),
                "statistics": db_stats
            },
            "external_services": services_health,
            "configuration": {
                "debug_mode": settings.debug,
                "database_pool_size": settings.database_pool_size,
                "max_carrito_tiempo": settings.max_carrito_tiempo,
                "iva_porcentaje": settings.iva_porcentaje,
                "moneda_default": settings.moneda_default
            }
        }
        
    except Exception as e:
        logger.error(f"Error en health check detallado: {e}")
        return {
            "status": "error",
            "timestamp": time.time(),
            "service": settings.app_name,
            "version": settings.version,
            "environment": settings.environment,
            "error": str(e)
        }


@router.get("/ready", status_code=status.HTTP_200_OK)
async def readiness_probe():
    """Probe de readiness para Kubernetes."""
    try:
        # Verificar que la base de datos esté lista
        db_status = await health_check_db()
        
        if db_status["status"] != "healthy":
            return {
                "ready": False,
                "reason": "Database not ready",
                "details": db_status["message"],
                "timestamp": time.time()
            }
        
        # Verificar que al menos los servicios críticos estén disponibles
        auth_health = await check_service_health("auth", settings.auth_service_url)
        if auth_health["status"] == "unreachable":
            return {
                "ready": False,
                "reason": "Auth service unreachable",
                "details": "Authentication service is required for operation",
                "timestamp": time.time()
            }
        
        return {
            "ready": True,
            "timestamp": time.time(),
            "service": settings.app_name,
            "version": settings.version
        }
        
    except Exception as e:
        logger.error(f"Error en readiness probe: {e}")
        return {
            "ready": False,
            "reason": "Service error",
            "error": str(e),
            "timestamp": time.time()
        }


@router.get("/live", status_code=status.HTTP_200_OK)
async def liveness_probe():
    """Probe de liveness para Kubernetes."""
    try:
        # Verificación básica de que el servicio esté respondiendo
        return {
            "alive": True,
            "timestamp": time.time(),
            "service": settings.app_name,
            "version": settings.version,
            "uptime": "running"
        }
        
    except Exception as e:
        logger.error(f"Error en liveness probe: {e}")
        return {
            "alive": False,
            "error": str(e),
            "timestamp": time.time()
        }


@router.get("/metrics", status_code=status.HTTP_200_OK)
async def get_metrics():
    """Endpoint de métricas para Prometheus."""
    try:
        # Obtener estadísticas de la base de datos
        db_stats = await get_db_stats()
        
        # Métricas básicas del servicio
        metrics = {
            "encuentro_compras_service_info": {
                "version": settings.version,
                "environment": settings.environment
            },
            "encuentro_compras_health_status": {
                "database": 1 if db_stats.get("error") is None else 0,
                "service": 1
            }
        }
        
        # Agregar métricas de la base de datos si están disponibles
        if "error" not in db_stats:
            for table, count in db_stats.items():
                if table.endswith("_count"):
                    metric_name = f"encuentro_compras_{table}"
                    metrics[metric_name] = count
        
        return metrics
        
    except Exception as e:
        logger.error(f"Error obteniendo métricas: {e}")
        return {
            "encuentro_compras_metrics_error": 1,
            "error": str(e)
        }


@router.get("/ping", status_code=status.HTTP_200_OK)
async def ping():
    """Endpoint simple de ping para verificar que el servicio esté respondiendo."""
    return {
        "pong": True,
        "timestamp": time.time(),
        "service": settings.app_name,
        "version": settings.version
    }


@router.get("/version", status_code=status.HTTP_200_OK)
async def get_version():
    """Obtiene información de versión del servicio."""
    return {
        "service": settings.app_name,
        "version": settings.version,
        "environment": settings.environment,
        "build_date": "2024-01-01",  # TODO: Obtener de variables de entorno
        "commit_hash": "unknown",     # TODO: Obtener de git
        "timestamp": time.time()
    }


@router.get("/info", status_code=status.HTTP_200_OK)
async def get_service_info():
    """Obtiene información detallada del servicio."""
    return {
        "service": {
            "name": settings.app_name,
            "version": settings.version,
            "description": "Microservicio de Compras para la Plataforma Encuentro",
            "environment": settings.environment,
            "debug": settings.debug
        },
        "configuration": {
            "database": {
                "pool_size": settings.database_pool_size,
                "max_overflow": settings.database_max_overflow
            },
            "business_logic": {
                "max_carrito_items": settings.max_carrito_items,
                "max_carrito_tiempo": settings.max_carrito_tiempo,
                "max_intentos_pago": settings.max_intentos_pago,
                "tiempo_confirmacion_pago": settings.tiempo_confirmacion_pago
            },
            "payments": {
                "moneda_default": settings.moneda_default,
                "monedas_soportadas": settings.monedas_soportadas,
                "iva_porcentaje": settings.iva_porcentaje,
                "max_descuento_porcentaje": settings.max_descuento_porcentaje
            },
            "websockets": {
                "ping_interval": settings.websocket_ping_interval,
                "ping_timeout": settings.websocket_ping_timeout
            }
        },
        "dependencies": {
            "auth_service": settings.auth_service_url,
            "eventos_service": settings.eventos_service_url,
            "localidades_service": settings.localidades_service_url,
            "notificaciones_service": settings.notificaciones_service_url
        },
        "timestamp": time.time()
    }
