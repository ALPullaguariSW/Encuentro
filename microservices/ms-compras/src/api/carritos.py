import json
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.websockets import WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import get_current_active_user
from ..schemas import (
    CarritoCreate, CarritoResponse, CarritoUpdate, CarritoResumenResponse,
    CarritoItemCreate, CarritoItemResponse, FiltroCarrito, PaginacionCarrito
)
from ..services.compra_service import CompraService
from ..models import EstadoCarrito

logger = logging.getLogger(__name__)

router = APIRouter()

# Almacenamiento de conexiones WebSocket activas para carritos
active_carrito_connections: dict = {}


def notify_carrito_update(evento_id: int, carrito_id: int, usuario_id: int, estado: str, total: float, items_count: int):
    """Notifica actualizaciones del carrito a todos los clientes conectados."""
    if evento_id in active_carrito_connections:
        message = {
            "tipo": "carrito_update",
            "carrito_id": carrito_id,
            "usuario_id": usuario_id,
            "evento_id": evento_id,
            "estado": estado,
            "total": total,
            "items_count": items_count,
            "timestamp": time.time()
        }
        for connection in active_carrito_connections[evento_id]:
            try:
                connection.send_json(message)
            except Exception as e:
                logger.error(f"Error enviando notificación WebSocket: {e}")


# WebSocket para actualizaciones en tiempo real de carritos
@router.websocket("/ws/{evento_id}")
async def websocket_carritos(websocket: WebSocket, evento_id: int):
    """WebSocket para recibir actualizaciones en tiempo real de carritos."""
    await websocket.accept()
    
    if evento_id not in active_carrito_connections:
        active_carrito_connections[evento_id] = []
    active_carrito_connections[evento_id].append(websocket)
    
    try:
        await websocket.send_json({
            "type": "connection_established",
            "evento_id": evento_id,
            "message": "Conectado a los carritos del evento"
        })
        
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                if message.get("type") == "ping":
                    await websocket.send_json({
                        "type": "pong",
                        "timestamp": message.get("timestamp")
                    })
            except json.JSONDecodeError:
                continue
                
    except WebSocketDisconnect:
        logger.info(f"Cliente desconectado de los carritos del evento {evento_id}")
    except Exception as e:
        logger.error(f"Error en WebSocket de carritos del evento {evento_id}: {e}")
    finally:
        if evento_id in active_carrito_connections and websocket in active_carrito_connections[evento_id]:
            active_carrito_connections[evento_id].remove(websocket)
            if not active_carrito_connections[evento_id]:
                del active_carrito_connections[evento_id]


# Endpoints de Carritos
@router.post("/", response_model=CarritoResponse, status_code=status.HTTP_201_CREATED)
async def create_carrito(
    carrito_data: CarritoCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Crea un nuevo carrito de compras."""
    try:
        compra_service = CompraService(db)
        carrito = await compra_service.create_carrito(carrito_data, current_user.id)
        
        # Notificar actualización vía WebSocket
        notify_carrito_update(
            carrito.evento_id, carrito.id, carrito.usuario_id,
            carrito.estado.value, float(carrito.total), len(carrito.items)
        )
        
        return CarritoResponse.from_orm(carrito)
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error creando carrito: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/", response_model=List[CarritoResumenResponse])
async def list_carritos(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    usuario_id: Optional[int] = Query(None),
    evento_id: Optional[int] = Query(None),
    estado: Optional[EstadoCarrito] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Lista carritos con filtros opcionales."""
    try:
        compra_service = CompraService(db)
        
        # Solo usuarios admin pueden ver todos los carritos
        if not usuario_id and not current_user.is_admin:
            usuario_id = current_user.id
        
        carritos = await compra_service.list_carritos(
            skip=skip, limit=limit, usuario_id=usuario_id,
            evento_id=evento_id, estado=estado
        )
        
        return [CarritoResumenResponse.from_orm(carrito) for carrito in carritos]
        
    except Exception as e:
        logger.error(f"Error listando carritos: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/{carrito_id}", response_model=CarritoResponse)
async def get_carrito(
    carrito_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Obtiene un carrito específico por ID."""
    try:
        compra_service = CompraService(db)
        carrito = await compra_service.get_carrito(carrito_id)
        
        if not carrito:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrito no encontrado")
        
        # Verificar acceso (solo el propietario o admin puede ver)
        if carrito.usuario_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a este carrito")
        
        return CarritoResponse.from_orm(carrito)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo carrito {carrito_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.put("/{carrito_id}", response_model=CarritoResponse)
async def update_carrito(
    carrito_id: int,
    carrito_update: CarritoUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Actualiza un carrito existente."""
    try:
        compra_service = CompraService(db)
        carrito = await compra_service.get_carrito(carrito_id)
        
        if not carrito:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrito no encontrado")
        
        # Verificar acceso
        if carrito.usuario_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a este carrito")
        
        updated_carrito = await compra_service.update_carrito(carrito_id, carrito_update)
        
        # Notificar actualización vía WebSocket
        notify_carrito_update(
            updated_carrito.evento_id, updated_carrito.id, updated_carrito.usuario_id,
            updated_carrito.estado.value, float(updated_carrito.total), len(updated_carrito.items)
        )
        
        return CarritoResponse.from_orm(updated_carrito)
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error actualizando carrito {carrito_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.delete("/{carrito_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_carrito(
    carrito_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Elimina un carrito (soft delete)."""
    try:
        compra_service = CompraService(db)
        carrito = await compra_service.get_carrito(carrito_id)
        
        if not carrito:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrito no encontrado")
        
        # Verificar acceso
        if carrito.usuario_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a este carrito")
        
        await compra_service.delete_carrito(carrito_id)
        
        # Notificar actualización vía WebSocket
        notify_carrito_update(
            carrito.evento_id, carrito_id, carrito.usuario_id,
            "eliminado", 0.0, 0
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error eliminando carrito {carrito_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


# Endpoints de Items del Carrito
@router.post("/{carrito_id}/items", response_model=CarritoItemResponse, status_code=status.HTTP_201_CREATED)
async def add_item_carrito(
    carrito_id: int,
    item_data: CarritoItemCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Agrega un item al carrito."""
    try:
        compra_service = CompraService(db)
        carrito = await compra_service.get_carrito(carrito_id)
        
        if not carrito:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrito no encontrado")
        
        # Verificar acceso
        if carrito.usuario_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a este carrito")
        
        item = await compra_service.add_item_carrito(carrito_id, item_data)
        
        # Notificar actualización vía WebSocket
        notify_carrito_update(
            carrito.evento_id, carrito_id, carrito.usuario_id,
            carrito.estado.value, float(carrito.total), len(carrito.items) + 1
        )
        
        return CarritoItemResponse.from_orm(item)
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error agregando item al carrito: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.delete("/{carrito_id}/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_item_carrito(
    carrito_id: int,
    item_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Elimina un item del carrito."""
    try:
        compra_service = CompraService(db)
        carrito = await compra_service.get_carrito(carrito_id)
        
        if not carrito:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrito no encontrado")
        
        # Verificar acceso
        if carrito.usuario_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a este carrito")
        
        success = await compra_service.remove_item_carrito(carrito_id, item_id)
        
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item no encontrado")
        
        # Notificar actualización vía WebSocket
        notify_carrito_update(
            carrito.evento_id, carrito_id, carrito.usuario_id,
            carrito.estado.value, float(carrito.total), len(carrito.items) - 1
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error eliminando item del carrito: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/{carrito_id}/items", response_model=List[CarritoItemResponse])
async def list_carrito_items(
    carrito_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Lista todos los items de un carrito."""
    try:
        compra_service = CompraService(db)
        carrito = await compra_service.get_carrito(carrito_id)
        
        if not carrito:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrito no encontrado")
        
        # Verificar acceso
        if carrito.usuario_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a este carrito")
        
        return [CarritoItemResponse.from_orm(item) for item in carrito.items]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listando items del carrito {carrito_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


# Endpoints especializados
@router.get("/usuario/{usuario_id}/activo", response_model=Optional[CarritoResumenResponse])
async def get_carrito_activo_usuario(
    usuario_id: int,
    evento_id: int = Query(..., description="ID del evento"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Obtiene el carrito activo de un usuario para un evento específico."""
    try:
        # Solo el propio usuario o admin puede ver su carrito activo
        if usuario_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a este carrito")
        
        compra_service = CompraService(db)
        carrito = await compra_service.get_carrito_activo_usuario_evento(usuario_id, evento_id)
        
        if not carrito:
            return None
        
        return CarritoResumenResponse.from_orm(carrito)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo carrito activo: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.post("/{carrito_id}/limpiar", status_code=status.HTTP_200_OK)
async def limpiar_carrito(
    carrito_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Limpia todos los items de un carrito."""
    try:
        compra_service = CompraService(db)
        carrito = await compra_service.get_carrito(carrito_id)
        
        if not carrito:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrito no encontrado")
        
        # Verificar acceso
        if carrito.usuario_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a este carrito")
        
        await compra_service.limpiar_carrito(carrito_id)
        
        # Notificar actualización vía WebSocket
        notify_carrito_update(
            carrito.evento_id, carrito_id, carrito.usuario_id,
            carrito.estado.value, 0.0, 0
        )
        
        return {"message": "Carrito limpiado correctamente"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error limpiando carrito {carrito_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.post("/{carrito_id}/abandonar", status_code=status.HTTP_200_OK)
async def abandonar_carrito(
    carrito_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Marca un carrito como abandonado."""
    try:
        compra_service = CompraService(db)
        carrito = await compra_service.get_carrito(carrito_id)
        
        if not carrito:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrito no encontrado")
        
        # Verificar acceso
        if carrito.usuario_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a este carrito")
        
        await compra_service.abandonar_carrito(carrito_id)
        
        # Notificar actualización vía WebSocket
        notify_carrito_update(
            carrito.evento_id, carrito_id, carrito.usuario_id,
            "abandonado", float(carrito.total), len(carrito.items)
        )
        
        return {"message": "Carrito marcado como abandonado"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error abandonando carrito {carrito_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


# Importar time para las notificaciones WebSocket
import time
