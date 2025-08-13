"""
Router para tareas administrativas del microservicio de localidades.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import require_admin
from ..services.localidad_service import LocalidadService

router = APIRouter()


@router.post("/limpiar-reservas-expiradas")
async def limpiar_reservas_expiradas(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Limpia reservas expiradas y libera localidades. Solo administradores."""
    try:
        localidad_service = LocalidadService(db)
        localidades_liberadas = await localidad_service.limpiar_reservas_expiradas()
        
        return {
            "message": f"Limpiadas {localidades_liberadas} reservas expiradas",
            "localidades_liberadas": localidades_liberadas
        }
        
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/estadisticas-sistema")
async def get_estadisticas_sistema(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Obtiene estadísticas del sistema. Solo administradores."""
    try:
        # TODO: Implementar estadísticas del sistema
        return {
            "total_venues": 0,
            "total_salas": 0,
            "total_localidades": 0,
            "reservas_activas": 0,
            "reservas_expiradas": 0
        }
        
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
