"""
Router para la gestión de filas.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import require_admin
from ..services.localidad_service import LocalidadService
from ..schemas import FilaResponse, FilaCreate

router = APIRouter()


@router.get("/{fila_id}", response_model=FilaResponse)
async def get_fila(fila_id: int, db: AsyncSession = Depends(get_db)):
    """Obtiene una fila específica por ID."""
    try:
        localidad_service = LocalidadService(db)
        fila = await localidad_service.get_fila(fila_id)
        if not fila:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fila no encontrada")
        return FilaResponse.from_orm(fila)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/", response_model=FilaResponse, status_code=status.HTTP_201_CREATED)
async def create_fila(
    fila_data: FilaCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Crea una nueva fila. Solo administradores."""
    try:
        localidad_service = LocalidadService(db)
        fila = await localidad_service.create_fila(fila_data)
        return FilaResponse.from_orm(fila)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
