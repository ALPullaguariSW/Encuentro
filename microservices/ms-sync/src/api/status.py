"""
API endpoints for system and service status monitoring
"""
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, status, Query
import logging

from ..services.status_service import StatusService

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize status service
status_service = StatusService()


@router.get("/system")
async def get_system_status():
    """Get current system status"""
    try:
        system_status = await status_service.get_system_status()
        return system_status
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get system status: {str(e)}"
        )


@router.get("/services/health")
async def get_all_services_health():
    """Get health status of all microservices"""
    try:
        services_health = await status_service.check_all_services_health()
        return services_health
    except Exception as e:
        logger.error(f"Error checking services health: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to check services health: {str(e)}"
        )


@router.get("/services/{service_name}/health")
async def get_service_health(service_name: str):
    """Get health status of a specific service"""
    try:
        # Map service names to URLs
        service_urls = {
            "auth": "http://localhost:8001",  # These would come from settings
            "eventos": "http://localhost:8002",
            "localidades": "http://localhost:8003",
            "compras": "http://localhost:8004",
            "notificaciones": "http://localhost:8005"
        }
        
        if service_name not in service_urls:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Service '{service_name}' not found"
            )
        
        service_health = await status_service.check_service_health(
            service_urls[service_name], 
            service_name
        )
        return service_health
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error checking service health: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to check service health: {str(e)}"
        )


@router.get("/sync/metrics")
async def get_sync_metrics():
    """Get synchronization metrics"""
    try:
        sync_metrics = await status_service.get_sync_metrics()
        return sync_metrics
    except Exception as e:
        logger.error(f"Error getting sync metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get sync metrics: {str(e)}"
        )


@router.get("/dependencies")
async def get_service_dependencies():
    """Get service dependency information"""
    try:
        dependencies = await status_service.get_service_dependencies()
        return dependencies
    except Exception as e:
        logger.error(f"Error getting dependencies: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get dependencies: {str(e)}"
        )


@router.get("/performance")
async def get_performance_metrics():
    """Get performance metrics over time"""
    try:
        performance = await status_service.get_performance_metrics()
        return performance
    except Exception as e:
        logger.error(f"Error getting performance metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get performance metrics: {str(e)}"
        )


@router.get("/errors")
async def get_error_logs(limit: int = Query(50, ge=1, le=100)):
    """Get recent error logs"""
    try:
        error_logs = await status_service.get_error_logs(limit)
        return error_logs
    except Exception as e:
        logger.error(f"Error getting error logs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get error logs: {str(e)}"
        )


@router.get("/uptime")
async def get_uptime_info():
    """Get service uptime information"""
    try:
        uptime = await status_service.get_uptime_info()
        return uptime
    except Exception as e:
        logger.error(f"Error getting uptime info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get uptime info: {str(e)}"
        )


@router.get("/overview")
async def get_system_overview():
    """Get comprehensive system overview"""
    try:
        overview = await status_service.get_system_overview()
        return overview
    except Exception as e:
        logger.error(f"Error getting system overview: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get system overview: {str(e)}"
        )


# Basic health check endpoints
@router.get("/health")
async def health_check():
    """Basic health check"""
    return {
        "status": "healthy",
        "service": "ms-sync",
        "timestamp": "2024-01-01T00:00:00Z"
    }


@router.get("/ready")
async def readiness_check():
    """Readiness check for the service"""
    try:
        # Check if basic services are available
        system_status = await status_service.get_system_status()
        
        if "error" in system_status:
            return {
                "status": "not_ready",
                "service": "ms-sync",
                "reason": "System status check failed",
                "timestamp": "2024-01-01T00:00:00Z"
            }
        
        return {
            "status": "ready",
            "service": "ms-sync",
            "timestamp": "2024-01-01T00:00:00Z"
        }
    except Exception as e:
        return {
            "status": "not_ready",
            "service": "ms-sync",
            "reason": str(e),
            "timestamp": "2024-01-01T00:00:00Z"
        }


@router.get("/live")
async def liveness_check():
    """Liveness check for the service"""
    return {
        "status": "alive",
        "service": "ms-sync",
        "timestamp": "2024-01-01T00:00:00Z"
    }
