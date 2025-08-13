"""
Notification service for handling notification operations
"""
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import httpx
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_, or_
from sqlalchemy.orm import selectinload
import asyncio

from ..models.notification import Notification, NotificationStatus, NotificationPriority
from ..models.template import Template
from ..models.user_preference import UserPreference
from ..schemas.notification import NotificationCreate, NotificationUpdate, NotificationBulkCreate
from ..core.config import settings

logger = logging.getLogger(__name__)


class NotificationService:
    """Service for managing notifications"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_notification(self, notification_data: NotificationCreate) -> Notification:
        """Create a new notification"""
        try:
            notification = Notification(**notification_data.dict())
            self.db.add(notification)
            await self.db.commit()
            await self.db.refresh(notification)
            logger.info(f"Notification created: {notification.id}")
            return notification
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creating notification: {e}")
            raise
    
    async def get_notification(self, notification_id: int) -> Optional[Notification]:
        """Get notification by ID"""
        result = await self.db.execute(
            select(Notification).where(Notification.id == notification_id)
        )
        return result.scalar_one_or_none()
    
    async def get_user_notifications(
        self, 
        user_id: int, 
        limit: int = 50, 
        offset: int = 0,
        status: Optional[NotificationStatus] = None
    ) -> List[Notification]:
        """Get notifications for a specific user"""
        query = select(Notification).where(Notification.recipient_id == user_id)
        
        if status:
            query = query.where(Notification.status == status)
        
        query = query.order_by(Notification.created_at.desc())
        query = query.offset(offset).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def update_notification_status(
        self,
        notification_id: int,
        status: NotificationStatus,
        notification_metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[Notification]:
        """Update notification status"""
        try:
            update_data = {"status": status, "updated_at": datetime.utcnow()}
            if notification_metadata:
                update_data["notification_metadata"] = notification_metadata
            
            await self.db.execute(
                update(Notification)
                .where(Notification.id == notification_id)
                .values(**update_data)
            )
            await self.db.commit()
            
            # Return updated notification
            return await self.get_notification(notification_id)
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error updating notification status: {e}")
            raise
    
    async def send_notification(self, notification_id: int) -> bool:
        """Send a notification through appropriate channels"""
        try:
            notification = await self.get_notification(notification_id)
            if not notification:
                return False
            
            # Get user preferences
            user_prefs = await self._get_user_preferences(notification.recipient_id)
            if not user_prefs or not user_prefs.enabled:
                logger.info(f"User {notification.recipient_id} has notifications disabled")
                return False
            
            # Check if notification is allowed based on preferences
            if not await self._check_notification_allowed(notification, user_prefs):
                logger.info(f"Notification not allowed for user {notification.recipient_id}")
                return False
            
            # Send through enabled channels
            success = await self._send_through_channels(notification, user_prefs)
            
            if success:
                await self.update_notification_status(
                    notification_id, 
                    NotificationStatus.SENT,
                    {"sent_at": datetime.utcnow().isoformat()}
                )
                logger.info(f"Notification {notification_id} sent successfully")
            else:
                await self.update_notification_status(
                    notification_id, 
                    NotificationStatus.FAILED,
                    {"failed_at": datetime.utcnow().isoformat()}
                )
                logger.error(f"Failed to send notification {notification_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error sending notification {notification_id}: {e}")
            await self.update_notification_status(
                notification_id, 
                NotificationStatus.FAILED,
                {"error": str(e)}
            )
            return False
    
    async def retry_failed_notifications(self, max_retries: int = 3) -> int:
        """Retry all failed notifications up to max_retries"""
        try:
            # Get failed notifications that haven't exceeded max retries
            result = await self.db.execute(
                select(Notification).where(
                    and_(
                        Notification.status == NotificationStatus.FAILED,
                        Notification.retry_count < max_retries
                    )
                )
            )
            failed_notifications = result.scalars().all()
            
            success_count = 0
            for notification in failed_notifications:
                if await self.send_notification(notification.id):
                    success_count += 1
            
            logger.info(f"Retried {len(failed_notifications)} notifications, {success_count} successful")
            return success_count
            
        except Exception as e:
            logger.error(f"Error retrying failed notifications: {e}")
            return 0
    
    async def create_bulk_notifications(
        self, 
        notifications_data: List[NotificationCreate]
    ) -> List[Notification]:
        """Create multiple notifications in bulk"""
        try:
            notifications = []
            for data in notifications_data:
                notification = Notification(**data.dict())
                notifications.append(notification)
            
            self.db.add_all(notifications)
            await self.db.commit()
            
            # Refresh all notifications
            for notification in notifications:
                await self.db.refresh(notification)
            
            logger.info(f"Created {len(notifications)} notifications in bulk")
            return notifications
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creating bulk notifications: {e}")
            raise
    
    async def get_notification_stats(self, user_id: Optional[int] = None) -> Dict[str, Any]:
        """Get notification statistics"""
        try:
            base_query = select(Notification)
            if user_id:
                base_query = base_query.where(Notification.recipient_id == user_id)
            
            # Count by status
            status_counts = {}
            for status in NotificationStatus:
                result = await self.db.execute(
                    base_query.where(Notification.status == status)
                )
                status_counts[status.value] = len(result.scalars().all())
            
            # Count by priority
            priority_counts = {}
            for priority in NotificationPriority:
                result = await self.db.execute(
                    base_query.where(Notification.priority == priority)
                )
                priority_counts[priority.value] = len(result.scalars().all())
            
            # Total count
            total_result = await self.db.execute(base_query)
            total_count = len(total_result.scalars().all())
            
            return {
                "total": total_count,
                "by_status": status_counts,
                "by_priority": priority_counts
            }
            
        except Exception as e:
            logger.error(f"Error getting notification stats: {e}")
            return {}
    
    async def _get_user_preferences(self, user_id: int) -> Optional[UserPreference]:
        """Get user notification preferences"""
        result = await self.db.execute(
            select(UserPreference).where(UserPreference.user_id == user_id)
        )
        return result.scalar_one_or_none()
    
    async def _check_notification_allowed(
        self, 
        notification: Notification, 
        user_prefs: UserPreference
    ) -> bool:
        """Check if notification is allowed based on user preferences"""
        # Check quiet hours
        if user_prefs.quiet_hours_enabled:
            now = datetime.utcnow().time()
            if user_prefs.quiet_hours_start <= now <= user_prefs.quiet_hours_end:
                return False
        
        # Check channel preferences
        if notification.channel and not getattr(user_prefs, f"{notification.channel}_enabled", True):
            return False
        
        # Check category preferences
        if notification.category and notification.category not in user_prefs.enabled_categories:
            return False
        
        return True
    
    async def _send_through_channels(
        self, 
        notification: Notification, 
        user_prefs: UserPreference
    ) -> bool:
        """Send notification through enabled channels"""
        try:
            # This would integrate with actual notification providers
            # For now, we'll simulate success
            logger.info(f"Sending notification {notification.id} through channels")
            
            # Simulate sending delay
            await asyncio.sleep(0.1)
            
            return True
            
        except Exception as e:
            logger.error(f"Error sending through channels: {e}")
            return False
