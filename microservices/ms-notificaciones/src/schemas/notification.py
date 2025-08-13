"""
Notification schemas for API requests and responses
"""
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, EmailStr

from ..models.notification import NotificationType, NotificationStatus, NotificationPriority


class NotificationBase(BaseModel):
    """Base notification schema"""
    type: NotificationType
    title: str = Field(..., min_length=1, max_length=255)
    message: str = Field(..., min_length=1)
    priority: NotificationPriority = NotificationPriority.NORMAL
    user_id: int = Field(..., gt=0)
    
    # Optional recipient information
    recipient_email: Optional[EmailStr] = None
    recipient_phone: Optional[str] = Field(None, max_length=20)
    recipient_device_token: Optional[str] = Field(None, max_length=500)
    
    # Template information
    template_id: Optional[int] = None
    template_data: Optional[Dict[str, Any]] = None
    
    # Metadata
    notification_metadata: Optional[Dict[str, Any]] = None


class NotificationCreate(NotificationBase):
    """Schema for creating a notification"""
    pass


class NotificationUpdate(BaseModel):
    """Schema for updating a notification"""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    message: Optional[str] = Field(None, min_length=1)
    priority: Optional[NotificationPriority] = None
    status: Optional[NotificationStatus] = None
    recipient_email: Optional[EmailStr] = None
    recipient_phone: Optional[str] = Field(None, max_length=20)
    recipient_device_token: Optional[str] = Field(None, max_length=500)
    template_data: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None


class NotificationResponse(NotificationBase):
    """Schema for notification response"""
    id: int
    status: NotificationStatus
    retry_count: int
    max_retries: int
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    next_retry_at: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class NotificationListResponse(BaseModel):
    """Schema for notification list response"""
    notifications: List[NotificationResponse]
    total: int
    page: int
    size: int
    pages: int


class NotificationBulkCreate(BaseModel):
    """Schema for creating multiple notifications"""
    notifications: List[NotificationCreate] = Field(..., min_items=1, max_items=100)


class NotificationBulkResponse(BaseModel):
    """Schema for bulk notification response"""
    created: int
    failed: int
    errors: List[Dict[str, Any]] = []


class NotificationStats(BaseModel):
    """Schema for notification statistics"""
    total: int
    pending: int
    sent: int
    failed: int
    cancelled: int
    by_type: Dict[str, int]
    by_priority: Dict[str, int]
