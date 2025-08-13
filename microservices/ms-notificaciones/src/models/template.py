"""
Template model for notification templates
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, JSON, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from ..core.database import Base


class TemplateType(str, enum.Enum):
    """Types of templates"""
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    IN_APP = "in_app"


class TemplateStatus(str, enum.Enum):
    """Status of templates"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    DRAFT = "draft"


class Template(Base):
    """Template model for notification templates"""
    __tablename__ = "templates"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, unique=True, index=True)
    type = Column(Enum(TemplateType), nullable=False)
    status = Column(Enum(TemplateStatus), default=TemplateStatus.ACTIVE)
    
    # Template content
    subject = Column(String(255), nullable=True)  # For email templates
    title = Column(String(255), nullable=True)    # For push/in-app templates
    content = Column(Text, nullable=False)
    
    # Template variables
    variables = Column(JSON, nullable=True)  # List of required variables
    default_values = Column(JSON, nullable=True)  # Default values for variables
    
    # Metadata
    description = Column(Text, nullable=True)
    category = Column(String(100), nullable=True)
    tags = Column(JSON, nullable=True)  # List of tags
    
    # Versioning
    version = Column(String(20), default="1.0.0")
    is_latest = Column(Boolean, default=True)
    
    # Usage tracking
    usage_count = Column(Integer, default=0)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    notifications = relationship("Notification", back_populates="template")
    
    def __repr__(self):
        return f"<Template(id={self.id}, name={self.name}, type={self.type})>"
    
    @property
    def is_active(self) -> bool:
        """Check if template is active"""
        return self.status == TemplateStatus.ACTIVE
    
    @property
    def is_email_template(self) -> bool:
        """Check if template is for email"""
        return self.type == TemplateType.EMAIL
    
    @property
    def is_sms_template(self) -> bool:
        """Check if template is for SMS"""
        return self.type == TemplateType.SMS
    
    @property
    def is_push_template(self) -> bool:
        """Check if template is for push notifications"""
        return self.type == TemplateType.PUSH
    
    def increment_usage(self):
        """Increment usage count and update last used timestamp"""
        self.usage_count += 1
        self.last_used_at = func.now()
