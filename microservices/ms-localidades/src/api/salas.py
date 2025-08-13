"""
Router para la gestión de salas.
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import require_admin
from ..services.localidad_service import LocalidadService
from ..schemas import SalaResponse, SalaCreate, SalaUpdate

router = APIRouter()


@router.get("/", response_model=List[SalaResponse])
async def list_salas(
    venue_id: int = Query(..., description="ID del venue"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    activo: bool = Query(True, description="Solo salas activas"),
    db: AsyncSession = Depends(get_db)
):
    """Lista salas de un venue específico."""
    try:
        localidad_service = LocalidadService(db)
        salas = await localidad_service.list_salas_by_venue(venue_id, skip, limit, activo)
        return [SalaResponse.from_orm(sala) for sala in salas]
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{sala_id}", response_model=SalaResponse)
async def get_sala(sala_id: int, db: AsyncSession = Depends(get_db)):
    """Obtiene una sala específica por ID."""
    try:
        localidad_service = LocalidadService(db)
        sala = await localidad_service.get_sala(sala_id)
        if not sala:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sala no encontrada")
        return SalaResponse.from_orm(sala)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/", response_model=SalaResponse, status_code=status.HTTP_201_CREATED)
async def create_sala(
    sala_data: SalaCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Crea una nueva sala. Solo administradores."""
    try:
        localidad_service = LocalidadService(db)
        sala = await localidad_service.create_sala(sala_data)
        return SalaResponse.from_orm(sala)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
