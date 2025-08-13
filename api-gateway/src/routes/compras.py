from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer
import httpx
from ..core.config import settings

router = APIRouter()
security = HTTPBearer()

@router.post("/tickets")
async def create_ticket(ticket_data: dict, token: str = Depends(security)):
    """Crear nuevo ticket de compra"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.compras_service_url}/tickets/",
                json=ticket_data,
                headers={"Authorization": f"Bearer {token.credentials}"},
                timeout=settings.request_timeout
            )
            return response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Servicio de compras no disponible")

@router.get("/tickets/{ticket_id}")
async def get_ticket(ticket_id: int, token: str = Depends(security)):
    """Obtener ticket por ID"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.compras_service_url}/tickets/{ticket_id}",
                headers={"Authorization": f"Bearer {token.credentials}"},
                timeout=settings.request_timeout
            )
            return response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Servicio de compras no disponible")
