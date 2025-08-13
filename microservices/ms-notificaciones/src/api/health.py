"""
Health check endpoints for the notifications microservice
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import redis
import pika
import httpx
import logging

from ..core.database import get_db
from ..core.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/")
async def health_check():
    """Basic health check"""
    return {
        "status": "healthy",
        "service": settings.service_name,
        "timestamp": "2024-01-01T00:00:00Z"
    }


@router.get("/detailed")
async def detailed_health_check():
    """Detailed health check with all dependencies"""
    health_status = {
        "status": "healthy",
        "service": settings.service_name,
        "timestamp": "2024-01-01T00:00:00Z",
        "dependencies": {}
    }
    
    # Check database
    try:
        async with get_db() as db:
            result = await db.execute(text("SELECT 1"))
            result.fetchone()
            health_status["dependencies"]["database"] = "healthy"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        health_status["dependencies"]["database"] = "unhealthy"
        health_status["status"] = "degraded"
    
    # Check Redis
    try:
        redis_client = redis.from_url(settings.redis_url)
        redis_client.ping()
        health_status["dependencies"]["redis"] = "healthy"
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        health_status["dependencies"]["redis"] = "unhealthy"
        health_status["status"] = "degraded"
    
    # Check RabbitMQ
    try:
        connection = pika.BlockingConnection(pika.URLParameters(settings.rabbitmq_url))
        connection.close()
        health_status["dependencies"]["rabbitmq"] = "healthy"
    except Exception as e:
        logger.error(f"RabbitMQ health check failed: {e}")
        health_status["dependencies"]["rabbitmq"] = "unhealthy"
        health_status["status"] = "degraded"
    
    # Check Auth Service
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{settings.auth_service_url}/health")
            if response.status_code == 200:
                health_status["dependencies"]["auth_service"] = "healthy"
            else:
                health_status["dependencies"]["auth_service"] = "unhealthy"
                health_status["status"] = "degraded"
    except Exception as e:
        logger.error(f"Auth service health check failed: {e}")
        health_status["dependencies"]["auth_service"] = "unhealthy"
        health_status["status"] = "degraded"
    
    # Determine overall status
    unhealthy_count = sum(
        1 for status in health_status["dependencies"].values() 
        if status == "unhealthy"
    )
    
    if unhealthy_count == 0:
        health_status["status"] = "healthy"
    elif unhealthy_count < len(health_status["dependencies"]):
        health_status["status"] = "degraded"
    else:
        health_status["status"] = "unhealthy"
    
    return health_status


@router.get("/ready")
async def readiness_check():
    """Readiness check for Kubernetes"""
    try:
        # Check if all critical dependencies are healthy
        async with get_db() as db:
            result = await db.execute(text("SELECT 1"))
            result.fetchone()
        
        redis_client = redis.from_url(settings.redis_url)
        redis_client.ping()
        
        connection = pika.BlockingConnection(pika.URLParameters(settings.rabbitmq_url))
        connection.close()
        
        return {"status": "ready"}
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not ready"
        )


@router.get("/live")
async def liveness_check():
    """Liveness check for Kubernetes"""
    return {"status": "alive"}
