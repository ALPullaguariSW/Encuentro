"""
Database models for the notifications microservice
"""
from .notification import Notification
from .template import Template
from .user_preference import UserPreference

__all__ = ["Notification", "Template", "UserPreference"]
