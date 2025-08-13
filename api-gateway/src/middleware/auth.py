from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
import httpx
from ..core.config import settings

class AuthMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            request = Request(scope, receive)
            
            # Rutas públicas que no requieren autenticación
            public_paths = [
                "/",
                "/health",
                "/docs",
                "/openapi.json",
                "/auth/login",
                "/auth/register"
            ]
            
            if request.url.path in public_paths:
                await self.app(scope, receive, send)
                return
            
            # Verificar token de autenticación
            auth_header = request.headers.get("Authorization")
            if not auth_header or not auth_header.startswith("Bearer "):
                raise HTTPException(status_code=401, detail="Token de autenticación requerido")
            
            token = auth_header.split(" ")[1]
            
            # Validar token con el servicio de autenticación
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        f"{settings.auth_service_url}/auth/validate",
                        headers={"Authorization": f"Bearer {token}"},
                        timeout=settings.request_timeout
                    )
                    
                    if response.status_code != 200:
                        raise HTTPException(status_code=401, detail="Token inválido")
                    
                    # Agregar información del usuario al request
                    user_data = response.json()
                    scope["user"] = user_data
                    
            except httpx.RequestError:
                raise HTTPException(status_code=503, detail="Servicio de autenticación no disponible")
            
        await self.app(scope, receive, send)
