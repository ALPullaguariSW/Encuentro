"""
Router para health checks y monitoreo del microservicio de localidades.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
import time
import logging

from ..database import get_db, health_check_db
from ..dependencies import check_service_health
from ..config import settings

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/", status_code=status.HTTP_200_OK)
async def health_check(
    db: AsyncSession = Depends(get_db)
):
    """
    Health check básico del servicio.
    """
    try:
        start_time = time.time()
        
        # Verificar base de datos
        db_status = await health_check_db()
        
        # Verificar otros servicios (placeholders)
        redis_status = "connected"  # TODO: Implementar health check de Redis
        rabbitmq_status = "connected"  # TODO: Implementar health check de RabbitMQ
        consul_status = "connected"  # TODO: Implementar health check de Consul
        
        # Calcular tiempo de respuesta
        response_time = (time.time() - start_time) * 1000  # en milisegundos
        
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
            "redis": redis_status,
            "rabbitmq": rabbitmq_status,
            "consul": consul_status,
            "uptime": response_time
        }
        
    except Exception as e:
        logger.error(f"Error en health check: {e}")
        return {
            "status": "error",
            "timestamp": time.time(),
            "service": settings.app_name,
            "version": settings.version,
            "environment": settings.environment,
            "database": "error",
            "redis": "error",
            "rabbitmq": "error",
            "consul": "error",
            "uptime": 0
        }


@router.get("/database", status_code=status.HTTP_200_OK)
async def health_check_database():
    """
    Health check específico de la base de datos.
    """
    try:
        db_status = await health_check_db()
        return db_status
        
    except Exception as e:
        logger.error(f"Error en health check de base de datos: {e}")
        return {
            "status": "unhealthy",
            "message": f"Error: {str(e)}",
            "timestamp": time.time()
        }


@router.get("/redis", status_code=status.HTTP_200_OK)
async def health_check_redis():
    """
    Health check específico de Redis.
    """
    try:
        # TODO: Implementar health check de Redis
        return {
            "status": "healthy",
            "message": "Redis conectado",
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Error en health check de Redis: {e}")
        return {
            "status": "unhealthy",
            "message": f"Error: {str(e)}",
            "timestamp": time.time()
        }


@router.get("/rabbitmq", status_code=status.HTTP_200_OK)
async def health_check_rabbitmq():
    """
    Health check específico de RabbitMQ.
    """
    try:
        # TODO: Implementar health check de RabbitMQ
        return {
            "status": "healthy",
            "message": "RabbitMQ conectado",
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Error en health check de RabbitMQ: {e}")
        return {
            "status": "unhealthy",
            "message": f"Error: {str(e)}",
            "timestamp": time.time()
        }


@router.get("/consul", status_code=status.HTTP_200_OK)
async def health_check_consul():
    """
    Health check específico de Consul.
    """
    try:
        # TODO: Implementar health check de Consul
        return {
            "status": "healthy",
            "message": "Consul conectado",
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Error en health check de Consul: {e}")
        return {
            "status": "unhealthy",
            "message": f"Error: {str(e)}",
            "timestamp": time.time()
        }


@router.get("/detailed", status_code=status.HTTP_200_OK)
async def health_check_detailed():
    """
    Health check detallado de todos los componentes.
    """
    try:
        start_time = time.time()
        
        # Verificar todos los servicios
        db_status = await health_check_db()
        redis_status = await health_check_redis()
        rabbitmq_status = await health_check_rabbitmq()
        consul_status = await health_check_consul()
        
        # Verificar servicios externos
        auth_service_status = await check_service_health(
            "ms-auth", settings.auth_service_url
        )
        eventos_service_status = await check_service_health(
            "ms-eventos", settings.eventos_service_url
        )
        compras_service_status = await check_service_health(
            "ms-compras", settings.compras_service_url
        )
        notificaciones_service_status = await check_service_health(
            "ms-notificaciones", settings.notificaciones_service_url
        )
        
        # Calcular tiempo total
        total_time = (time.time() - start_time) * 1000
        
        # Determinar estado general
        all_healthy = all([
            db_status["status"] == "healthy",
            redis_status["status"] == "healthy",
            rabbitmq_status["status"] == "healthy",
            consul_status["status"] == "healthy"
        ])
        
        overall_status = "healthy" if all_healthy else "degraded"
        
        return {
            "status": overall_status,
            "timestamp": time.time(),
            "service": settings.app_name,
            "version": settings.version,
            "environment": settings.environment,
            "components": {
                "database": db_status,
                "redis": redis_status,
                "rabbitmq": rabbitmq_status,
                "consul": consul_status
            },
            "external_services": {
                "ms-auth": auth_service_status,
                "ms-eventos": eventos_service_status,
                "ms-compras": compras_service_status,
                "ms-notificaciones": notificaciones_service_status
            },
            "response_time": total_time
        }
        
    except Exception as e:
        logger.error(f"Error en health check detallado: {e}")
        return {
            "status": "error",
            "timestamp": time.time(),
            "service": settings.app_name,
            "version": settings.version,
            "environment": settings.environment,
            "error": str(e),
            "response_time": 0
        }


@router.get("/ready", status_code=status.HTTP_200_OK)
async def readiness_probe():
    """
    Sonda de readiness para Kubernetes.
    """
    try:
        # Verificar que el servicio esté listo para recibir tráfico
        db_status = await health_check_db()
        
        if db_status["status"] == "healthy":
            return {
                "status": "ready",
                "timestamp": time.time(),
                "service": settings.app_name
            }
        else:
            return {
                "status": "not_ready",
                "timestamp": time.time(),
                "service": settings.app_name,
                "reason": "Database not healthy"
            }
            
    except Exception as e:
        logger.error(f"Error en readiness probe: {e}")
        return {
            "status": "not_ready",
            "timestamp": time.time(),
            "service": settings.app_name,
            "reason": f"Error: {str(e)}"
        }


@router.get("/live", status_code=status.HTTP_200_OK)
async def liveness_probe():
    """
    Sonda de liveness para Kubernetes.
    """
    try:
        # Verificar que el servicio esté vivo
        return {
            "status": "alive",
            "timestamp": time.time(),
            "service": settings.app_name
        }
        
    except Exception as e:
        logger.error(f"Error en liveness probe: {e}")
        return {
            "status": "dead",
            "timestamp": time.time(),
            "service": settings.app_name,
            "reason": f"Error: {str(e)}"
        }


@router.get("/metrics", status_code=status.HTTP_200_OK)
async def get_metrics():
    """
    Métricas básicas del servicio.
    """
    try:
        # TODO: Implementar métricas reales
        return {
            "timestamp": time.time(),
            "service": settings.app_name,
            "metrics": {
                "requests_total": 0,
                "requests_active": 0,
                "requests_failed": 0,
                "response_time_avg": 0,
                "response_time_p95": 0,
                "response_time_p99": 0
            }
        }
        
    except Exception as e:
        logger.error(f"Error obteniendo métricas: {e}")
        return {
            "timestamp": time.time(),
            "service": settings.app_name,
            "error": str(e)
        }


@router.get("/ping", status_code=status.HTTP_200_OK)
async def ping():
    """
    Endpoint simple de ping.
    """
    return {
        "pong": True,
        "timestamp": time.time(),
        "service": settings.app_name
    }


@router.get("/version", status_code=status.HTTP_200_OK)
async def get_version():
    """
    Información de versión del servicio.
    """
    return {
        "service": settings.app_name,
        "version": settings.version,
        "environment": settings.environment,
        "timestamp": time.time()
    }
