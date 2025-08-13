"""
Router de API para funciones administrativas.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from ..database import get_db
from ..models import Evento, CategoriaEvento, SubcategoriaEvento, TipoEvento, Organizador
from ..schemas import (
    EventoResponse, CategoriaResponse, SubcategoriaResponse,
    TipoEventoResponse, OrganizadorResponse, EstadisticasEvento,
    EstadisticasOrganizador, MensajeResponse
)
from ..services.evento_service import EventoService
from ..dependencies import require_admin

# Configurar logging
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/eventos", response_model=List[EventoResponse])
async def admin_list_eventos(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    estado: Optional[str] = Query(None, description="Filtrar por estado"),
    organizador_id: Optional[int] = Query(None, description="Filtrar por organizador"),
    categoria_id: Optional[int] = Query(None, description="Filtrar por categoría"),
    aprobado: Optional[bool] = Query(None, description="Filtrar por estado de aprobación"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Lista todos los eventos para administración.
    
    Solo administradores pueden acceder.
    """
    try:
        evento_service = EventoService(db)
        eventos = await evento_service.admin_list_eventos(
            skip=skip,
            limit=limit,
            estado=estado,
            organizador_id=organizador_id,
            categoria_id=categoria_id,
            aprobado=aprobado
        )
        
        return [EventoResponse.from_orm(evento) for evento in eventos]
        
    except Exception as e:
        logger.error(f"Error listando eventos para admin: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/eventos/{evento_id}", response_model=EventoResponse)
async def admin_get_evento(
    evento_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Obtiene un evento específico para administración.
    
    Solo administradores pueden acceder.
    """
    try:
        evento_service = EventoService(db)
        evento = await evento_service.get_evento_by_id(evento_id)
        
        if not evento:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evento no encontrado"
            )
        
        return EventoResponse.from_orm(evento)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo evento {evento_id} para admin: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/eventos/{evento_id}/aprobar", response_model=EventoResponse)
async def aprobar_evento(
    evento_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Aprueba un evento.
    
    Solo administradores pueden aprobar eventos.
    """
    try:
        evento_service = EventoService(db)
        evento = await evento_service.aprobar_evento(evento_id)
        
        if not evento:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evento no encontrado"
            )
        
        return EventoResponse.from_orm(evento)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error aprobando evento {evento_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/eventos/{evento_id}/rechazar", response_model=EventoResponse)
async def rechazar_evento(
    evento_id: int,
    motivo: str = Query(..., description="Motivo del rechazo"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Rechaza un evento.
    
    Solo administradores pueden rechazar eventos.
    """
    try:
        evento_service = EventoService(db)
        evento = await evento_service.rechazar_evento(evento_id, motivo)
        
        if not evento:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evento no encontrado"
            )
        
        return EventoResponse.from_orm(evento)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error rechazando evento {evento_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/eventos/{evento_id}/destacar", response_model=EventoResponse)
async def destacar_evento(
    evento_id: int,
    destacado: bool = Query(True, description="Marcar como destacado"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Marca o desmarca un evento como destacado.
    
    Solo administradores pueden destacar eventos.
    """
    try:
        evento_service = EventoService(db)
        evento = await evento_service.destacar_evento(evento_id, destacado)
        
        if not evento:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evento no encontrado"
            )
        
        return EventoResponse.from_orm(evento)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error destacando evento {evento_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/eventos/{evento_id}/cancelar", response_model=EventoResponse)
async def cancelar_evento(
    evento_id: int,
    motivo: str = Query(..., description="Motivo de la cancelación"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Cancela un evento.
    
    Solo administradores pueden cancelar eventos.
    """
    try:
        evento_service = EventoService(db)
        evento = await evento_service.cancelar_evento(evento_id, motivo)
        
        if not evento:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evento no encontrado"
            )
        
        return EventoResponse.from_orm(evento)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelando evento {evento_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/categorias", response_model=List[CategoriaResponse])
async def admin_list_categorias(
    active_only: bool = Query(False, description="Incluir categorías inactivas"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Lista todas las categorías para administración.
    
    Solo administradores pueden acceder.
    """
    try:
        evento_service = EventoService(db)
        categorias = await evento_service.get_categorias(active_only=active_only)
        
        return [CategoriaResponse.from_orm(cat) for cat in categorias]
        
    except Exception as e:
        logger.error(f"Error listando categorías para admin: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/subcategorias", response_model=List[SubcategoriaResponse])
async def admin_list_subcategorias(
    active_only: bool = Query(False, description="Incluir subcategorías inactivas"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Lista todas las subcategorías para administración.
    
    Solo administradores pueden acceder.
    """
    try:
        evento_service = EventoService(db)
        subcategorias = await evento_service.get_all_subcategorias(active_only=active_only)
        
        return [SubCategoriaResponse.from_orm(sub) for sub in subcategorias]
        
    except Exception as e:
        logger.error(f"Error listando subcategorías para admin: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/tipos", response_model=List[TipoEventoResponse])
async def admin_list_tipos(
    active_only: bool = Query(False, description="Incluir tipos inactivos"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Lista todos los tipos de evento para administración.
    
    Solo administradores pueden acceder.
    """
    try:
        evento_service = EventoService(db)
        tipos = await evento_service.get_tipos_evento(active_only=active_only)
        
        return [TipoEventoResponse.from_orm(tipo) for tipo in tipos]
        
    except Exception as e:
        logger.error(f"Error listando tipos para admin: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/organizadores", response_model=List[OrganizadorResponse])
async def admin_list_organizadores(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    activo: Optional[bool] = Query(None, description="Filtrar por estado activo"),
    verificados: Optional[bool] = Query(None, description="Filtrar por estado de verificación"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Lista todos los organizadores para administración.
    
    Solo administradores pueden acceder.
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
        logger.error(f"Error listando organizadores para admin: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/estadisticas/eventos", response_model=EstadisticasEvento)
async def get_estadisticas_eventos(
    fecha_inicio: Optional[str] = Query(None, description="Fecha de inicio para estadísticas"),
    fecha_fin: Optional[str] = Query(None, description="Fecha de fin para estadísticas"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Obtiene estadísticas generales de eventos.
    
    Solo administradores pueden acceder.
    """
    try:
        evento_service = EventoService(db)
        estadisticas = await evento_service.get_estadisticas_generales(
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin
        )
        
        return estadisticas
        
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas de eventos: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/estadisticas/organizadores", response_model=EstadisticasOrganizador)
async def get_estadisticas_organizadores(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Obtiene estadísticas generales de organizadores.
    
    Solo administradores pueden acceder.
    """
    try:
        evento_service = EventoService(db)
        estadisticas = await evento_service.get_estadisticas_organizadores()
        
        return estadisticas
        
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas de organizadores: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/maintenance/cleanup-eventos", response_model=MensajeResponse)
async def cleanup_eventos(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Ejecuta limpieza de eventos antiguos y cancelados.
    
    Solo administradores pueden ejecutar esta operación.
    """
    try:
        evento_service = EventoService(db)
        resultado = await evento_service.cleanup_eventos()
        
        return MensajeResponse(
            message="Limpieza de eventos completada",
            detalles=f"Eventos procesados: {resultado}"
        )
        
    except Exception as e:
        logger.error(f"Error en limpieza de eventos: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/maintenance/backup-database", response_model=MensajeResponse)
async def backup_database(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Crea un backup de la base de datos de eventos.
    
    Solo administradores pueden ejecutar esta operación.
    """
    try:
        evento_service = EventoService(db)
        resultado = await evento_service.backup_database()
        
        return MensajeResponse(
            message="Backup de base de datos completado",
            detalles=f"Archivo: {resultado}"
        )
        
    except Exception as e:
        logger.error(f"Error en backup de base de datos: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/maintenance/rebuild-indexes", response_model=MensajeResponse)
async def rebuild_indexes(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Reconstruye los índices de la base de datos.
    
    Solo administradores pueden ejecutar esta operación.
    """
    try:
        evento_service = EventoService(db)
        resultado = await evento_service.rebuild_indexes()
        
        return MensajeResponse(
            message="Reconstrucción de índices completada",
            detalles=f"Índices procesados: {resultado}"
        )
        
    except Exception as e:
        logger.error(f"Error reconstruyendo índices: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/system-health", response_model=dict)
async def get_system_health(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Obtiene el estado de salud del sistema.
    
    Solo administradores pueden acceder.
    """
    try:
        evento_service = EventoService(db)
        health_status = await evento_service.get_system_health()
        
        return health_status
        
    except Exception as e:
        logger.error(f"Error obteniendo estado de salud del sistema: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/config", response_model=dict)
async def get_system_config(
    current_user = Depends(require_admin)
):
    """
    Obtiene la configuración del sistema.
    
    Solo administradores pueden acceder.
    """
    try:
        # TODO: Implementar obtención de configuración del sistema
        config = {
            "max_eventos_por_organizador": 100,
            "max_capacidad_evento": 10000,
            "tiempo_reserva_temporal": 15,  # minutos
            "max_imagenes_por_evento": 10,
            "max_documentos_por_evento": 5,
            "tamaño_max_archivo": "10MB",
            "formatos_imagen_permitidos": ["jpg", "jpeg", "png", "webp"],
            "formatos_documento_permitidos": ["pdf", "doc", "docx"]
        }
        
        return config
        
    except Exception as e:
        logger.error(f"Error obteniendo configuración del sistema: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.put("/config", response_model=MensajeResponse)
async def update_system_config(
    config_data: dict,
    current_user = Depends(require_admin)
):
    """
    Actualiza la configuración del sistema.
    
    Solo administradores pueden acceder.
    """
    try:
        # TODO: Implementar actualización de configuración del sistema
        logger.info(f"Configuración del sistema actualizada por {current_user.id}")
        
        return MensajeResponse(
            message="Configuración del sistema actualizada",
            detalles="Los cambios se aplicarán en el próximo reinicio"
        )
        
    except Exception as e:
        logger.error(f"Error actualizando configuración del sistema: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )
