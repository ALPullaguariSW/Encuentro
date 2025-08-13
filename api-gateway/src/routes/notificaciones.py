from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer
import httpx
from ..core.config import settings

router = APIRouter()
security = HTTPBearer()

@router.post("/send")
async def send_notification(notification_data: dict, token: str = Depends(security)):
    """Enviar notificación"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.notificaciones_service_url}/notifications/",
                json=notification_data,
                headers={"Authorization": f"Bearer {token.credentials}"},
                timeout=settings.request_timeout
            )
            return response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Servicio de notificaciones no disponible")
