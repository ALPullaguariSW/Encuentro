import logging
from typing import Dict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import require_admin
from ..services.compra_service import CompraService

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/limpiar-carritos-expirados")
async def limpiar_carritos_expirados(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Limpia carritos expirados y libera localidades. Solo administradores."""
    try:
        compra_service = CompraService(db)
        carritos_limpiados = await compra_service.limpiar_carritos_expirados()
        
        return {
            "message": f"Limpiados {carritos_limpiados} carritos expirados",
            "carritos_limpiados": carritos_limpiados
        }
        
    except Exception as e:
        logger.error(f"Error limpiando carritos expirados: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/estadisticas-sistema")
async def get_estadisticas_sistema(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Obtiene estadísticas generales del sistema. Solo administradores."""
    try:
        compra_service = CompraService(db)
        estadisticas = await compra_service.get_estadisticas_compras()
        
        return {
            "estadisticas": estadisticas,
            "timestamp": "2024-01-01T00:00:00Z"  # TODO: Usar datetime real
        }
        
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas del sistema: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/estadisticas-evento/{evento_id}")
async def get_estadisticas_evento(
    evento_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Obtiene estadísticas de compras para un evento específico. Solo administradores."""
    try:
        compra_service = CompraService(db)
        estadisticas = await compra_service.get_estadisticas_evento(evento_id)
        
        return {
            "evento_id": evento_id,
            "estadisticas": estadisticas
        }
        
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas del evento {evento_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.post("/reset-database")
async def reset_database(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Resetea la base de datos del microservicio. Solo administradores."""
    try:
        from ..database import reset_db
        await reset_db()
        
        return {
            "message": "Base de datos reseteada correctamente",
            "timestamp": "2024-01-01T00:00:00Z"  # TODO: Usar datetime real
        }
        
    except Exception as e:
        logger.error(f"Error reseteando base de datos: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.post("/seed-database")
async def seed_database(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Pobla la base de datos con datos de ejemplo. Solo administradores."""
    try:
        from ..database import seed_db
        await seed_db()
        
        return {
            "message": "Base de datos poblada con datos de ejemplo",
            "timestamp": "2024-01-01T00:00:00Z"  # TODO: Usar datetime real
        }
        
    except Exception as e:
        logger.error(f"Error poblando base de datos: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/database-stats")
async def get_database_stats(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Obtiene estadísticas de la base de datos. Solo administradores."""
    try:
        from ..database import get_db_stats
        stats = await get_db_stats()
        
        return {
            "database_stats": stats,
            "timestamp": "2024-01-01T00:00:00Z"  # TODO: Usar datetime real
        }
        
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas de BD: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.post("/sync-external-services")
async def sync_external_services(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Sincroniza datos con servicios externos. Solo administradores."""
    try:
        # TODO: Implementar sincronización con servicios externos
        return {
            "message": "Sincronización iniciada",
            "status": "en_proceso",
            "timestamp": "2024-01-01T00:00:00Z"  # TODO: Usar datetime real
        }
        
    except Exception as e:
        logger.error(f"Error sincronizando servicios externos: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/system-health")
async def get_system_health(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Obtiene el estado de salud completo del sistema. Solo administradores."""
    try:
        from ..database import health_check_db
        from ..dependencies import check_service_health
        from ..config import settings
        
        # Verificar base de datos
        db_health = await health_check_db()
        
        # Verificar servicios externos
        services_health = {}
        services = {
            "auth": settings.auth_service_url,
            "eventos": settings.eventos_service_url,
            "localidades": settings.localidades_service_url,
            "notificaciones": settings.notificaciones_service_url
        }
        
        for service_name, service_url in services.items():
            services_health[service_name] = await check_service_health(service_name, service_url)
        
        return {
            "system_health": {
                "database": db_health,
                "external_services": services_health,
                "overall_status": "healthy" if db_health["status"] == "healthy" else "unhealthy"
            },
            "timestamp": "2024-01-01T00:00:00Z"  # TODO: Usar datetime real
        }
        
    except Exception as e:
        logger.error(f"Error obteniendo salud del sistema: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")
