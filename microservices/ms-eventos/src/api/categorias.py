"""
Router de API para categorías de eventos.
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from ..database import get_db
from ..models import CategoriaEvento, SubcategoriaEvento, TipoEvento
from ..schemas import (
    CategoriaCreate, CategoriaUpdate, CategoriaResponse,
    SubcategoriaCreate, SubcategoriaUpdate, SubcategoriaResponse,
    TipoEventoCreate, TipoEventoUpdate, TipoEventoResponse
)
from ..services.evento_service import EventoService
from ..dependencies import require_admin

# Configurar logging
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/categorias", tags=["categorias"])


# =====================================================
# CATEGORÍAS DE EVENTOS
# =====================================================

@router.get("/", response_model=List[CategoriaResponse])
async def list_categorias(
    active_only: bool = Query(True, description="Solo categorías activas"),
    db: AsyncSession = Depends(get_db)
):
    """
    Lista todas las categorías de eventos.
    """
    try:
        evento_service = EventoService(db)
        categorias = await evento_service.get_categorias(active_only=active_only)
        
        return [CategoriaResponse.from_orm(cat) for cat in categorias]
        
    except Exception as e:
        logger.error(f"Error listando categorías: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/{categoria_id}", response_model=CategoriaResponse)
async def get_categoria(
    categoria_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene una categoría por ID.
    """
    try:
        evento_service = EventoService(db)
        categoria = await evento_service.get_categoria_by_id(categoria_id)
        
        if not categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Categoría no encontrada"
            )
        
        return CategoriaResponse.from_orm(categoria)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo categoría {categoria_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/", response_model=CategoriaResponse, status_code=status.HTTP_201_CREATED)
async def create_categoria(
    categoria_data: CategoriaCreate,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Crea una nueva categoría de evento.
    
    Solo administradores pueden crear categorías.
    """
    try:
        evento_service = EventoService(db)
        categoria = await evento_service.create_categoria(categoria_data)
        
        return CategoriaResponse.from_orm(categoria)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creando categoría: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.put("/{categoria_id}", response_model=CategoriaResponse)
async def update_categoria(
    categoria_id: int,
    categoria_data: CategoriaUpdate,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Actualiza una categoría existente.
    
    Solo administradores pueden actualizar categorías.
    """
    try:
        evento_service = EventoService(db)
        categoria = await evento_service.update_categoria(categoria_id, categoria_data)
        
        if not categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Categoría no encontrada"
            )
        
        return CategoriaResponse.from_orm(categoria)
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error actualizando categoría {categoria_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.delete("/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_categoria(
    categoria_id: int,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Elimina una categoría (soft delete).
    
    Solo administradores pueden eliminar categorías.
    """
    try:
        evento_service = EventoService(db)
        await evento_service.delete_categoria(categoria_id)
        
    except Exception as e:
        logger.error(f"Error eliminando categoría {categoria_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


# =====================================================
# SUBCATEGORÍAS DE EVENTOS
# =====================================================

@router.get("/{categoria_id}/subcategorias", response_model=List[SubcategoriaResponse])
async def list_subcategorias(
    categoria_id: int,
    active_only: bool = Query(True, description="Solo subcategorías activas"),
    db: AsyncSession = Depends(get_db)
):
    """
    Lista las subcategorías de una categoría específica.
    """
    try:
        evento_service = EventoService(db)
        subcategorias = await evento_service.get_subcategorias_by_categoria(
            categoria_id, active_only=active_only
        )
        
        return [SubcategoriaResponse.from_orm(sub) for sub in subcategorias]
        
    except Exception as e:
        logger.error(f"Error listando subcategorías de categoría {categoria_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/{categoria_id}/subcategorias", response_model=SubcategoriaResponse, status_code=status.HTTP_201_CREATED)
async def create_subcategoria(
    categoria_id: int,
    subcategoria_data: SubcategoriaCreate,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Crea una nueva subcategoría para una categoría específica.
    
    Solo administradores pueden crear subcategorías.
    """
    try:
        evento_service = EventoService(db)
        subcategoria = await evento_service.create_subcategoria(
            categoria_id, subcategoria_data
        )
        
        return SubcategoriaResponse.from_orm(subcategoria)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creando subcategoría: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/subcategorias/{subcategoria_id}", response_model=SubcategoriaResponse)
async def get_subcategoria(
    subcategoria_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene una subcategoría por ID.
    """
    try:
        evento_service = EventoService(db)
        subcategoria = await evento_service.get_subcategoria_by_id(subcategoria_id)
        
        if not subcategoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subcategoría no encontrada"
            )
        
        return SubcategoriaResponse.from_orm(subcategoria)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo subcategoría {subcategoria_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.put("/subcategorias/{subcategoria_id}", response_model=SubcategoriaResponse)
async def update_subcategoria(
    subcategoria_id: int,
    subcategoria_data: SubcategoriaUpdate,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Actualiza una subcategoría existente.
    
    Solo administradores pueden actualizar subcategorías.
    """
    try:
        evento_service = EventoService(db)
        subcategoria = await evento_service.update_subcategoria(
            subcategoria_id, subcategoria_data
        )
        
        if not subcategoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subcategoría no encontrada"
            )
        
        return SubcategoriaResponse.from_orm(subcategoria)
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error actualizando subcategoría {subcategoria_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.delete("/subcategorias/{subcategoria_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subcategoria(
    subcategoria_id: int,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Elimina una subcategoría (soft delete).
    
    Solo administradores pueden eliminar subcategorías.
    """
    try:
        evento_service = EventoService(db)
        await evento_service.delete_subcategoria(subcategoria_id)
        
    except Exception as e:
        logger.error(f"Error eliminando subcategoría {subcategoria_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


# =====================================================
# TIPOS DE EVENTOS
# =====================================================

@router.get("/tipos", response_model=List[TipoEventoResponse])
async def list_tipos_evento(
    active_only: bool = Query(True, description="Solo tipos activos"),
    db: AsyncSession = Depends(get_db)
):
    """
    Lista todos los tipos de eventos.
    """
    try:
        evento_service = EventoService(db)
        tipos = await evento_service.get_tipos_evento(active_only=active_only)
        
        return [TipoEventoResponse.from_orm(tipo) for tipo in tipos]
        
    except Exception as e:
        logger.error(f"Error listando tipos de evento: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/tipos/{tipo_id}", response_model=TipoEventoResponse)
async def get_tipo_evento(
    tipo_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene un tipo de evento por ID.
    """
    try:
        evento_service = EventoService(db)
        tipo = await evento_service.get_tipo_evento_by_id(tipo_id)
        
        if not tipo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tipo de evento no encontrado"
            )
        
        return TipoEventoResponse.from_orm(tipo)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo tipo de evento {tipo_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/tipos", response_model=TipoEventoResponse, status_code=status.HTTP_201_CREATED)
async def create_tipo_evento(
    tipo_data: TipoEventoCreate,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Crea un nuevo tipo de evento.
    
    Solo administradores pueden crear tipos de evento.
    """
    try:
        evento_service = EventoService(db)
        tipo = await evento_service.create_tipo_evento(tipo_data)
        
        return TipoEventoResponse.from_orm(tipo)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creando tipo de evento: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.put("/tipos/{tipo_id}", response_model=TipoEventoResponse)
async def update_tipo_evento(
    tipo_id: int,
    tipo_data: TipoEventoUpdate,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Actualiza un tipo de evento existente.
    
    Solo administradores pueden actualizar tipos de evento.
    """
    try:
        evento_service = EventoService(db)
        tipo = await evento_service.update_tipo_evento(tipo_id, tipo_data)
        
        if not tipo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tipo de evento no encontrado"
            )
        
        return TipoEventoResponse.from_orm(tipo)
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error actualizando tipo de evento {tipo_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.delete("/tipos/{tipo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tipo_evento(
    tipo_id: int,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Elimina un tipo de evento (soft delete).
    
    Solo administradores pueden eliminar tipos de evento.
    """
    try:
        evento_service = EventoService(db)
        await evento_service.delete_tipo_evento(tipo_id)
        
    except Exception as e:
        logger.error(f"Error eliminando tipo de evento {tipo_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )
