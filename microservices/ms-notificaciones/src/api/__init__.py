"""
API module for the notifications microservice
"""

from . import health, notifications, templates, preferences

__all__ = [
    "health",
    "notifications", 
    "templates",
    "preferences"
]
