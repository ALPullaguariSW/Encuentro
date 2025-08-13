"""
User preference model for notification settings
"""
from sqlalchemy import Column, Integer, String, DateTime, Boolean, JSON, Enum
from sqlalchemy.sql import func
import enum

from ..core.database import Base


class NotificationChannel(str, enum.Enum):
    """Available notification channels"""
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    IN_APP = "in_app"


class PreferenceStatus(str, enum.Enum):
    """Status of preferences"""
    ENABLED = "enabled"
    DISABLED = "disabled"
    SCHEDULED = "scheduled"


class UserPreference(Base):
    """User preference model for notification settings"""
    __tablename__ = "user_preferences"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, unique=True, index=True)
    
    # Global preferences
    notifications_enabled = Column(Boolean, default=True)
    quiet_hours_enabled = Column(Boolean, default=False)
    quiet_hours_start = Column(String(5), nullable=True)  # Format: "22:00"
    quiet_hours_end = Column(String(5), nullable=True)    # Format: "08:00"
    timezone = Column(String(50), default="UTC")
    
    # Channel-specific preferences
    email_enabled = Column(Boolean, default=True)
    sms_enabled = Column(Boolean, default=False)
    push_enabled = Column(Boolean, default=True)
    in_app_enabled = Column(Boolean, default=True)
    
    # Category preferences
    category_preferences = Column(JSON, nullable=True)  # {"events": true, "promotions": false}
    
    # Frequency preferences
    email_frequency = Column(String(20), default="immediate")  # immediate, daily, weekly
    sms_frequency = Column(String(20), default="immediate")
    push_frequency = Column(String(20), default="immediate")
    
    # Language preferences
    language = Column(String(10), default="es")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<UserPreference(user_id={self.user_id}, notifications_enabled={self.notifications_enabled})>"
    
    @property
    def is_in_quiet_hours(self) -> bool:
        """Check if current time is within quiet hours"""
        if not self.quiet_hours_enabled:
            return False
        
        # This would need to be implemented with actual time checking
        # For now, return False
        return False
    
    def is_channel_enabled(self, channel: NotificationChannel) -> bool:
        """Check if a specific notification channel is enabled"""
        if not self.notifications_enabled:
            return False
        
        if self.is_in_quiet_hours and channel in [NotificationChannel.PUSH, NotificationChannel.SMS]:
            return False
        
        channel_map = {
            NotificationChannel.EMAIL: self.email_enabled,
            NotificationChannel.SMS: self.sms_enabled,
            NotificationChannel.PUSH: self.push_enabled,
            NotificationChannel.IN_APP: self.in_app_enabled
        }
        
        return channel_map.get(channel, False)
    
    def is_category_enabled(self, category: str) -> bool:
        """Check if notifications for a specific category are enabled"""
        if not self.notifications_enabled:
            return False
        
        if not self.category_preferences:
            return True
        
        return self.category_preferences.get(category, True)
