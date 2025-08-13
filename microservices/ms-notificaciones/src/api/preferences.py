"""
API endpoints for user preference management
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.database import get_db
from ..core.dependencies import get_current_user, get_current_active_user
from ..services.preference_service import PreferenceService
from ..schemas.user_preference import (
    UserPreferenceCreate,
    UserPreferenceUpdate,
    UserPreferenceResponse,
    UserPreferenceListResponse,
    UserPreferenceStats,
    ChannelPreferenceUpdate,
    CategoryPreferenceUpdate,
    BulkPreferenceUpdate,
    PreferenceCheckRequest,
    PreferenceCheckResponse,
    QuietHoursRequest
)
from ..models.user_preference import NotificationChannel, PreferenceStatus

router = APIRouter()


@router.post("/", response_model=UserPreferenceResponse, status_code=status.HTTP_201_CREATED)
async def create_user_preferences(
    preference_data: UserPreferenceCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Create user notification preferences"""
    try:
        service = PreferenceService(db)
        preferences = await service.create_preferences(preference_data)
        return UserPreferenceResponse.from_orm(preferences)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating preferences: {str(e)}"
        )


@router.get("/me", response_model=UserPreferenceResponse)
async def get_my_preferences(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get current user's notification preferences"""
    try:
        service = PreferenceService(db)
        preferences = await service.get_user_preferences(current_user.id)
        
        if not preferences:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Preferences not found for current user"
            )
        
        return UserPreferenceResponse.from_orm(preferences)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving preferences: {str(e)}"
        )


@router.get("/user/{user_id}", response_model=UserPreferenceResponse)
async def get_user_preferences(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get preferences for a specific user (admin only)"""
    try:
        service = PreferenceService(db)
        preferences = await service.get_user_preferences(user_id)
        
        if not preferences:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Preferences not found for user"
            )
        
        return UserPreferenceResponse.from_orm(preferences)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving preferences: {str(e)}"
        )


@router.put("/me", response_model=UserPreferenceResponse)
async def update_my_preferences(
    preference_data: UserPreferenceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Update current user's notification preferences"""
    try:
        service = PreferenceService(db)
        updated = await service.update_preferences(current_user.id, preference_data)
        
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update preferences"
            )
        
        return UserPreferenceResponse.from_orm(updated)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating preferences: {str(e)}"
        )


@router.put("/user/{user_id}", response_model=UserPreferenceResponse)
async def update_user_preferences(
    user_id: int,
    preference_data: UserPreferenceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Update preferences for a specific user (admin only)"""
    try:
        service = PreferenceService(db)
        updated = await service.update_preferences(user_id, preference_data)
        
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update preferences"
            )
        
        return UserPreferenceResponse.from_orm(updated)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating preferences: {str(e)}"
        )


@router.put("/me/channel/{channel}", response_model=UserPreferenceResponse)
async def update_channel_preferences(
    channel: NotificationChannel,
    channel_update: ChannelPreferenceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Update current user's preferences for a specific notification channel"""
    try:
        service = PreferenceService(db)
        updated = await service.update_channel_preferences(
            current_user.id, 
            channel, 
            channel_update.enabled
        )
        
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update channel preferences"
            )
        
        return UserPreferenceResponse.from_orm(updated)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating channel preferences: {str(e)}"
        )


@router.put("/me/category/{category}", response_model=UserPreferenceResponse)
async def update_category_preferences(
    category: str,
    category_update: CategoryPreferenceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Update current user's preferences for a specific notification category"""
    try:
        service = PreferenceService(db)
        updated = await service.update_category_preferences(
            current_user.id, 
            category, 
            category_update.enabled
        )
        
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update category preferences"
            )
        
        return UserPreferenceResponse.from_orm(updated)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating category preferences: {str(e)}"
        )


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_preferences(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Delete current user's notification preferences"""
    try:
        service = PreferenceService(db)
        success = await service.delete_preferences(current_user.id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete preferences"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting preferences: {str(e)}"
        )


@router.delete("/user/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user_preferences(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Delete preferences for a specific user (admin only)"""
    try:
        service = PreferenceService(db)
        success = await service.delete_preferences(user_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete preferences"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting preferences: {str(e)}"
        )


@router.post("/me/reset", response_model=UserPreferenceResponse)
async def reset_my_preferences(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Reset current user's preferences to defaults"""
    try:
        service = PreferenceService(db)
        reset = await service.reset_preferences(current_user.id)
        
        if not reset:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to reset preferences"
            )
        
        return UserPreferenceResponse.from_orm(reset)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error resetting preferences: {str(e)}"
        )


@router.post("/check", response_model=PreferenceCheckResponse)
async def check_notification_permission(
    check_request: PreferenceCheckRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Check if a notification is allowed for current user"""
    try:
        service = PreferenceService(db)
        allowed = await service.check_notification_allowed(
            current_user.id,
            check_request.channel,
            check_request.category
        )
        
        return PreferenceCheckResponse(
            user_id=current_user.id,
            channel=check_request.channel,
            category=check_request.category,
            allowed=allowed
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error checking notification permission: {str(e)}"
        )


@router.post("/bulk/update", response_model=dict)
async def bulk_update_preferences(
    updates: List[BulkPreferenceUpdate],
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Bulk update multiple user preferences (admin only)"""
    try:
        service = PreferenceService(db)
        result = await service.bulk_update_preferences(updates)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error in bulk update: {str(e)}"
        )


@router.get("/stats/overview", response_model=UserPreferenceStats)
async def get_preference_stats(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get preference statistics (admin only)"""
    try:
        service = PreferenceService(db)
        stats = await service.get_preference_stats()
        return UserPreferenceStats(**stats)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving preference stats: {str(e)}"
        )


@router.get("/users/by-criteria", response_model=List[int])
async def get_users_by_preference_criteria(
    channel: Optional[NotificationChannel] = Query(None),
    category: Optional[str] = Query(None),
    enabled: Optional[bool] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get user IDs that match specific preference criteria (admin only)"""
    try:
        service = PreferenceService(db)
        user_ids = await service.get_users_by_preference_criteria(
            channel=channel,
            category=category,
            enabled=enabled
        )
        return user_ids
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting users by criteria: {str(e)}"
        )


@router.get("/schema", response_model=dict)
async def get_preference_schema(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get the preference configuration schema"""
    try:
        service = PreferenceService(db)
        schema = await service.get_preference_schema()
        return schema
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving preference schema: {str(e)}"
        )


@router.put("/me/quiet-hours", response_model=UserPreferenceResponse)
async def update_quiet_hours(
    quiet_hours: QuietHoursRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Update current user's quiet hours preferences"""
    try:
        service = PreferenceService(db)
        updated = await service.update_preferences(
            current_user.id,
            UserPreferenceUpdate(
                quiet_hours_enabled=quiet_hours.enabled,
                quiet_hours_start=quiet_hours.start_time,
                quiet_hours_end=quiet_hours.end_time
            )
        )
        
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update quiet hours"
            )
        
        return UserPreferenceResponse.from_orm(updated)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating quiet hours: {str(e)}"
        )
