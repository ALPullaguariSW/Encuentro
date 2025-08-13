import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import get_current_active_user, require_admin
from ..schemas import DescuentoCreate, DescuentoResponse, DescuentoUpdate, AplicarDescuentoRequest, AplicarDescuentoResponse
from ..services.compra_service import CompraService

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/", response_model=DescuentoResponse, status_code=status.HTTP_201_CREATED)
async def create_descuento(
    descuento_data: DescuentoCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Crea un nuevo descuento. Solo administradores."""
    try:
        compra_service = CompraService(db)
        descuento = await compra_service.create_descuento(descuento_data)
        return DescuentoResponse.from_orm(descuento)
    except Exception as e:
        logger.error(f"Error creando descuento: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/", response_model=List[DescuentoResponse])
async def list_descuentos(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    activo: Optional[bool] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Lista descuentos disponibles."""
    try:
        compra_service = CompraService(db)
        descuentos = await compra_service.list_descuentos(skip, limit, activo)
        return [DescuentoResponse.from_orm(descuento) for descuento in descuentos]
    except Exception as e:
        logger.error(f"Error listando descuentos: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/{descuento_id}", response_model=DescuentoResponse)
async def get_descuento(
    descuento_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Obtiene un descuento específico por ID."""
    try:
        compra_service = CompraService(db)
        descuento = await compra_service.get_descuento_by_id(descuento_id)
        
        if not descuento:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Descuento no encontrado")
        
        return DescuentoResponse.from_orm(descuento)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo descuento {descuento_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.put("/{descuento_id}", response_model=DescuentoResponse)
async def update_descuento(
    descuento_id: int,
    descuento_update: DescuentoUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Actualiza un descuento existente. Solo administradores."""
    try:
        compra_service = CompraService(db)
        updated_descuento = await compra_service.update_descuento(descuento_id, descuento_update)
        return DescuentoResponse.from_orm(updated_descuento)
    except Exception as e:
        logger.error(f"Error actualizando descuento {descuento_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.delete("/{descuento_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_descuento(
    descuento_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Elimina un descuento. Solo administradores."""
    try:
        compra_service = CompraService(db)
        await compra_service.delete_descuento(descuento_id)
    except Exception as e:
        logger.error(f"Error eliminando descuento {descuento_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.post("/aplicar", response_model=AplicarDescuentoResponse)
async def aplicar_descuento(
    request: AplicarDescuentoRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Aplica un descuento a un carrito."""
    try:
        compra_service = CompraService(db)
        resultado = await compra_service.aplicar_descuento(request.carrito_id, request.codigo_descuento)
        
        return AplicarDescuentoResponse(
            descuento_aplicado=resultado[0],
            monto_descuento=resultado[1],
            nuevo_total=resultado[2],
            mensaje=resultado[3]
        )
        
    except Exception as e:
        logger.error(f"Error aplicando descuento: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/validar/{codigo}", response_model=dict)
async def validar_descuento(
    codigo: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Valida si un código de descuento es válido."""
    try:
        compra_service = CompraService(db)
        descuento = await compra_service.get_descuento(codigo)
        
        if not descuento:
            return {
                "valido": False,
                "mensaje": "Código de descuento no válido"
            }
        
        return {
            "valido": True,
            "descuento": {
                "codigo": descuento.codigo,
                "descripcion": descuento.descripcion,
                "tipo": descuento.tipo.value,
                "valor": float(descuento.valor),
                "porcentaje_maximo": float(descuento.porcentaje_maximo)
            },
            "mensaje": "Código de descuento válido"
        }
        
    except Exception as e:
        logger.error(f"Error validando descuento {codigo}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")
