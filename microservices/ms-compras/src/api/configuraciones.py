import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import get_current_active_user, require_admin
from ..schemas import ConfiguracionPagoCreate, ConfiguracionPagoResponse, ConfiguracionPagoUpdate
from ..services.compra_service import CompraService

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/", response_model=ConfiguracionPagoResponse, status_code=status.HTTP_201_CREATED)
async def create_configuracion(
    config_data: ConfiguracionPagoCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Crea una nueva configuración de pago. Solo administradores."""
    try:
        compra_service = CompraService(db)
        config = await compra_service.create_configuracion_pago(config_data)
        return ConfiguracionPagoResponse.from_orm(config)
    except Exception as e:
        logger.error(f"Error creando configuración: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/", response_model=List[ConfiguracionPagoResponse])
async def list_configuraciones(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    proveedor: Optional[str] = Query(None),
    habilitado: Optional[bool] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Lista configuraciones de pago."""
    try:
        compra_service = CompraService(db)
        configs = await compra_service.list_configuraciones_pago(skip, limit, proveedor, habilitado)
        return [ConfiguracionPagoResponse.from_orm(config) for config in configs]
    except Exception as e:
        logger.error(f"Error listando configuraciones: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/{config_id}", response_model=ConfiguracionPagoResponse)
async def get_configuracion(
    config_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Obtiene una configuración específica por ID."""
    try:
        compra_service = CompraService(db)
        config = await compra_service.get_configuracion_pago(config_id)
        
        if not config:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Configuración no encontrada")
        
        return ConfiguracionPagoResponse.from_orm(config)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo configuración {config_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.put("/{config_id}", response_model=ConfiguracionPagoResponse)
async def update_configuracion(
    config_id: int,
    config_update: ConfiguracionPagoUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Actualiza una configuración existente. Solo administradores."""
    try:
        compra_service = CompraService(db)
        updated_config = await compra_service.update_configuracion_pago(config_id, config_update)
        return ConfiguracionPagoResponse.from_orm(updated_config)
    except Exception as e:
        logger.error(f"Error actualizando configuración {config_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.delete("/{config_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_configuracion(
    config_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Elimina una configuración. Solo administradores."""
    try:
        compra_service = CompraService(db)
        await compra_service.delete_configuracion_pago(config_id)
    except Exception as e:
        logger.error(f"Error eliminando configuración {config_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/proveedor/{proveedor}", response_model=ConfiguracionPagoResponse)
async def get_configuracion_by_proveedor(
    proveedor: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Obtiene la configuración de un proveedor específico."""
    try:
        compra_service = CompraService(db)
        config = await compra_service.get_configuracion_pago_by_proveedor(proveedor)
        
        if not config:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Configuración para {proveedor} no encontrada")
        
        return ConfiguracionPagoResponse.from_orm(config)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo configuración de {proveedor}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.post("/{config_id}/habilitar", response_model=ConfiguracionPagoResponse)
async def habilitar_configuracion(
    config_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Habilita una configuración de pago. Solo administradores."""
    try:
        compra_service = CompraService(db)
        config = await compra_service.habilitar_configuracion_pago(config_id)
        return ConfiguracionPagoResponse.from_orm(config)
    except Exception as e:
        logger.error(f"Error habilitando configuración {config_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.post("/{config_id}/deshabilitar", response_model=ConfiguracionPagoResponse)
async def deshabilitar_configuracion(
    config_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Deshabilita una configuración de pago. Solo administradores."""
    try:
        compra_service = CompraService(db)
        config = await compra_service.deshabilitar_configuracion_pago(config_id)
        return ConfiguracionPagoResponse.from_orm(config)
    except Exception as e:
        logger.error(f"Error deshabilitando configuración {config_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")
