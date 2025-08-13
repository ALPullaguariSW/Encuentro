"""
Router para la gestión de secciones.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import require_admin
from ..services.localidad_service import LocalidadService
from ..schemas import SeccionResponse, SeccionCreate

router = APIRouter()


@router.get("/{seccion_id}", response_model=SeccionResponse)
async def get_seccion(seccion_id: int, db: AsyncSession = Depends(get_db)):
    """Obtiene una sección específica por ID."""
    try:
        localidad_service = LocalidadService(db)
        seccion = await localidad_service.get_seccion(seccion_id)
        if not seccion:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sección no encontrada")
        return SeccionResponse.from_orm(seccion)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/", response_model=SeccionResponse, status_code=status.HTTP_201_CREATED)
async def create_seccion(
    seccion_data: SeccionCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Crea una nueva sección. Solo administradores."""
    try:
        localidad_service = LocalidadService(db)
        seccion = await localidad_service.create_seccion(seccion_data)
        return SeccionResponse.from_orm(seccion)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
