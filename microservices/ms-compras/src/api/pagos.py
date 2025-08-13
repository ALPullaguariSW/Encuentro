import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import get_current_active_user, require_admin
from ..schemas import PagoCreate, PagoResponse, PagoUpdate
from ..services.compra_service import CompraService

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/", response_model=PagoResponse, status_code=status.HTTP_201_CREATED)
async def create_pago(
    pago_data: PagoCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Crea un nuevo registro de pago."""
    try:
        compra_service = CompraService(db)
        pago = await compra_service.create_pago(pago_data)
        return PagoResponse.from_orm(pago)
    except Exception as e:
        logger.error(f"Error creando pago: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/", response_model=List[PagoResponse])
async def list_pagos(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    transaccion_id: Optional[int] = Query(None),
    proveedor: Optional[str] = Query(None),
    estado: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Lista pagos con filtros opcionales."""
    try:
        compra_service = CompraService(db)
        pagos = await compra_service.list_pagos(skip, limit, transaccion_id, proveedor, estado)
        return [PagoResponse.from_orm(pago) for pago in pagos]
    except Exception as e:
        logger.error(f"Error listando pagos: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/{pago_id}", response_model=PagoResponse)
async def get_pago(
    pago_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Obtiene un pago específico por ID."""
    try:
        compra_service = CompraService(db)
        pago = await compra_service.get_pago(pago_id)
        
        if not pago:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pago no encontrado")
        
        return PagoResponse.from_orm(pago)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo pago {pago_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.put("/{pago_id}", response_model=PagoResponse)
async def update_pago(
    pago_id: int,
    pago_update: PagoUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Actualiza un pago existente. Solo administradores."""
    try:
        compra_service = CompraService(db)
        updated_pago = await compra_service.update_pago(pago_id, pago_update)
        return PagoResponse.from_orm(updated_pago)
    except Exception as e:
        logger.error(f"Error actualizando pago {pago_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.delete("/{pago_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pago(
    pago_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Elimina un pago. Solo administradores."""
    try:
        compra_service = CompraService(db)
        await compra_service.delete_pago(pago_id)
    except Exception as e:
        logger.error(f"Error eliminando pago {pago_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.post("/{pago_id}/confirmar", response_model=PagoResponse)
async def confirmar_pago(
    pago_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Confirma un pago pendiente. Solo administradores."""
    try:
        compra_service = CompraService(db)
        pago = await compra_service.confirmar_pago(pago_id)
        return PagoResponse.from_orm(pago)
    except Exception as e:
        logger.error(f"Error confirmando pago {pago_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.post("/{pago_id}/reembolsar", response_model=PagoResponse)
async def reembolsar_pago(
    pago_id: int,
    motivo: str = Query(..., description="Motivo del reembolso"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Procesa un reembolso. Solo administradores."""
    try:
        compra_service = CompraService(db)
        pago = await compra_service.reembolsar_pago(pago_id, motivo)
        return PagoResponse.from_orm(pago)
    except Exception as e:
        logger.error(f"Error reembolsando pago {pago_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")
