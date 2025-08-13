"""
Router principal para la gestión de localidades.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
import json
import logging
from datetime import datetime

from ..database import get_db
from ..dependencies import get_current_user, require_admin, validate_localidad_access
from ..services.localidad_service import LocalidadService
from ..schemas import (
    LocalidadResponse, LocalidadCreate, LocalidadUpdate,
    LocalidadDisponibilidadResponse, MapaAsientosResponse,
    EstadisticasLocalidadesResponse, FiltroLocalidades,
    PaginacionLocalidades, WebSocketLocalidadUpdate
)

logger = logging.getLogger(__name__)

router = APIRouter()

# Lista de conexiones WebSocket activas por evento
active_connections: dict = {}  # {evento_id: [WebSocket]}


def notify_localidad_update(evento_id: int, localidad_id: int, estado: str, usuario_id: Optional[int] = None):
    """
    Notifica a todos los clientes conectados sobre cambios en localidades.
    """
    if evento_id in active_connections:
        message = WebSocketLocalidadUpdate(
            tipo="localidad_update",
            localidad_id=localidad_id,
            estado=estado,
            usuario_id=usuario_id,
            timestamp=datetime.utcnow()
        )
        
        # Enviar a todas las conexiones del evento
        for connection in active_connections[evento_id]:
            try:
                asyncio.create_task(connection.send_text(message.json()))
            except Exception as e:
                logger.error(f"Error enviando mensaje WebSocket: {e}")


@router.get("/", response_model=List[LocalidadResponse])
async def list_localidades(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    evento_id: Optional[int] = Query(None, description="ID del evento"),
    estado: Optional[str] = Query(None, description="Estado de la localidad"),
    activo: Optional[bool] = Query(True, description="Solo localidades activas"),
    db: AsyncSession = Depends(get_db)
):
    """
    Lista todas las localidades con filtros opcionales.
    """
    try:
        localidad_service = LocalidadService(db)
        
        # Aplicar filtros
        if evento_id:
            localidades = await localidad_service.list_localidades_by_evento(
                evento_id, skip, limit
            )
        else:
            # TODO: Implementar listado general de localidades
            localidades = []
        
        return [LocalidadResponse.from_orm(loc) for loc in localidades]
        
    except Exception as e:
        logger.error(f"Error listando localidades: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/{localidad_id}", response_model=LocalidadResponse)
async def get_localidad(
    localidad_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene una localidad específica por ID.
    """
    try:
        localidad_service = LocalidadService(db)
        localidad = await localidad_service.get_localidad(localidad_id)
        
        if not localidad:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Localidad no encontrada"
            )
        
        return LocalidadResponse.from_orm(localidad)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo localidad {localidad_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/", response_model=LocalidadResponse, status_code=status.HTTP_201_CREATED)
async def create_localidad(
    localidad_data: LocalidadCreate,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Crea una nueva localidad.
    
    Solo administradores pueden crear localidades.
    """
    try:
        localidad_service = LocalidadService(db)
        localidad = await localidad_service.create_localidad(localidad_data)
        
        # Notificar cambio vía WebSocket
        notify_localidad_update(
            localidad.evento_id,
            localidad.id,
            localidad.estado.value,
            current_user.id
        )
        
        return LocalidadResponse.from_orm(localidad)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creando localidad: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.put("/{localidad_id}", response_model=LocalidadResponse)
async def update_localidad(
    localidad_id: int,
    localidad_data: LocalidadUpdate,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Actualiza una localidad existente.
    
    Solo administradores pueden actualizar localidades.
    """
    try:
        localidad_service = LocalidadService(db)
        
        # Obtener localidad actual para notificar cambio
        localidad_actual = await localidad_service.get_localidad(localidad_id)
        if not localidad_actual:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Localidad no encontrada"
            )
        
        # Actualizar localidad
        localidad = await localidad_service.update_localidad_estado(
            localidad_id,
            localidad_data.estado,
            current_user.id,
            "Actualización manual"
        )
        
        if not localidad:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Localidad no encontrada"
            )
        
        # Notificar cambio vía WebSocket
        notify_localidad_update(
            localidad.evento_id,
            localidad.id,
            localidad.estado.value,
            current_user.id
        )
        
        return LocalidadResponse.from_orm(localidad)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error actualizando localidad {localidad_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.delete("/{localidad_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_localidad(
    localidad_id: int,
    current_user = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Elimina una localidad (soft delete).
    
    Solo administradores pueden eliminar localidades.
    """
    try:
        localidad_service = LocalidadService(db)
        
        # Obtener localidad para notificar cambio
        localidad = await localidad_service.get_localidad(localidad_id)
        if not localidad:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Localidad no encontrada"
            )
        
        # Soft delete
        success = await localidad_service.update_localidad_estado(
            localidad_id,
            "mantenimiento",  # Cambiar a estado de mantenimiento
            current_user.id,
            "Localidad eliminada"
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Localidad no encontrada"
            )
        
        # Notificar cambio vía WebSocket
        notify_localidad_update(
            localidad.evento_id,
            localidad_id,
            "mantenimiento",
            current_user.id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error eliminando localidad {localidad_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/evento/{evento_id}/mapa", response_model=MapaAsientosResponse)
async def get_mapa_asientos_evento(
    evento_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene el mapa completo de asientos para un evento específico.
    """
    try:
        localidad_service = LocalidadService(db)
        mapa = await localidad_service.get_mapa_asientos_evento(evento_id)
        
        return MapaAsientosResponse(**mapa)
        
    except Exception as e:
        logger.error(f"Error obteniendo mapa de asientos del evento {evento_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/evento/{evento_id}/estadisticas", response_model=EstadisticasLocalidadesResponse)
async def get_estadisticas_evento(
    evento_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene estadísticas de localidades para un evento específico.
    """
    try:
        localidad_service = LocalidadService(db)
        estadisticas = await localidad_service.get_estadisticas_evento(evento_id)
        
        return EstadisticasLocalidadesResponse(**estadisticas)
        
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas del evento {evento_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/evento/{evento_id}/disponibilidad", response_model=List[LocalidadDisponibilidadResponse])
async def get_disponibilidad_evento(
    evento_id: int,
    estado: Optional[str] = Query("disponible", description="Estado de las localidades"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene la disponibilidad de localidades para un evento específico.
    """
    try:
        localidad_service = LocalidadService(db)
        
        # Convertir string a enum
        estado_enum = None
        if estado:
            try:
                estado_enum = EstadoLocalidad(estado)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Estado inválido: {estado}"
                )
        
        localidades = await localidad_service.list_localidades_by_evento(
            evento_id, skip, limit, estado_enum
        )
        
        # TODO: Implementar respuesta completa con información de asientos, filas, etc.
        return [LocalidadResponse.from_orm(loc) for loc in localidades]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo disponibilidad del evento {evento_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.websocket("/ws/{evento_id}")
async def websocket_localidades(websocket: WebSocket, evento_id: int):
    """
    WebSocket para recibir actualizaciones en tiempo real de localidades de un evento.
    """
    await websocket.accept()
    
    # Agregar conexión a la lista del evento
    if evento_id not in active_connections:
        active_connections[evento_id] = []
    active_connections[evento_id].append(websocket)
    
    try:
        # Enviar confirmación de conexión
        await websocket.send_text(json.dumps({
            "type": "connection_established",
            "evento_id": evento_id,
            "message": "Conectado a las localidades del evento"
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
        logger.info(f"Cliente desconectado de las localidades del evento {evento_id}")
    except Exception as e:
        logger.error(f"Error en WebSocket de localidades del evento {evento_id}: {e}")
    finally:
        # Remover conexión de la lista
        if evento_id in active_connections and websocket in active_connections[evento_id]:
            active_connections[evento_id].remove(websocket)
            
            # Limpiar lista vacía
            if not active_connections[evento_id]:
                del active_connections[evento_id]


# Importar asyncio para las tareas WebSocket
import asyncio
