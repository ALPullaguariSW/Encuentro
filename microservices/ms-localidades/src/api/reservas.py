"""
Router para la gestión de reservas temporales.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
import json
import logging
from datetime import datetime, timedelta

from ..database import get_db
from ..dependencies import get_current_user, get_current_active_user, validate_reserva_limits
from ..services.localidad_service import LocalidadService
from ..schemas import (
    ReservaResponse, ReservaCreate, ReservaTemporalResponse
)
from ..config import settings

logger = logging.getLogger(__name__)

router = APIRouter()

# Lista de conexiones WebSocket activas para reservas
active_reserva_connections: dict = {}  # {evento_id: [WebSocket]}


def notify_reserva_update(evento_id: int, reserva_id: int, localidad_id: int, usuario_id: int, estado: str):
    """
    Notifica a todos los clientes conectados sobre cambios en reservas.
    """
    if evento_id in active_reserva_connections:
        message = {
            "type": "reserva_update",
            "reserva_id": reserva_id,
            "localidad_id": localidad_id,
            "usuario_id": usuario_id,
            "estado": estado,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Enviar a todas las conexiones del evento
        for connection in active_reserva_connections[evento_id]:
            try:
                asyncio.create_task(connection.send_text(json.dumps(message)))
            except Exception as e:
                logger.error(f"Error enviando mensaje WebSocket de reserva: {e}")


@router.get("/", response_model=List[ReservaResponse])
async def list_reservas(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    evento_id: Optional[int] = Query(None, description="ID del evento"),
    usuario_id: Optional[int] = Query(None, description="ID del usuario"),
    activas: bool = Query(True, description="Solo reservas activas"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """
    Lista reservas con filtros opcionales.
    
    Los usuarios solo pueden ver sus propias reservas.
    Los administradores pueden ver todas las reservas.
    """
    try:
        localidad_service = LocalidadService(db)
        
        # TODO: Implementar listado de reservas con filtros
        # Por ahora retorna lista vacía
        reservas = []
        
        return [ReservaResponse.from_orm(res) for res in reservas]
        
    except Exception as e:
        logger.error(f"Error listando reservas: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/{reserva_id}", response_model=ReservaResponse)
async def get_reserva(
    reserva_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """
    Obtiene una reserva específica por ID.
    
    Los usuarios solo pueden ver sus propias reservas.
    Los administradores pueden ver cualquier reserva.
    """
    try:
        localidad_service = LocalidadService(db)
        
        # TODO: Implementar obtención de reserva específica
        # Por ahora retorna error
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reserva no encontrada"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo reserva {reserva_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/", response_model=ReservaTemporalResponse, status_code=status.HTTP_201_CREATED)
async def create_reserva(
    reserva_data: ReservaCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """
    Crea una nueva reserva temporal.
    
    Cualquier usuario autenticado puede crear reservas.
    """
    try:
        # Validar límites de reserva
        can_reserve = await validate_reserva_limits(current_user, db)
        if not can_reserve:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Has alcanzado el límite de reservas activas"
            )
        
        localidad_service = LocalidadService(db)
        
        # Crear reserva con tiempo de expiración configurado
        reserva = await localidad_service.create_reserva(
            reserva_data,
            settings.max_reserva_tiempo
        )
        
        if not reserva:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo crear la reserva"
            )
        
        # Calcular tiempo restante
        tiempo_restante = int((reserva.fecha_expiracion - datetime.utcnow()).total_seconds())
        
        # Obtener información de la localidad
        localidad = await localidad_service.get_localidad(reserva.localidad_id)
        
        # Crear respuesta
        reserva_response = ReservaTemporalResponse(
            id=reserva.id,
            localidad_id=reserva.localidad_id,
            usuario_id=reserva.usuario_id,
            estado=reserva.estado,
            fecha_expiracion=reserva.fecha_expiracion,
            tiempo_restante=tiempo_restante,
            localidad=localidad
        )
        
        # Notificar cambio vía WebSocket
        # TODO: Obtener evento_id de la localidad
        evento_id = 1  # Placeholder
        notify_reserva_update(
            evento_id,
            reserva.id,
            reserva.localidad_id,
            reserva.usuario_id,
            reserva.estado.value
        )
        
        logger.info(f"Reserva creada: {reserva.id} para usuario {current_user.id}")
        return reserva_response
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creando reserva: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.delete("/{reserva_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancelar_reserva(
    reserva_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """
    Cancela una reserva existente.
    
    Los usuarios solo pueden cancelar sus propias reservas.
    Los administradores pueden cancelar cualquier reserva.
    """
    try:
        localidad_service = LocalidadService(db)
        
        # TODO: Implementar cancelación de reserva específica
        # Por ahora retorna error
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reserva no encontrada"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelando reserva {reserva_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/usuario/{usuario_id}/activas", response_model=List[ReservaTemporalResponse])
async def get_reservas_usuario(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """
    Obtiene las reservas activas de un usuario específico.
    
    Los usuarios solo pueden ver sus propias reservas.
    Los administradores pueden ver las reservas de cualquier usuario.
    """
    try:
        # Verificar permisos
        if current_user.id != usuario_id:
            # TODO: Verificar si es administrador
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para ver estas reservas"
            )
        
        localidad_service = LocalidadService(db)
        
        # TODO: Implementar obtención de reservas del usuario
        # Por ahora retorna lista vacía
        reservas = []
        
        # Convertir a respuesta con tiempo restante
        reservas_con_tiempo = []
        for reserva in reservas:
            tiempo_restante = int((reserva.fecha_expiracion - datetime.utcnow()).total_seconds())
            if tiempo_restante > 0:  # Solo reservas activas
                localidad = await localidad_service.get_localidad(reserva.localidad_id)
                reserva_response = ReservaTemporalResponse(
                    id=reserva.id,
                    localidad_id=reserva.localidad_id,
                    usuario_id=reserva.usuario_id,
                    estado=reserva.estado,
                    fecha_expiracion=reserva.fecha_expiracion,
                    tiempo_restante=tiempo_restante,
                    localidad=localidad
                )
                reservas_con_tiempo.append(reserva_response)
        
        return reservas_con_tiempo
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo reservas del usuario {usuario_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/{reserva_id}/renovar", response_model=ReservaTemporalResponse)
async def renovar_reserva(
    reserva_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """
    Renueva una reserva existente extendiendo su tiempo de expiración.
    
    Los usuarios solo pueden renovar sus propias reservas.
    """
    try:
        localidad_service = LocalidadService(db)
        
        # TODO: Implementar renovación de reserva
        # Por ahora retorna error
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reserva no encontrada"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error renovando reserva {reserva_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.websocket("/ws/{evento_id}")
async def websocket_reservas(websocket: WebSocket, evento_id: int):
    """
    WebSocket para recibir actualizaciones en tiempo real de reservas de un evento.
    """
    await websocket.accept()
    
    # Agregar conexión a la lista del evento
    if evento_id not in active_reserva_connections:
        active_reserva_connections[evento_id] = []
    active_reserva_connections[evento_id].append(websocket)
    
    try:
        # Enviar confirmación de conexión
        await websocket.send_text(json.dumps({
            "type": "connection_established",
            "evento_id": evento_id,
            "message": "Conectado a las reservas del evento"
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
        logger.info(f"Cliente desconectado de las reservas del evento {evento_id}")
    except Exception as e:
        logger.error(f"Error en WebSocket de reservas del evento {evento_id}: {e}")
    finally:
        # Remover conexión de la lista
        if evento_id in active_reserva_connections and websocket in active_reserva_connections[evento_id]:
            active_reserva_connections[evento_id].remove(websocket)
            
            # Limpiar lista vacía
            if not active_reserva_connections[evento_id]:
                del active_reserva_connections[evento_id]


# Importar asyncio para las tareas WebSocket
import asyncio
