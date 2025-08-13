"""
API endpoints for sync management
"""
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, status, Query
import logging

from ..services.sync_service import SyncService

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize sync service
sync_service = SyncService()


@router.post("/scheduler/start")
async def start_scheduler():
    """Start the synchronization scheduler"""
    try:
        await sync_service.start_scheduler()
        return {"message": "Sync scheduler started successfully"}
    except Exception as e:
        logger.error(f"Error starting scheduler: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start scheduler: {str(e)}"
        )


@router.post("/scheduler/stop")
async def stop_scheduler():
    """Stop the synchronization scheduler"""
    try:
        await sync_service.stop_scheduler()
        return {"message": "Sync scheduler stopped successfully"}
    except Exception as e:
        logger.error(f"Error stopping scheduler: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to stop scheduler: {str(e)}"
        )


@router.post("/jobs/schedule")
async def schedule_sync_job(
    job_name: str,
    sync_function: str,
    interval_minutes: int = Query(5, ge=1, le=1440),  # Max 24 hours
    enabled: bool = Query(True)
):
    """Schedule a new sync job"""
    try:
        await sync_service.schedule_sync_job(job_name, sync_function, interval_minutes, enabled)
        return {
            "message": f"Sync job '{job_name}' scheduled successfully",
            "job_name": job_name,
            "sync_function": sync_function,
            "interval_minutes": interval_minutes,
            "enabled": enabled
        }
    except Exception as e:
        logger.error(f"Error scheduling job: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to schedule job: {str(e)}"
        )


@router.delete("/jobs/{job_name}")
async def remove_sync_job(job_name: str):
    """Remove a sync job"""
    try:
        await sync_service.remove_sync_job(job_name)
        return {"message": f"Sync job '{job_name}' removed successfully"}
    except Exception as e:
        logger.error(f"Error removing job: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to remove job: {str(e)}"
        )


@router.post("/run/users")
async def run_users_sync():
    """Manually run users synchronization"""
    try:
        await sync_service.run_users_sync()
        return {"message": "Users synchronization completed successfully"}
    except Exception as e:
        logger.error(f"Error in users sync: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Users synchronization failed: {str(e)}"
        )


@router.post("/run/events")
async def run_events_sync():
    """Manually run events synchronization"""
    try:
        await sync_service.run_events_sync()
        return {"message": "Events synchronization completed successfully"}
    except Exception as e:
        logger.error(f"Error in events sync: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Events synchronization failed: {str(e)}"
        )


@router.post("/run/venues")
async def run_venues_sync():
    """Manually run venues synchronization"""
    try:
        await sync_service.run_venues_sync()
        return {"message": "Venues synchronization completed successfully"}
    except Exception as e:
        logger.error(f"Error in venues sync: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Venues synchronization failed: {str(e)}"
        )


@router.post("/run/purchases")
async def run_purchases_sync():
    """Manually run purchases synchronization"""
    try:
        await sync_service.run_purchases_sync()
        return {"message": "Purchases synchronization completed successfully"}
    except Exception as e:
        logger.error(f"Error in purchases sync: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Purchases synchronization failed: {str(e)}"
        )


@router.post("/run/notifications")
async def run_notifications_sync():
    """Manually run notifications synchronization"""
    try:
        await sync_service.run_notifications_sync()
        return {"message": "Notifications synchronization completed successfully"}
    except Exception as e:
        logger.error(f"Error in notifications sync: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Notifications synchronization failed: {str(e)}"
        )


@router.post("/run/full")
async def run_full_sync():
    """Run all synchronization functions"""
    try:
        await sync_service.run_full_sync()
        return {"message": "Full synchronization completed successfully"}
    except Exception as e:
        logger.error(f"Error in full sync: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Full synchronization failed: {str(e)}"
        )


@router.get("/status")
async def get_sync_status():
    """Get the current status of all sync jobs"""
    try:
        status = await sync_service.get_sync_status()
        return status
    except Exception as e:
        logger.error(f"Error getting sync status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get sync status: {str(e)}"
        )


@router.post("/setup/default")
async def setup_default_sync_jobs():
    """Setup default synchronization jobs"""
    try:
        await sync_service.setup_default_sync_jobs()
        return {"message": "Default sync jobs configured successfully"}
    except Exception as e:
        logger.error(f"Error setting up default jobs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to setup default jobs: {str(e)}"
        )


@router.post("/validate")
async def validate_sync_config():
    """Validate the current sync configuration"""
    try:
        validation = await sync_service.validate_sync_config()
        return validation
    except Exception as e:
        logger.error(f"Error validating sync config: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to validate sync config: {str(e)}"
        )


@router.get("/metrics")
async def get_sync_metrics():
    """Get synchronization metrics"""
    try:
        metrics = await sync_service.get_sync_metrics()
        return metrics
    except Exception as e:
        logger.error(f"Error getting sync metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get sync metrics: {str(e)}"
        )
