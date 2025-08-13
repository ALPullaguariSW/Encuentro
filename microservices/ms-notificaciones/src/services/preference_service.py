"""
Preference service for managing user notification preferences
"""
from typing import List, Optional, Dict, Any
from datetime import datetime, time
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_, or_, func
from sqlalchemy.orm import selectinload

from ..models.user_preference import UserPreference, NotificationChannel, PreferenceStatus
from ..schemas.user_preference import (
    UserPreferenceCreate, 
    UserPreferenceUpdate, 
    ChannelPreferenceUpdate,
    CategoryPreferenceUpdate,
    BulkPreferenceUpdate
)
from ..core.config import settings

logger = logging.getLogger(__name__)


class PreferenceService:
    """Service for managing user notification preferences"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_preferences(self, preference_data: UserPreferenceCreate) -> UserPreference:
        """Create user notification preferences"""
        try:
            preferences = UserPreference(**preference_data.dict())
            self.db.add(preferences)
            await self.db.commit()
            await self.db.refresh(preferences)
            logger.info(f"Preferences created for user: {preferences.user_id}")
            return preferences
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creating preferences: {e}")
            raise
    
    async def get_user_preferences(self, user_id: int) -> Optional[UserPreference]:
        """Get preferences for a specific user"""
        result = await self.db.execute(
            select(UserPreference).where(UserPreference.user_id == user_id)
        )
        return result.scalar_one_or_none()
    
    async def update_preferences(
        self, 
        user_id: int, 
        preference_data: UserPreferenceUpdate
    ) -> Optional[UserPreference]:
        """Update user preferences"""
        try:
            update_data = preference_data.dict(exclude_unset=True)
            update_data["updated_at"] = datetime.utcnow()
            
            await self.db.execute(
                update(UserPreference)
                .where(UserPreference.user_id == user_id)
                .values(**update_data)
            )
            await self.db.commit()
            
            # Return updated preferences
            return await self.get_user_preferences(user_id)
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error updating preferences: {e}")
            raise
    
    async def update_channel_preferences(
        self, 
        user_id: int, 
        channel: NotificationChannel,
        enabled: bool
    ) -> Optional[UserPreference]:
        """Update preferences for a specific notification channel"""
        try:
            channel_field = f"{channel.value}_enabled"
            if hasattr(UserPreference, channel_field):
                update_data = {
                    channel_field: enabled,
                    "updated_at": datetime.utcnow()
                }
                
                await self.db.execute(
                    update(UserPreference)
                    .where(UserPreference.user_id == user_id)
                    .values(**update_data)
                )
                await self.db.commit()
                
                logger.info(f"Updated {channel.value} preferences for user {user_id}")
                return await self.get_user_preferences(user_id)
            else:
                logger.error(f"Invalid channel: {channel.value}")
                return None
                
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error updating channel preferences: {e}")
            raise
    
    async def update_category_preferences(
        self, 
        user_id: int, 
        category: str,
        enabled: bool
    ) -> Optional[UserPreference]:
        """Update preferences for a specific notification category"""
        try:
            preferences = await self.get_user_preferences(user_id)
            if not preferences:
                return None
            
            enabled_categories = preferences.enabled_categories or []
            
            if enabled and category not in enabled_categories:
                enabled_categories.append(category)
            elif not enabled and category in enabled_categories:
                enabled_categories.remove(category)
            
            update_data = {
                "enabled_categories": enabled_categories,
                "updated_at": datetime.utcnow()
            }
            
            await self.db.execute(
                update(UserPreference)
                .where(UserPreference.user_id == user_id)
                .values(**update_data)
            )
            await self.db.commit()
            
            logger.info(f"Updated category {category} preferences for user {user_id}")
            return await self.get_user_preferences(user_id)
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error updating category preferences: {e}")
            raise
    
    async def delete_preferences(self, user_id: int) -> bool:
        """Delete user preferences"""
        try:
            await self.db.execute(
                update(UserPreference)
                .where(UserPreference.user_id == user_id)
                .values(
                    status=PreferenceStatus.DELETED,
                    updated_at=datetime.utcnow()
                )
            )
            await self.db.commit()
            logger.info(f"Preferences deleted for user {user_id}")
            return True
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error deleting preferences: {e}")
            return False
    
    async def reset_preferences(self, user_id: int) -> Optional[UserPreference]:
        """Reset user preferences to defaults"""
        try:
            default_preferences = {
                "enabled": True,
                "quiet_hours_enabled": False,
                "quiet_hours_start": time(22, 0),  # 10:00 PM
                "quiet_hours_end": time(8, 0),     # 8:00 AM
                "email_enabled": True,
                "sms_enabled": True,
                "push_enabled": True,
                "in_app_enabled": True,
                "enabled_categories": ["general", "events", "promotions"],
                "frequency": "immediate",
                "language": "es",
                "updated_at": datetime.utcnow()
            }
            
            await self.db.execute(
                update(UserPreference)
                .where(UserPreference.user_id == user_id)
                .values(**default_preferences)
            )
            await self.db.commit()
            
            logger.info(f"Preferences reset for user {user_id}")
            return await self.get_user_preferences(user_id)
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error resetting preferences: {e}")
            raise
    
    async def get_users_by_preference_criteria(
        self,
        channel: Optional[NotificationChannel] = None,
        category: Optional[str] = None,
        enabled: Optional[bool] = None
    ) -> List[int]:
        """Get user IDs that match specific preference criteria"""
        try:
            query = select(UserPreference.user_id)
            
            if channel is not None:
                channel_field = f"{channel.value}_enabled"
                if hasattr(UserPreference, channel_field):
                    query = query.where(getattr(UserPreference, channel_field) == True)
            
            if category is not None:
                query = query.where(UserPreference.enabled_categories.contains([category]))
            
            if enabled is not None:
                query = query.where(UserPreference.enabled == enabled)
            
            # Only active preferences
            query = query.where(UserPreference.status == PreferenceStatus.ACTIVE)
            
            result = await self.db.execute(query)
            user_ids = result.scalars().all()
            return list(user_ids)
            
        except Exception as e:
            logger.error(f"Error getting users by preference criteria: {e}")
            return []
    
    async def check_notification_allowed(
        self, 
        user_id: int, 
        channel: NotificationChannel,
        category: str
    ) -> bool:
        """Check if a notification is allowed for a user"""
        try:
            preferences = await self.get_user_preferences(user_id)
            if not preferences or not preferences.enabled:
                return False
            
            # Check quiet hours
            if preferences.quiet_hours_enabled:
                now = datetime.utcnow().time()
                if preferences.quiet_hours_start <= now <= preferences.quiet_hours_end:
                    return False
            
            # Check channel preferences
            channel_field = f"{channel.value}_enabled"
            if hasattr(preferences, channel_field) and not getattr(preferences, channel_field, True):
                return False
            
            # Check category preferences
            if category and category not in (preferences.enabled_categories or []):
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking notification allowance: {e}")
            return False
    
    async def get_preference_stats(self) -> Dict[str, Any]:
        """Get preference statistics"""
        try:
            # Count by status
            status_counts = {}
            for status in PreferenceStatus:
                result = await self.db.execute(
                    select(func.count(UserPreference.user_id))
                    .where(UserPreference.status == status)
                )
                status_counts[status.value] = result.scalar()
            
            # Count by channel preferences
            channel_counts = {}
            for channel in NotificationChannel:
                channel_field = f"{channel.value}_enabled"
                if hasattr(UserPreference, channel_field):
                    result = await self.db.execute(
                        select(func.count(UserPreference.user_id))
                        .where(
                            and_(
                                getattr(UserPreference, channel_field) == True,
                                UserPreference.status == PreferenceStatus.ACTIVE
                            )
                        )
                    )
                    channel_counts[channel.value] = result.scalar()
            
            # Total active preferences
            total_active = await self.db.execute(
                select(func.count(UserPreference.user_id))
                .where(UserPreference.status == PreferenceStatus.ACTIVE)
            )
            total_active_count = total_active.scalar()
            
            return {
                "total_active": total_active_count,
                "by_status": status_counts,
                "by_channel": channel_counts
            }
            
        except Exception as e:
            logger.error(f"Error getting preference stats: {e}")
            return {}
    
    async def bulk_update_preferences(
        self, 
        updates: List[BulkPreferenceUpdate]
    ) -> Dict[str, int]:
        """Bulk update multiple user preferences"""
        try:
            success_count = 0
            error_count = 0
            
            for update_data in updates:
                try:
                    if await self.update_preferences(update_data.user_id, update_data.preferences):
                        success_count += 1
                    else:
                        error_count += 1
                except Exception as e:
                    logger.error(f"Error updating preferences for user {update_data.user_id}: {e}")
                    error_count += 1
            
            logger.info(f"Bulk update completed: {success_count} successful, {error_count} errors")
            return {
                "successful": success_count,
                "errors": error_count,
                "total": len(updates)
            }
            
        except Exception as e:
            logger.error(f"Error in bulk update: {e}")
            return {"successful": 0, "errors": len(updates), "total": len(updates)}
    
    async def get_preference_schema(self) -> Dict[str, Any]:
        """Get the preference configuration schema"""
        return {
            "channels": [channel.value for channel in NotificationChannel],
            "categories": ["general", "events", "promotions", "security", "billing"],
            "frequencies": ["immediate", "hourly", "daily", "weekly"],
            "languages": ["es", "en", "fr", "pt"],
            "defaults": {
                "enabled": True,
                "quiet_hours_enabled": False,
                "quiet_hours_start": "22:00",
                "quiet_hours_end": "08:00",
                "email_enabled": True,
                "sms_enabled": True,
                "push_enabled": True,
                "in_app_enabled": True,
                "enabled_categories": ["general", "events", "promotions"],
                "frequency": "immediate",
                "language": "es"
            }
        }
