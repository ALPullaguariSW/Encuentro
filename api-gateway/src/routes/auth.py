from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer
import httpx
from ..core.config import settings

router = APIRouter()
security = HTTPBearer()

@router.post("/login")
async def login(username: str, password: str):
    """Login de usuario"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.auth_service_url}/auth/login",
                data={"username": username, "password": password},
                timeout=settings.request_timeout
            )
            return response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Servicio de autenticación no disponible")

@router.post("/register")
async def register(user_data: dict):
    """Registro de nuevo usuario"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.auth_service_url}/auth/register",
                json=user_data,
                timeout=settings.request_timeout
            )
            return response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Servicio de autenticación no disponible")

@router.get("/profile")
async def get_profile(token: str = Depends(security)):
    """Obtener perfil del usuario autenticado"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.auth_service_url}/auth/profile",
                headers={"Authorization": f"Bearer {token.credentials}"},
                timeout=settings.request_timeout
            )
            return response.json()
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Servicio de autenticación no disponible")
