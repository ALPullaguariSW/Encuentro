from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer
import httpx
from ..core.config import settings

router = APIRouter()
security = HTTPBearer()

@router.get("/status")
async def get_sync_status(token: str = Depends(security)):
    """Obtener estado de sincronización"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.sync_service_url}/status/system",
                headers={"Authorization": f"Bearer {token.credentials}"},
                timeout=settings.request_timeout
            )
            return response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Servicio de sincronización no disponible")

@router.post("/run")
async def run_sync(sync_type: str, token: str = Depends(security)):
    """Ejecutar sincronización manual"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.sync_service_url}/sync/run/{sync_type}",
                headers={"Authorization": f"Bearer {token.credentials}"},
                timeout=settings.request_timeout
            )
            return response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Servicio de sincronización no disponible")
