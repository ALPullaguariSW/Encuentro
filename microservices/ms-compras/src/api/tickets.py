import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import get_current_active_user, require_admin
from ..schemas import TicketCreate, TicketResponse, TicketUpdate
from ..services.compra_service import CompraService

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
async def create_ticket(
    ticket_data: TicketCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Crea un nuevo ticket."""
    try:
        compra_service = CompraService(db)
        ticket = await compra_service.create_ticket(ticket_data)
        return TicketResponse.from_orm(ticket)
    except Exception as e:
        logger.error(f"Error creando ticket: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/", response_model=List[TicketResponse])
async def list_tickets(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    transaccion_id: Optional[int] = Query(None),
    localidad_id: Optional[int] = Query(None),
    estado: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Lista tickets con filtros opcionales."""
    try:
        compra_service = CompraService(db)
        tickets = await compra_service.list_tickets(skip, limit, transaccion_id, localidad_id, estado)
        return [TicketResponse.from_orm(ticket) for ticket in tickets]
    except Exception as e:
        logger.error(f"Error listando tickets: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/{ticket_id}", response_model=TicketResponse)
async def get_ticket(
    ticket_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Obtiene un ticket específico por ID."""
    try:
        compra_service = CompraService(db)
        ticket = await compra_service.get_ticket(ticket_id)
        
        if not ticket:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket no encontrado")
        
        return TicketResponse.from_orm(ticket)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo ticket {ticket_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.put("/{ticket_id}", response_model=TicketResponse)
async def update_ticket(
    ticket_id: int,
    ticket_update: TicketUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Actualiza un ticket existente. Solo administradores."""
    try:
        compra_service = CompraService(db)
        updated_ticket = await compra_service.update_ticket(ticket_id, ticket_update)
        return TicketResponse.from_orm(updated_ticket)
    except Exception as e:
        logger.error(f"Error actualizando ticket {ticket_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.delete("/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_ticket(
    ticket_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Elimina un ticket. Solo administradores."""
    try:
        compra_service = CompraService(db)
        await compra_service.delete_ticket(ticket_id)
    except Exception as e:
        logger.error(f"Error eliminando ticket {ticket_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/codigo/{codigo_ticket}", response_model=TicketResponse)
async def get_ticket_by_code(
    codigo_ticket: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Obtiene un ticket por su código."""
    try:
        compra_service = CompraService(db)
        ticket = await compra_service.get_ticket_by_code(codigo_ticket)
        
        if not ticket:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket no encontrado")
        
        return TicketResponse.from_orm(ticket)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo ticket por código {codigo_ticket}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.post("/{ticket_id}/validar", response_model=dict)
async def validar_ticket(
    ticket_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Valida un ticket para su uso."""
    try:
        compra_service = CompraService(db)
        resultado = await compra_service.validar_ticket(ticket_id)
        return resultado
    except Exception as e:
        logger.error(f"Error validando ticket {ticket_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.post("/{ticket_id}/cancelar", response_model=TicketResponse)
async def cancelar_ticket(
    ticket_id: int,
    motivo: str = Query(..., description="Motivo de la cancelación"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """Cancela un ticket. Solo administradores."""
    try:
        compra_service = CompraService(db)
        ticket = await compra_service.cancelar_ticket(ticket_id, motivo)
        return TicketResponse.from_orm(ticket)
    except Exception as e:
        logger.error(f"Error cancelando ticket {ticket_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")


@router.get("/transaccion/{transaccion_id}", response_model=List[TicketResponse])
async def get_tickets_by_transaccion(
    transaccion_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Obtiene todos los tickets de una transacción específica."""
    try:
        compra_service = CompraService(db)
        tickets = await compra_service.get_tickets_by_transaccion(transaccion_id)
        return [TicketResponse.from_orm(ticket) for ticket in tickets]
    except Exception as e:
        logger.error(f"Error obteniendo tickets de transacción {transaccion_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno del servidor")
