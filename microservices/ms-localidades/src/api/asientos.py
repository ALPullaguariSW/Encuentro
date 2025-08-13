"""
Router para la gestión de asientos.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import require_admin
from ..services.localidad_service import LocalidadService
from ..schemas import AsientoResponse, AsientoCreate

router = APIRouter()


@router.get("/{asiento_id}", response_model=AsientoResponse)
async def get_asiento(asiento_id: int, db: AsyncSession = Depends(get_db)):
    """Obtiene un asiento específico por ID."""
    try:
        localidad_service = LocalidadService(db)
        asiento = await localidad_service.get_asiento(asiento_id)
        if not asiento:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asiento no encontrado")
        return AsientoResponse.from_orm(asiento)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/", response_model=AsientoResponse, status_code=status.HTTP_201_CREATED)
async def create_asiento(
    asiento_data: AsientoCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Crea un nuevo asiento. Solo administradores."""
    try:
        localidad_service = LocalidadService(db)
        asiento = await localidad_service.create_asiento(asiento_data)
        return AsientoResponse.from_orm(asiento)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
