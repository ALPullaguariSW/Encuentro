from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer
import httpx
from ..core.config import settings

router = APIRouter()
security = HTTPBearer()

@router.get("/")
async def list_eventos():
    """Listar todos los eventos"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.eventos_service_url}/eventos/",
                timeout=settings.request_timeout
            )
            return response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Servicio de eventos no disponible")

@router.get("/{evento_id}")
async def get_evento(evento_id: int):
    """Obtener evento por ID"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.eventos_service_url}/eventos/{evento_id}",
                timeout=settings.request_timeout
            )
            return response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Servicio de eventos no disponible")

@router.post("/")
async def create_evento(evento_data: dict, token: str = Depends(security)):
    """Crear nuevo evento"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.eventos_service_url}/eventos/",
                json=evento_data,
                headers={"Authorization": f"Bearer {token.credentials}"},
                timeout=settings.request_timeout
            )
            return response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Servicio de eventos no disponible")
