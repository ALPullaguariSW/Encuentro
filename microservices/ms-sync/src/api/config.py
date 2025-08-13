"""
API endpoints for configuration management
"""
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, status, Query
import logging

from ..services.config_service import ConfigService

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize config service
config_service = ConfigService()


@router.get("/")
async def get_configuration(section: Optional[str] = Query(None)):
    """Get full configuration or specific section"""
    try:
        config = config_service.get_config(section)
        return {
            "section": section or "full",
            "configuration": config,
            "timestamp": "2024-01-01T00:00:00Z"
        }
    except Exception as e:
        logger.error(f"Error getting configuration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get configuration: {str(e)}"
        )


@router.put("/")
async def update_configuration(updates: Dict[str, Any]):
    """Update configuration with new values"""
    try:
        config_service.update_config(updates)
        return {
            "message": "Configuration updated successfully",
            "updated_sections": list(updates.keys()),
            "timestamp": "2024-01-01T00:00:00Z"
        }
    except Exception as e:
        logger.error(f"Error updating configuration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update configuration: {str(e)}"
        )


@router.put("/services/{service_name}")
async def update_service_configuration(
    service_name: str,
    config: Dict[str, Any]
):
    """Update configuration for a specific service"""
    try:
        config_service.update_service_config(service_name, config)
        return {
            "message": f"Service configuration updated for {service_name}",
            "service": service_name,
            "updated_config": config,
            "timestamp": "2024-01-01T00:00:00Z"
        }
    except Exception as e:
        logger.error(f"Error updating service configuration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update service configuration: {str(e)}"
        )


@router.put("/services/{service_name}/enable")
async def enable_service_sync(
    service_name: str,
    enabled: bool = Query(True)
):
    """Enable or disable sync for a specific service"""
    try:
        config_service.enable_service_sync(service_name, enabled)
        status = "enabled" if enabled else "disabled"
        return {
            "message": f"Service sync {status} for {service_name}",
            "service": service_name,
            "enabled": enabled,
            "timestamp": "2024-01-01T00:00:00Z"
        }
    except Exception as e:
        logger.error(f"Error updating service sync status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update service sync status: {str(e)}"
        )


@router.get("/services/{service_name}/status")
async def get_service_sync_status(service_name: str):
    """Get sync status for a specific service"""
    try:
        status_info = config_service.get_service_sync_status(service_name)
        return {
            "service": service_name,
            "status": status_info,
            "timestamp": "2024-01-01T00:00:00Z"
        }
    except Exception as e:
        logger.error(f"Error getting service sync status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get service sync status: {str(e)}"
        )


@router.post("/validate")
async def validate_configuration():
    """Validate current configuration"""
    try:
        validation = config_service.validate_config()
        return {
            "validation_result": validation,
            "timestamp": "2024-01-01T00:00:00Z"
        }
    except Exception as e:
        logger.error(f"Error validating configuration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to validate configuration: {str(e)}"
        )


@router.post("/reset")
async def reset_configuration():
    """Reset configuration to defaults"""
    try:
        config_service.reset_config()
        return {
            "message": "Configuration reset to defaults successfully",
            "timestamp": "2024-01-01T00:00:00Z"
        }
    except Exception as e:
        logger.error(f"Error resetting configuration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reset configuration: {str(e)}"
        )


@router.get("/export")
async def export_configuration(format: str = Query("json", regex="^(json)$")):
    """Export configuration in specified format"""
    try:
        exported_config = config_service.export_config(format)
        return {
            "format": format,
            "configuration": exported_config,
            "timestamp": "2024-01-01T00:00:00Z"
        }
    except Exception as e:
        logger.error(f"Error exporting configuration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export configuration: {str(e)}"
        )


@router.post("/import")
async def import_configuration(
    config_data: str,
    format: str = Query("json", regex="^(json)$")
):
    """Import configuration from string"""
    try:
        config_service.import_config(config_data, format)
        return {
            "message": "Configuration imported successfully",
            "format": format,
            "timestamp": "2024-01-01T00:00:00Z"
        }
    except Exception as e:
        logger.error(f"Error importing configuration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to import configuration: {str(e)}"
        )


@router.get("/schema")
async def get_configuration_schema():
    """Get configuration schema"""
    try:
        schema = config_service.get_config_schema()
        return {
            "schema": schema,
            "timestamp": "2024-01-01T00:00:00Z"
        }
    except Exception as e:
        logger.error(f"Error getting configuration schema: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get configuration schema: {str(e)}"
        )


@router.get("/sections")
async def list_configuration_sections():
    """List available configuration sections"""
    try:
        sections = config_service.list_config_sections()
        return {
            "sections": sections,
            "count": len(sections),
            "timestamp": "2024-01-01T00:00:00Z"
        }
    except Exception as e:
        logger.error(f"Error listing configuration sections: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list configuration sections: {str(e)}"
        )


@router.get("/services")
async def list_configured_services():
    """List configured services"""
    try:
        services = config_service.list_configured_services()
        return {
            "services": services,
            "count": len(services),
            "timestamp": "2024-01-01T00:00:00Z"
        }
    except Exception as e:
        logger.error(f"Error listing configured services: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list configured services: {str(e)}"
        )


@router.get("/info")
async def get_configuration_info():
    """Get configuration information and metadata"""
    try:
        sections = config_service.list_config_sections()
        services = config_service.list_configured_services()
        validation = config_service.validate_config()
        
        return {
            "info": {
                "total_sections": len(sections),
                "total_services": len(services),
                "validation_status": validation["valid"],
                "validation_errors": len(validation.get("errors", [])),
                "validation_warnings": len(validation.get("warnings", [])),
                "config_file": str(config_service.config_file),
                "config_file_exists": config_service.config_file.exists()
            },
            "sections": sections,
            "services": services,
            "validation": validation,
            "timestamp": "2024-01-01T00:00:00Z"
        }
    except Exception as e:
        logger.error(f"Error getting configuration info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get configuration info: {str(e)}"
        )
