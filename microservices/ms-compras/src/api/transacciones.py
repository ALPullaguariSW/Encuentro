import json
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.websockets import WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import get_current_active_user
from ..schemas import (
    TransaccionCreate, TransaccionResponse, TransaccionUpdate, TransaccionResumenResponse,
    ProcesarPagoRequest, ProcesarPagoResponse, FiltroTransaccion, PaginacionTransaccion
)
from ..services.compra_service import CompraService
from ..models import EstadoTransaccion

logger = logging.getLogger(__name__)

router = APIRouter()

# Almacenamiento de conexiones WebSocket activas para transacciones
active_transaccion_connections: dict = {}


def notify_transaccion_update(evento_id: int, transaccion_id: int, usuario_id: int, estado: str, total: float, metodo_pago: str):
    """Notifica actualizaciones de transacciones a todos los clientes conectados."""
    if evento_id in active_transaccion_connections:
        message = {
            "tipo": "transaccion_update",
            "transaccion_id": transaccion_id,
            "usuario_id": usuario_id,
            "evento_id": evento_id,
            "estado": estado,
            "total": total,
            "metodo_pago": metodo_pago,
            "timestamp": time.time()
        }
        for connection in active_transaccion_connections[evento_id]:
            try:
                connection.send_json(message)
            except Exception as e:
                logger.error(f"Error enviando notificación WebSocket: {e}")


# WebSocket para actualizaciones en tiempo real de transacciones
@router.websocket("/ws/{evento_id}")
async def websocket_transacciones(websocket: WebSocket, evento_id: int):
    """WebSocket para recibir actualizaciones en tiempo real de transacciones."""
    await websocket.accept()
    
    if evento_id not in active_transaccion_connections:
        active_transaccion_connections[evento_id] = []
    active_transaccion_connections[evento_id].append(websocket)
    
    try:
        await websocket.send_json({
            "type": "connection_established",
            "evento_id": evento_id,
            "message": "Conectado a las transacciones del evento"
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
        logger.info(f"Cliente desconectado de las transacciones del evento {evento_id}")
    except Exception as e:
        logger.error(f"Error en WebSocket de transacciones del evento {evento_id}: {e}")
    finally:
        if evento_id in active_transaccion_connections and websocket in active_transaccion_connections[evento_id]:
            active_transaccion_connections[evento_id].remove(websocket)
            if not active_transaccion_connections[evento_id]:
                del active_transaccion_connections[evento_id]


# Endpoints de Transacciones
@router.post("/", response_model=TransaccionResponse, status_code=status.HTTP_201_CREATED)
async def create_transaccion(
    transaccion_data: TransaccionCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Crea una nueva transacción."""
    try:
        compra_service = CompraService(db)
        transaccion = await compra_service.create_transaccion(transaccion_data, current_user.id)
        
        # Notificar actualización vía WebSocket
        notify_transaccion_update(
            transaccion.evento_id, transaccion.id, transaccion.usuario_id,
            transaccion.estado.value, float(transaccion.total), transaccion.metodo_pago.value
        )
        
        return TransaccionResponse.from_orm(transaccion)
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error creando transacción: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/", response_model=List[TransaccionResumenResponse])
async def list_transacciones(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    usuario_id: Optional[int] = Query(None),
    evento_id: Optional[int] = Query(None),
    estado: Optional[EstadoTransaccion] = Query(None),
    metodo_pago: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Lista transacciones con filtros opcionales."""
    try:
        compra_service = CompraService(db)
        
        # Solo usuarios admin pueden ver todas las transacciones
        if not usuario_id and not current_user.is_admin:
            usuario_id = current_user.id
        
        transacciones = await compra_service.list_transacciones(
            skip=skip, limit=limit, usuario_id=usuario_id,
            evento_id=evento_id, estado=estado, metodo_pago=metodo_pago
        )
        
        return [TransaccionResumenResponse.from_orm(transaccion) for transaccion in transacciones]
        
    except Exception as e:
        logger.error(f"Error listando transacciones: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/{transaccion_id}", response_model=TransaccionResponse)
async def get_transaccion(
    transaccion_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Obtiene una transacción específica por ID."""
    try:
        compra_service = CompraService(db)
        transaccion = await compra_service.get_transaccion(transaccion_id)
        
        if not transaccion:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transacción no encontrada")
        
        # Verificar acceso (solo el propietario o admin puede ver)
        if transaccion.usuario_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a esta transacción")
        
        return TransaccionResponse.from_orm(transaccion)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo transacción {transaccion_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.put("/{transaccion_id}", response_model=TransaccionResponse)
async def update_transaccion(
    transaccion_id: int,
    transaccion_update: TransaccionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Actualiza una transacción existente."""
    try:
        compra_service = CompraService(db)
        transaccion = await compra_service.get_transaccion(transaccion_id)
        
        if not transaccion:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transacción no encontrada")
        
        # Verificar acceso
        if transaccion.usuario_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a esta transacción")
        
        updated_transaccion = await compra_service.update_transaccion(transaccion_id, transaccion_update)
        
        # Notificar actualización vía WebSocket
        notify_transaccion_update(
            updated_transaccion.evento_id, updated_transaccion.id, updated_transaccion.usuario_id,
            updated_transaccion.estado.value, float(updated_transaccion.total), updated_transaccion.metodo_pago.value
        )
        
        return TransaccionResponse.from_orm(updated_transaccion)
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error actualizando transacción {transaccion_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.delete("/{transaccion_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaccion(
    transaccion_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Elimina una transacción (soft delete)."""
    try:
        compra_service = CompraService(db)
        transaccion = await compra_service.get_transaccion(transaccion_id)
        
        if not transaccion:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transacción no encontrada")
        
        # Verificar acceso
        if transaccion.usuario_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a esta transacción")
        
        await compra_service.delete_transaccion(transaccion_id)
        
        # Notificar actualización vía WebSocket
        notify_transaccion_update(
            transaccion.evento_id, transaccion_id, transaccion.usuario_id,
            "eliminada", float(transaccion.total), transaccion.metodo_pago.value
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error eliminando transacción {transaccion_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


# Endpoints especializados
@router.post("/procesar-pago", response_model=ProcesarPagoResponse, status_code=status.HTTP_201_CREATED)
async def procesar_pago(
    pago_data: ProcesarPagoRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Procesa un pago completo desde el carrito hasta la generación de tickets."""
    try:
        compra_service = CompraService(db)
        
        # Crear transacción
        transaccion = await compra_service.create_transaccion(
            TransaccionCreate(
                carrito_id=pago_data.carrito_id,
                metodo_pago=pago_data.metodo_pago,
                datos_pago=pago_data.datos_pago
            ),
            current_user.id
        )
        
        # Procesar pago
        pago = await compra_service.procesar_pago(transaccion.id, pago_data.datos_pago)
        
        # Generar tickets
        tickets = await compra_service.generate_tickets_for_transaction(transaccion.id)
        
        # Confirmar transacción
        await compra_service.update_transaccion_estado(
            transaccion.id, EstadoTransaccion.COMPLETADA
        )
        
        # Notificar actualización vía WebSocket
        notify_transaccion_update(
            transaccion.evento_id, transaccion.id, transaccion.usuario_id,
            "completada", float(transaccion.total), transaccion.metodo_pago.value
        )
        
        return ProcesarPagoResponse(
            transaccion_id=transaccion.id,
            numero_transaccion=transaccion.numero_transaccion,
            estado=transaccion.estado,
            total=transaccion.total,
            moneda=transaccion.moneda,
            tickets_generados=len(tickets),
            mensaje="Pago procesado correctamente"
        )
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error procesando pago: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.post("/{transaccion_id}/confirmar", response_model=TransaccionResponse)
async def confirmar_transaccion(
    transaccion_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Confirma una transacción pendiente."""
    try:
        compra_service = CompraService(db)
        transaccion = await compra_service.get_transaccion(transaccion_id)
        
        if not transaccion:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transacción no encontrada")
        
        # Verificar acceso
        if transaccion.usuario_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a esta transacción")
        
        if transaccion.estado != EstadoTransaccion.PENDIENTE:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Solo se pueden confirmar transacciones pendientes")
        
        updated_transaccion = await compra_service.update_transaccion_estado(
            transaccion_id, EstadoTransaccion.COMPLETADA
        )
        
        # Notificar actualización vía WebSocket
        notify_transaccion_update(
            updated_transaccion.evento_id, updated_transaccion.id, updated_transaccion.usuario_id,
            updated_transaccion.estado.value, float(updated_transaccion.total), updated_transaccion.metodo_pago.value
        )
        
        return TransaccionResponse.from_orm(updated_transaccion)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error confirmando transacción {transaccion_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.post("/{transaccion_id}/cancelar", response_model=TransaccionResponse)
async def cancelar_transaccion(
    transaccion_id: int,
    motivo: str = Query(..., description="Motivo de la cancelación"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Cancela una transacción."""
    try:
        compra_service = CompraService(db)
        transaccion = await compra_service.get_transaccion(transaccion_id)
        
        if not transaccion:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transacción no encontrada")
        
        # Verificar acceso
        if transaccion.usuario_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a esta transacción")
        
        if transaccion.estado in [EstadoTransaccion.CANCELADA, EstadoTransaccion.REEMBOLSADA]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="La transacción ya está cancelada o reembolsada")
        
        updated_transaccion = await compra_service.update_transaccion_estado(
            transaccion_id, EstadoTransaccion.CANCELADA, motivo
        )
        
        # Notificar actualización vía WebSocket
        notify_transaccion_update(
            updated_transaccion.evento_id, updated_transaccion.id, updated_transaccion.usuario_id,
            updated_transaccion.estado.value, float(updated_transaccion.total), updated_transaccion.metodo_pago.value
        )
        
        return TransaccionResponse.from_orm(updated_transaccion)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelando transacción {transaccion_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/usuario/{usuario_id}/historial", response_model=List[TransaccionResumenResponse])
async def get_historial_usuario(
    usuario_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Obtiene el historial de transacciones de un usuario."""
    try:
        # Solo el propio usuario o admin puede ver su historial
        if usuario_id != current_user.id and not current_user.is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a este historial")
        
        compra_service = CompraService(db)
        transacciones = await compra_service.get_historial_usuario(usuario_id, skip, limit)
        
        return [TransaccionResumenResponse.from_orm(transaccion) for transaccion in transacciones]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo historial del usuario {usuario_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/evento/{evento_id}/resumen", response_model=dict)
async def get_resumen_evento(
    evento_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Obtiene un resumen de transacciones para un evento específico."""
    try:
        compra_service = CompraService(db)
        resumen = await compra_service.get_resumen_evento(evento_id)
        
        return resumen
        
    except Exception as e:
        logger.error(f"Error obteniendo resumen del evento {evento_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


# Importar time para las notificaciones WebSocket
import time
