from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer
import httpx
from ..core.config import settings

router = APIRouter()
security = HTTPBearer()

@router.get("/venues")
async def list_venues():
    """Listar todos los venues"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.localidades_service_url}/venues/",
                timeout=settings.request_timeout
            )
            return response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Servicio de localidades no disponible")

@router.get("/venues/{venue_id}/salas")
async def list_salas(venue_id: int):
    """Listar salas de un venue"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.localidades_service_url}/venues/{venue_id}/salas",
                timeout=settings.request_timeout
            )
            return response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Servicio de localidades no disponible")
