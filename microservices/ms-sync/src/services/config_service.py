"""
Configuration service for managing dynamic configuration
"""
from typing import Dict, Any, Optional, List
import json
import os
import logging
from pathlib import Path

from ..core.config import settings

logger = logging.getLogger(__name__)


class ConfigService:
    """Service for managing dynamic configuration"""
    
    def __init__(self, config_file: str = "sync_config.json"):
        self.config_file = Path(config_file)
        self.config = self._load_default_config()
        self._load_config()
    
    def _load_default_config(self) -> Dict[str, Any]:
        """Load default configuration"""
        return {
            "sync": {
                "interval_minutes": 5,
                "batch_size": 100,
                "max_retries": 3,
                "retry_delay_seconds": 60
            },
            "services": {
                "users": {
                    "enabled": True,
                    "interval_minutes": 10,
                    "priority": "high"
                },
                "events": {
                    "enabled": True,
                    "interval_minutes": 5,
                    "priority": "high"
                },
                "venues": {
                    "enabled": True,
                    "interval_minutes": 15,
                    "priority": "medium"
                },
                "purchases": {
                    "enabled": True,
                    "interval_minutes": 2,
                    "priority": "critical"
                },
                "notifications": {
                    "enabled": True,
                    "interval_minutes": 1,
                    "priority": "high"
                }
            },
            "monitoring": {
                "metrics_enabled": True,
                "log_level": "INFO",
                "health_check_interval": 30
            },
            "notifications": {
                "email_enabled": False,
                "webhook_enabled": False,
                "webhook_url": None
            }
        }
    
    def _load_config(self):
        """Load configuration from file"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r') as f:
                    file_config = json.load(f)
                    self._merge_config(file_config)
                    logger.info(f"Configuration loaded from {self.config_file}")
            else:
                logger.info("No configuration file found, using defaults")
                self._save_config()
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
    
    def _save_config(self):
        """Save configuration to file"""
        try:
            # Ensure directory exists
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
            
            logger.info(f"Configuration saved to {self.config_file}")
        except Exception as e:
            logger.error(f"Error saving configuration: {e}")
    
    def _merge_config(self, new_config: Dict[str, Any]):
        """Merge new configuration with existing"""
        def merge_dicts(d1: Dict[str, Any], d2: Dict[str, Any]) -> Dict[str, Any]:
            result = d1.copy()
            for key, value in d2.items():
                if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                    result[key] = merge_dicts(result[key], value)
                else:
                    result[key] = value
            return result
        
        self.config = merge_dicts(self.config, new_config)
    
    def get_config(self, section: Optional[str] = None) -> Dict[str, Any]:
        """Get configuration or specific section"""
        if section:
            return self.config.get(section, {})
        return self.config
    
    def update_config(self, updates: Dict[str, Any]):
        """Update configuration with new values"""
        try:
            self._merge_config(updates)
            self._save_config()
            logger.info("Configuration updated successfully")
        except Exception as e:
            logger.error(f"Error updating configuration: {e}")
            raise
    
    def update_service_config(self, service_name: str, config: Dict[str, Any]):
        """Update configuration for a specific service"""
        try:
            if "services" not in self.config:
                self.config["services"] = {}
            
            if service_name not in self.config["services"]:
                self.config["services"][service_name] = {}
            
            self.config["services"][service_name].update(config)
            self._save_config()
            logger.info(f"Service configuration updated for {service_name}")
        except Exception as e:
            logger.error(f"Error updating service configuration: {e}")
            raise
    
    def enable_service_sync(self, service_name: str, enabled: bool = True):
        """Enable or disable sync for a specific service"""
        try:
            if "services" not in self.config:
                self.config["services"] = {}
            
            if service_name not in self.config["services"]:
                self.config["services"][service_name] = {}
            
            self.config["services"][service_name]["enabled"] = enabled
            self._save_config()
            
            status = "enabled" if enabled else "disabled"
            logger.info(f"Service sync {status} for {service_name}")
        except Exception as e:
            logger.error(f"Error updating service sync status: {e}")
            raise
    
    def get_service_sync_status(self, service_name: str) -> Dict[str, Any]:
        """Get sync status for a specific service"""
        try:
            if "services" not in self.config:
                return {"enabled": False, "error": "No services configured"}
            
            service_config = self.config["services"].get(service_name, {})
            return {
                "enabled": service_config.get("enabled", False),
                "interval_minutes": service_config.get("interval_minutes", 5),
                "priority": service_config.get("priority", "medium"),
                "last_sync": None  # This would come from the sync service
            }
        except Exception as e:
            logger.error(f"Error getting service sync status: {e}")
            return {"enabled": False, "error": str(e)}
    
    def validate_config(self) -> Dict[str, Any]:
        """Validate current configuration"""
        try:
            validation_result = {
                "valid": True,
                "errors": [],
                "warnings": []
            }
            
            # Check required sections
            required_sections = ["sync", "services", "monitoring"]
            for section in required_sections:
                if section not in self.config:
                    validation_result["errors"].append(f"Missing required section: {section}")
            
            # Check sync configuration
            if "sync" in self.config:
                sync_config = self.config["sync"]
                if sync_config.get("interval_minutes", 0) <= 0:
                    validation_result["errors"].append("Sync interval must be greater than 0")
                if sync_config.get("batch_size", 0) <= 0:
                    validation_result["errors"].append("Batch size must be greater than 0")
                if sync_config.get("max_retries", 0) < 0:
                    validation_result["errors"].append("Max retries must be non-negative")
            
            # Check services configuration
            if "services" in self.config:
                services = self.config["services"]
                required_services = ["users", "events", "venues", "purchases", "notifications"]
                
                for service in required_services:
                    if service not in services:
                        validation_result["warnings"].append(f"Service {service} not configured")
                    elif not services[service].get("enabled", False):
                        validation_result["warnings"].append(f"Service {service} is disabled")
            
            # Check for errors
            if validation_result["errors"]:
                validation_result["valid"] = False
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Error validating configuration: {e}")
            return {"valid": False, "errors": [str(e)], "warnings": []}
    
    def reset_config(self):
        """Reset configuration to defaults"""
        try:
            self.config = self._load_default_config()
            self._save_config()
            logger.info("Configuration reset to defaults")
        except Exception as e:
            logger.error(f"Error resetting configuration: {e}")
            raise
    
    def export_config(self, format: str = "json") -> str:
        """Export configuration in specified format"""
        try:
            if format.lower() == "json":
                return json.dumps(self.config, indent=2)
            else:
                raise ValueError(f"Unsupported format: {format}")
        except Exception as e:
            logger.error(f"Error exporting configuration: {e}")
            raise
    
    def import_config(self, config_data: str, format: str = "json"):
        """Import configuration from string"""
        try:
            if format.lower() == "json":
                new_config = json.loads(config_data)
                self._merge_config(new_config)
                self._save_config()
                logger.info("Configuration imported successfully")
            else:
                raise ValueError(f"Unsupported format: {format}")
        except Exception as e:
            logger.error(f"Error importing configuration: {e}")
            raise
    
    def get_config_schema(self) -> Dict[str, Any]:
        """Get configuration schema"""
        return {
            "sync": {
                "interval_minutes": {"type": "integer", "min": 1, "description": "Default sync interval in minutes"},
                "batch_size": {"type": "integer", "min": 1, "description": "Default batch size for sync operations"},
                "max_retries": {"type": "integer", "min": 0, "description": "Maximum retry attempts for failed syncs"},
                "retry_delay_seconds": {"type": "integer", "min": 1, "description": "Delay between retry attempts"}
            },
            "services": {
                "users": {
                    "enabled": {"type": "boolean", "description": "Enable user synchronization"},
                    "interval_minutes": {"type": "integer", "min": 1, "description": "Sync interval for users"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high", "critical"], "description": "Sync priority"}
                },
                "events": {
                    "enabled": {"type": "boolean", "description": "Enable event synchronization"},
                    "interval_minutes": {"type": "integer", "min": 1, "description": "Sync interval for events"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high", "critical"], "description": "Sync priority"}
                },
                "venues": {
                    "enabled": {"type": "boolean", "description": "Enable venue synchronization"},
                    "interval_minutes": {"type": "integer", "min": 1, "description": "Sync interval for venues"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high", "critical"], "description": "Sync priority"}
                },
                "purchases": {
                    "enabled": {"type": "boolean", "description": "Enable purchase synchronization"},
                    "interval_minutes": {"type": "integer", "min": 1, "description": "Sync interval for purchases"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high", "critical"], "description": "Sync priority"}
                },
                "notifications": {
                    "enabled": {"type": "boolean", "description": "Enable notification synchronization"},
                    "interval_minutes": {"type": "integer", "min": 1, "description": "Sync interval for notifications"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high", "critical"], "description": "Sync priority"}
                }
            },
            "monitoring": {
                "metrics_enabled": {"type": "boolean", "description": "Enable metrics collection"},
                "log_level": {"type": "string", "enum": ["DEBUG", "INFO", "WARNING", "ERROR"], "description": "Logging level"},
                "health_check_interval": {"type": "integer", "min": 1, "description": "Health check interval in seconds"}
            },
            "notifications": {
                "email_enabled": {"type": "boolean", "description": "Enable email notifications"},
                "webhook_enabled": {"type": "boolean", "description": "Enable webhook notifications"},
                "webhook_url": {"type": "string", "format": "uri", "description": "Webhook URL for notifications"}
            }
        }
    
    def list_config_sections(self) -> List[str]:
        """List available configuration sections"""
        return list(self.config.keys())
    
    def list_configured_services(self) -> List[str]:
        """List configured services"""
        if "services" in self.config:
            return list(self.config["services"].keys())
        return []
