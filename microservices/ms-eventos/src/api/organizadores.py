"""
Router de API para organizadores de eventos.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from ..database import get_db
from ..models import Organizador, PermisoOrganizador, Evento
from ..schemas import (
    OrganizadorCreate, OrganizadorUpdate, OrganizadorResponse,
    PermisoOrganizadorCreate, PermisoOrganizadorUpdate, PermisoOrganizadorResponse,
    EventoListResponse, EstadisticasOrganizador
)
from ..services.evento_service import EventoService
from ..dependencies import get_current_user, require_admin, require_organizer

# Configurar logging
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/organizadores", tags=["organizadores"])


@router.get("/", response_model=List[OrganizadorResponse])
async def list_organizadores(
    skip: int = Query(0, ge=0, description="Número de registros a omitir"),
    limit: int = Query(10, ge=1, le=100, description="Número máximo de registros"),
    activo: Optional[bool] = Query(None, description="Filtrar por estado activo"),
    verificados: Optional[bool] = Query(None, description="Solo organizadores verificados"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Lista todos los organizadores.
    
    Solo administradores pueden listar organizadores.
    """
    try:
        evento_service = EventoService(db)
        organizadores = await evento_service.list_organizadores(
            skip=skip,
            limit=limit,
            activo=activo,
            verificados=verificados
        )
        
        return [OrganizadorResponse.from_orm(org) for org in organizadores]
        
    except Exception as e:
        logger.error(f"Error listando organizadores: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/me", response_model=OrganizadorResponse)
async def get_my_organizador(
    current_user = Depends(require_organizer),
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene el perfil del organizador del usuario actual.
    """
    try:
        evento_service = EventoService(db)
        organizador = await evento_service.get_organizador_by_usuario(current_user.id)
        
        if not organizador:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No se encontró perfil de organizador para este usuario"
            )
        
        return OrganizadorResponse.from_orm(organizador)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo organizador del usuario {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/{organizador_id}", response_model=OrganizadorResponse)
async def get_organizador(
    organizador_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene un organizador por ID.
    """
    try:
        evento_service = EventoService(db)
        organizador = await evento_service.get_organizador_by_id(organizador_id)
        
        if not organizador:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organizador no encontrado"
            )
        
        return OrganizadorResponse.from_orm(organizador)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo organizador {organizador_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/", response_model=OrganizadorResponse, status_code=status.HTTP_201_CREATED)
async def create_organizador(
    organizador_data: OrganizadorCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Crea un nuevo perfil de organizador.
    
    Cualquier usuario autenticado puede crear un perfil de organizador.
    """
    try:
        evento_service = EventoService(db)
        
        # Verificar que el usuario no tenga ya un perfil de organizador
        existing_organizador = await evento_service.get_organizador_by_usuario(current_user.id)
        if existing_organizador:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ya tienes un perfil de organizador"
            )
        
        organizador = await evento_service.create_organizador(organizador_data, current_user.id)
        
        return OrganizadorResponse.from_orm(organizador)
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creando organizador: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.put("/me", response_model=OrganizadorResponse)
async def update_my_organizador(
    organizador_data: OrganizadorUpdate,
    current_user = Depends(require_organizer),
    db: AsyncSession = Depends(get_db)
):
    """
    Actualiza el perfil del organizador del usuario actual.
    """
    try:
        evento_service = EventoService(db)
        organizador = await evento_service.get_organizador_by_usuario(current_user.id)
        
        if not organizador:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No se encontró perfil de organizador para este usuario"
            )
        
        organizador_actualizado = await evento_service.update_organizador(
            organizador.id, organizador_data
        )
        
        return OrganizadorResponse.from_orm(organizador_actualizado)
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error actualizando organizador del usuario {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.put("/{organizador_id}", response_model=OrganizadorResponse)
async def update_organizador(
    organizador_id: int,
    organizador_data: OrganizadorUpdate,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Actualiza un organizador existente.
    
    Solo administradores pueden actualizar organizadores.
    """
    try:
        evento_service = EventoService(db)
        organizador = await evento_service.update_organizador(organizador_id, organizador_data)
        
        if not organizador:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organizador no encontrado"
            )
        
        return OrganizadorResponse.from_orm(organizador)
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error actualizando organizador {organizador_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.delete("/{organizador_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_organizador(
    organizador_id: int,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Elimina un organizador (soft delete).
    
    Solo administradores pueden eliminar organizadores.
    """
    try:
        evento_service = EventoService(db)
        await evento_service.delete_organizador(organizador_id)
        
    except Exception as e:
        logger.error(f"Error eliminando organizador {organizador_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/{organizador_id}/eventos", response_model=List[EventoListResponse])
async def get_eventos_organizador(
    organizador_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    estado: Optional[str] = Query(None, description="Filtrar por estado del evento"),
    db: AsyncSession = Depends(get_db)
):
    """
    Lista los eventos de un organizador específico.
    """
    try:
        evento_service = EventoService(db)
        eventos = await evento_service.get_eventos_by_organizador(
            organizador_id, skip, limit, estado
        )
        
        return [EventoListResponse.from_orm(evento) for evento in eventos]
        
    except Exception as e:
        logger.error(f"Error listando eventos del organizador {organizador_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/{organizador_id}/estadisticas", response_model=EstadisticasOrganizador)
async def get_estadisticas_organizador(
    organizador_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene estadísticas de un organizador.
    """
    try:
        evento_service = EventoService(db)
        estadisticas = await evento_service.get_organizador_estadisticas(organizador_id)
        
        return estadisticas
        
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas del organizador {organizador_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/{organizador_id}/verificar", response_model=OrganizadorResponse)
async def verificar_organizador(
    organizador_id: int,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Marca un organizador como verificado.
    
    Solo administradores pueden verificar organizadores.
    """
    try:
        evento_service = EventoService(db)
        organizador = await evento_service.verificar_organizador(organizador_id)
        
        if not organizador:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organizador no encontrado"
            )
        
        return OrganizadorResponse.from_orm(organizador)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error verificando organizador {organizador_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/{organizador_id}/activar", response_model=OrganizadorResponse)
async def activar_organizador(
    organizador_id: int,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Activa un organizador.
    
    Solo administradores pueden activar organizadores.
    """
    try:
        evento_service = EventoService(db)
        organizador = await evento_service.activar_organizador(organizador_id)
        
        if not organizador:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organizador no encontrado"
            )
        
        return OrganizadorResponse.from_orm(organizador)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error activando organizador {organizador_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/{organizador_id}/desactivar", response_model=OrganizadorResponse)
async def desactivar_organizador(
    organizador_id: int,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Desactiva un organizador.
    
    Solo administradores pueden desactivar organizadores.
    """
    try:
        evento_service = EventoService(db)
        organizador = await evento_service.desactivar_organizador(organizador_id)
        
        if not organizador:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organizador no encontrado"
            )
        
        return OrganizadorResponse.from_orm(organizador)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error desactivando organizador {organizador_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


# =====================================================
# PERMISOS DE ORGANIZADOR
# =====================================================

@router.get("/{organizador_id}/permisos", response_model=List[PermisoOrganizadorResponse])
async def list_permisos_organizador(
    organizador_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Lista los permisos de un organizador.
    
    Solo administradores pueden ver permisos.
    """
    try:
        evento_service = EventoService(db)
        permisos = await evento_service.get_permisos_organizador(organizador_id)
        
        return [PermisoOrganizadorResponse.from_orm(perm) for perm in permisos]
        
    except Exception as e:
        logger.error(f"Error listando permisos del organizador {organizador_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/{organizador_id}/permisos", response_model=PermisoOrganizadorResponse, status_code=status.HTTP_201_CREATED)
async def create_permiso_organizador(
    organizador_id: int,
    permiso_data: PermisoOrganizadorCreate,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Crea un nuevo permiso para un organizador.
    
    Solo administradores pueden crear permisos.
    """
    try:
        evento_service = EventoService(db)
        permiso = await evento_service.create_permiso_organizador(
            organizador_id, permiso_data
        )
        
        return PermisoOrganizadorResponse.from_orm(permiso)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creando permiso para organizador {organizador_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.put("/permisos/{permiso_id}", response_model=PermisoOrganizadorResponse)
async def update_permiso_organizador(
    permiso_id: int,
    permiso_data: PermisoOrganizadorUpdate,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Actualiza un permiso de organizador.
    
    Solo administradores pueden actualizar permisos.
    """
    try:
        evento_service = EventoService(db)
        permiso = await evento_service.update_permiso_organizador(permiso_id, permiso_data)
        
        if not permiso:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Permiso no encontrado"
            )
        
        return PermisoOrganizadorResponse.from_orm(permiso)
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error actualizando permiso {permiso_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.delete("/permisos/{permiso_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_permiso_organizador(
    permiso_id: int,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Elimina un permiso de organizador.
    
    Solo administradores pueden eliminar permisos.
    """
    try:
        evento_service = EventoService(db)
        await evento_service.delete_permiso_organizador(permiso_id)
        
    except Exception as e:
        logger.error(f"Error eliminando permiso {permiso_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )
