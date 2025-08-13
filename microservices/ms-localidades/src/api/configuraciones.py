"""
Router para la gestión de configuraciones de localidades.
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import require_admin
from ..services.localidad_service import LocalidadService
from ..schemas import ConfiguracionLocalidadResponse, ConfiguracionLocalidadCreate

router = APIRouter()


@router.get("/", response_model=List[ConfiguracionLocalidadResponse])
async def list_configuraciones(
    evento_id: int = Query(..., description="ID del evento"),
    db: AsyncSession = Depends(get_db)
):
    """Lista configuraciones de localidades para un evento."""
    try:
        # TODO: Implementar listado de configuraciones
        return []
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/", response_model=ConfiguracionLocalidadResponse, status_code=status.HTTP_201_CREATED)
async def create_configuracion(
    config_data: ConfiguracionLocalidadCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Crea una nueva configuración. Solo administradores."""
    try:
        localidad_service = LocalidadService(db)
        config = await localidad_service.create_configuracion(config_data)
        return ConfiguracionLocalidadResponse.from_orm(config)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
