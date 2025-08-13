"""
Router de API para eventos.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
import json
import logging

from ..database import get_db
from ..models import Evento, CategoriaEvento, SubcategoriaEvento, TipoEvento, Organizador
from ..schemas import (
    EventoCreate, EventoUpdate, EventoResponse, EventoListResponse,
    EventoFiltros, EventoBusquedaResponse, PaginacionResponse
)
from ..services.evento_service import EventoService
from ..dependencies import get_current_user, require_organizer, get_client_info

# Configurar logging
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/eventos", tags=["eventos"])

# Almacenar conexiones WebSocket activas
active_connections: List[WebSocket] = []


@router.post("/", response_model=EventoResponse, status_code=status.HTTP_201_CREATED)
async def create_evento(
    evento_data: EventoCreate,
    current_user = Depends(require_organizer),
    db: AsyncSession = Depends(get_db),
    client_info: dict = Depends(get_client_info)
):
    """
    Crea un nuevo evento.
    
    Solo organizadores pueden crear eventos.
    """
    try:
        evento_service = EventoService(db)
        evento = await evento_service.create_evento(evento_data, current_user.id)
        
        # Notificar a todos los clientes conectados via WebSocket
        await notify_event_update("evento_creado", evento.id)
        
        return EventoResponse.from_orm(evento)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creando evento: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/", response_model=List[EventoListResponse])
async def list_eventos(
    skip: int = Query(0, ge=0, description="Número de registros a omitir"),
    limit: int = Query(10, ge=1, le=100, description="Número máximo de registros"),
    categoria_id: Optional[int] = Query(None, description="Filtrar por categoría"),
    organizador_id: Optional[int] = Query(None, description="Filtrar por organizador"),
    estado: Optional[str] = Query(None, description="Filtrar por estado"),
    destacado: Optional[bool] = Query(None, description="Solo eventos destacados"),
    db: AsyncSession = Depends(get_db)
):
    """
    Lista eventos con filtros opcionales.
    """
    try:
        evento_service = EventoService(db)
        eventos = await evento_service.list_eventos(
            skip=skip,
            limit=limit,
            categoria_id=categoria_id,
            organizador_id=organizador_id,
            estado=estado,
            destacado=destacado
        )
        
        return [EventoListResponse.from_orm(evento) for evento in eventos]
        
    except Exception as e:
        logger.error(f"Error listando eventos: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/search", response_model=EventoBusquedaResponse)
async def search_eventos(
    q: str = Query(..., min_length=2, description="Término de búsqueda"),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    categoria_id: Optional[int] = Query(None),
    fecha_inicio: Optional[str] = Query(None),
    fecha_fin: Optional[str] = Query(None),
    precio_min: Optional[float] = Query(None),
    precio_max: Optional[float] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """
    Busca eventos por término de búsqueda y filtros.
    """
    try:
        evento_service = EventoService(db)
        filtros = EventoFiltros(
            termino_busqueda=q,
            categoria_id=categoria_id,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            precio_min=precio_min,
            precio_max=precio_max
        )
        
        resultados = await evento_service.search_eventos(filtros, skip, limit)
        
        return EventoBusquedaResponse(
            eventos=[EventoListResponse.from_orm(e) for e in resultados["eventos"]],
            total=resultados["total"],
            paginacion=PaginacionResponse(
                skip=skip,
                limit=limit,
                total=resultados["total"]
            )
        )
        
    except Exception as e:
        logger.error(f"Error buscando eventos: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/destacados", response_model=List[EventoListResponse])
async def get_eventos_destacados(
    limit: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene eventos destacados.
    """
    try:
        evento_service = EventoService(db)
        eventos = await evento_service.get_eventos_destacados(limit)
        
        return [EventoListResponse.from_orm(evento) for evento in eventos]
        
    except Exception as e:
        logger.error(f"Error obteniendo eventos destacados: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/proximos", response_model=List[EventoListResponse])
async def get_eventos_proximos(
    limit: int = Query(10, ge=1, le=50),
    dias: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene eventos próximos en los próximos N días.
    """
    try:
        evento_service = EventoService(db)
        eventos = await evento_service.get_eventos_proximos(limit, dias)
        
        return [EventoListResponse.from_orm(evento) for evento in eventos]
        
    except Exception as e:
        logger.error(f"Error obteniendo eventos próximos: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/{evento_id}", response_model=EventoResponse)
async def get_evento(
    evento_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene un evento por ID.
    """
    try:
        evento_service = EventoService(db)
        evento = await evento_service.get_evento_by_id(evento_id)
        
        if not evento:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evento no encontrado"
            )
        
        # Incrementar contador de vistas
        await evento_service.incrementar_vista(evento_id)
        
        return EventoResponse.from_orm(evento)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo evento {evento_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/slug/{slug}", response_model=EventoResponse)
async def get_evento_by_slug(
    slug: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene un evento por slug.
    """
    try:
        evento_service = EventoService(db)
        evento = await evento_service.get_evento_by_slug(slug)
        
        if not evento:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evento no encontrado"
            )
        
        # Incrementar contador de vistas
        await evento_service.incrementar_vista(evento.id)
        
        return EventoResponse.from_orm(evento)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo evento por slug {slug}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.put("/{evento_id}", response_model=EventoResponse)
async def update_evento(
    evento_id: int,
    evento_data: EventoUpdate,
    current_user = Depends(require_organizer),
    db: AsyncSession = Depends(get_db)
):
    """
    Actualiza un evento existente.
    
    Solo el organizador del evento puede actualizarlo.
    """
    try:
        evento_service = EventoService(db)
        
        # Verificar que el usuario sea el organizador del evento
        evento = await evento_service.get_evento_by_id(evento_id)
        if not evento:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evento no encontrado"
            )
        
        if evento.organizador_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para actualizar este evento"
            )
        
        evento_actualizado = await evento_service.update_evento(evento_id, evento_data)
        
        # Notificar actualización via WebSocket
        await notify_event_update("evento_actualizado", evento_id)
        
        return EventoResponse.from_orm(evento_actualizado)
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error actualizando evento {evento_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.delete("/{evento_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_evento(
    evento_id: int,
    current_user = Depends(require_organizer),
    db: AsyncSession = Depends(get_db)
):
    """
    Elimina un evento (soft delete).
    
    Solo el organizador del evento puede eliminarlo.
    """
    try:
        evento_service = EventoService(db)
        
        # Verificar que el usuario sea el organizador del evento
        evento = await evento_service.get_evento_by_id(evento_id)
        if not evento:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evento no encontrado"
            )
        
        if evento.organizador_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para eliminar este evento"
            )
        
        await evento_service.delete_evento(evento_id)
        
        # Notificar eliminación via WebSocket
        await notify_event_update("evento_eliminado", evento_id)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error eliminando evento {evento_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/{evento_id}/toggle-like")
async def toggle_evento_like(
    evento_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Alterna el estado de "me gusta" de un evento.
    """
    try:
        evento_service = EventoService(db)
        resultado = await evento_service.toggle_me_gusta(evento_id, current_user.id)
        
        # Notificar cambio via WebSocket
        await notify_event_update("evento_like_toggle", evento_id)
        
        return {"liked": resultado}
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error alternando like del evento {evento_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/{evento_id}/estadisticas")
async def get_evento_estadisticas(
    evento_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene estadísticas de un evento.
    """
    try:
        evento_service = EventoService(db)
        estadisticas = await evento_service.get_evento_estadisticas(evento_id)
        
        return estadisticas
        
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas del evento {evento_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


# WebSocket para actualizaciones en tiempo real
@router.websocket("/ws/{evento_id}")
async def websocket_evento(websocket: WebSocket, evento_id: int):
    """
    WebSocket para recibir actualizaciones en tiempo real de un evento.
    """
    await websocket.accept()
    active_connections.append(websocket)
    
    try:
        # Enviar confirmación de conexión
        await websocket.send_text(json.dumps({
            "type": "connection_established",
            "evento_id": evento_id,
            "message": "Conectado al evento"
        }))
        
        # Mantener conexión activa
        while True:
            # Esperar mensajes del cliente (ping/pong)
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                if message.get("type") == "ping":
                    await websocket.send_text(json.dumps({
                        "type": "pong",
                        "timestamp": message.get("timestamp")
                    }))
            except json.JSONDecodeError:
                continue
                
    except WebSocketDisconnect:
        logger.info(f"Cliente desconectado del evento {evento_id}")
    except Exception as e:
        logger.error(f"Error en WebSocket del evento {evento_id}: {e}")
    finally:
        if websocket in active_connections:
            active_connections.remove(websocket)


async def notify_event_update(event_type: str, evento_id: int):
    """
    Notifica a todos los clientes conectados sobre una actualización del evento.
    """
    if not active_connections:
        return
    
    message = {
        "type": event_type,
        "evento_id": evento_id,
        "timestamp": str(func.now())
    }
    
    # Enviar a todas las conexiones activas
    for connection in active_connections[:]:  # Copia para evitar modificar durante iteración
        try:
            await connection.send_text(json.dumps(message))
        except Exception as e:
            logger.error(f"Error enviando notificación WebSocket: {e}")
            # Remover conexión fallida
            if connection in active_connections:
                active_connections.remove(connection)
