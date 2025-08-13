"""
API endpoints for notification management
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.database import get_db
from ..core.dependencies import get_current_user, get_current_active_user
from ..services.notification_service import NotificationService
from ..schemas.notification import (
    NotificationCreate,
    NotificationUpdate,
    NotificationResponse,
    NotificationListResponse,
    NotificationBulkCreate,
    NotificationBulkResponse,
    NotificationStats
)
from ..models.notification import NotificationStatus

router = APIRouter()


@router.post("/", response_model=NotificationResponse, status_code=status.HTTP_201_CREATED)
async def create_notification(
    notification_data: NotificationCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Create a new notification"""
    try:
        service = NotificationService(db)
        notification = await service.create_notification(notification_data)
        return NotificationResponse.from_orm(notification)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating notification: {str(e)}"
        )


@router.post("/bulk", response_model=NotificationBulkResponse, status_code=status.HTTP_201_CREATED)
async def create_bulk_notifications(
    notifications_data: NotificationBulkCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Create multiple notifications in bulk"""
    try:
        service = NotificationService(db)
        notifications = await service.create_bulk_notifications(notifications_data.notifications)
        return NotificationBulkResponse(
            notifications=[NotificationResponse.from_orm(n) for n in notifications],
            count=len(notifications)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating bulk notifications: {str(e)}"
        )


@router.get("/{notification_id}", response_model=NotificationResponse)
async def get_notification(
    notification_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get a specific notification by ID"""
    try:
        service = NotificationService(db)
        notification = await service.get_notification(notification_id)
        
        if not notification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found"
            )
        
        return NotificationResponse.from_orm(notification)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving notification: {str(e)}"
        )


@router.get("/user/{user_id}", response_model=NotificationListResponse)
async def get_user_notifications(
    user_id: int,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status_filter: Optional[NotificationStatus] = Query(None, alias="status"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get notifications for a specific user"""
    try:
        service = NotificationService(db)
        notifications = await service.get_user_notifications(
            user_id=user_id,
            limit=limit,
            offset=offset,
            status=status_filter
        )
        
        return NotificationListResponse(
            notifications=[NotificationResponse.from_orm(n) for n in notifications],
            count=len(notifications),
            limit=limit,
            offset=offset
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving user notifications: {str(e)}"
        )


@router.put("/{notification_id}", response_model=NotificationResponse)
async def update_notification(
    notification_id: int,
    notification_data: NotificationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Update a notification"""
    try:
        service = NotificationService(db)
        
        # Check if notification exists
        existing = await service.get_notification(notification_id)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found"
            )
        
        # Update notification
        updated = await service.update_notification_status(
            notification_id,
            notification_data.status,
            notification_data.notification_metadata
        )
        
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update notification"
            )
        
        return NotificationResponse.from_orm(updated)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating notification: {str(e)}"
        )


@router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_notification(
    notification_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Mark a notification as deleted (soft delete)"""
    try:
        service = NotificationService(db)
        
        # Check if notification exists
        existing = await service.get_notification(notification_id)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found"
            )
        
        # Mark as deleted
        success = await service.update_notification_status(
            notification_id,
            NotificationStatus.DELETED
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete notification"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting notification: {str(e)}"
        )


@router.post("/{notification_id}/send", response_model=dict)
async def send_notification(
    notification_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Send a specific notification"""
    try:
        service = NotificationService(db)
        success = await service.send_notification(notification_id)
        
        if success:
            return {"message": "Notification sent successfully", "notification_id": notification_id}
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to send notification"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error sending notification: {str(e)}"
        )


@router.post("/retry/failed", response_model=dict)
async def retry_failed_notifications(
    max_retries: int = Query(3, ge=1, le=10),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Retry all failed notifications"""
    try:
        service = NotificationService(db)
        success_count = await service.retry_failed_notifications(max_retries)
        
        return {
            "message": f"Retry completed. {success_count} notifications sent successfully.",
            "retried_count": success_count
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrying failed notifications: {str(e)}"
        )


@router.post("/{notification_id}/retry", response_model=dict)
async def retry_specific_notification(
    notification_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Retry a specific failed notification"""
    try:
        service = NotificationService(db)
        success = await service.send_notification(notification_id)
        
        if success:
            return {"message": "Notification retried successfully", "notification_id": notification_id}
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retry notification"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrying notification: {str(e)}"
        )


@router.get("/stats/user/{user_id}", response_model=NotificationStats)
async def get_user_notification_stats(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get notification statistics for a specific user"""
    try:
        service = NotificationService(db)
        stats = await service.get_notification_stats(user_id)
        return NotificationStats(**stats)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving notification stats: {str(e)}"
        )


@router.get("/stats/overview", response_model=NotificationStats)
async def get_notification_stats_overview(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get overall notification statistics (admin only)"""
    try:
        service = NotificationService(db)
        stats = await service.get_notification_stats()
        return NotificationStats(**stats)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving notification stats: {str(e)}"
        )
