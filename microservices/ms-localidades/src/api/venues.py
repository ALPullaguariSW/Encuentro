"""
Router para la gestión de venues (lugares de eventos).
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import require_admin
from ..services.localidad_service import LocalidadService
from ..schemas import VenueResponse, VenueCreate, VenueUpdate

router = APIRouter()


@router.get("/", response_model=List[VenueResponse])
async def list_venues(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    ciudad: Optional[str] = Query(None, description="Filtrar por ciudad"),
    provincia: Optional[str] = Query(None, description="Filtrar por provincia"),
    activo: Optional[bool] = Query(True, description="Solo venues activos"),
    db: AsyncSession = Depends(get_db)
):
    """Lista todos los venues con filtros opcionales."""
    try:
        localidad_service = LocalidadService(db)
        venues = await localidad_service.list_venues(skip, limit, ciudad, provincia, activo)
        return [VenueResponse.from_orm(venue) for venue in venues]
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{venue_id}", response_model=VenueResponse)
async def get_venue(venue_id: int, db: AsyncSession = Depends(get_db)):
    """Obtiene un venue específico por ID."""
    try:
        localidad_service = LocalidadService(db)
        venue = await localidad_service.get_venue(venue_id)
        if not venue:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Venue no encontrado")
        return VenueResponse.from_orm(venue)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/", response_model=VenueResponse, status_code=status.HTTP_201_CREATED)
async def create_venue(
    venue_data: VenueCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Crea un nuevo venue. Solo administradores."""
    try:
        localidad_service = LocalidadService(db)
        venue = await localidad_service.create_venue(venue_data)
        return VenueResponse.from_orm(venue)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.put("/{venue_id}", response_model=VenueResponse)
async def update_venue(
    venue_id: int,
    venue_data: VenueUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Actualiza un venue existente. Solo administradores."""
    try:
        localidad_service = LocalidadService(db)
        venue = await localidad_service.update_venue(venue_id, venue_data)
        if not venue:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Venue no encontrado")
        return VenueResponse.from_orm(venue)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.delete("/{venue_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_venue(
    venue_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Elimina un venue (soft delete). Solo administradores."""
    try:
        localidad_service = LocalidadService(db)
        success = await localidad_service.delete_venue(venue_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Venue no encontrado")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
