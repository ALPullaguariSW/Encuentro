from fastapi import Request, HTTPException
import time
from collections import defaultdict
import asyncio

class RateLimiterMiddleware:
    def __init__(self, app):
        self.app = app
        self.requests_per_minute = defaultdict(list)
        self.requests_per_hour = defaultdict(list)
        self.cleanup_task = asyncio.create_task(self._cleanup_old_requests())

    async def _cleanup_old_requests(self):
        while True:
            current_time = time.time()
            
            # Limpiar requests de hace más de 1 minuto
            for client_id in list(self.requests_per_minute.keys()):
                self.requests_per_minute[client_id] = [
                    req_time for req_time in self.requests_per_minute[client_id]
                    if current_time - req_time < 60
                ]
                if not self.requests_per_minute[client_id]:
                    del self.requests_per_minute[client_id]
            
            # Limpiar requests de hace más de 1 hora
            for client_id in list(self.requests_per_hour.keys()):
                self.requests_per_hour[client_id] = [
                    req_time for req_time in self.requests_per_hour[client_id]
                    if current_time - req_time < 3600
                ]
                if not self.requests_per_hour[client_id]:
                    del self.requests_per_hour[client_id]
            
            await asyncio.sleep(60)  # Limpiar cada minuto

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            request = Request(scope, receive)
            
            # Obtener identificador del cliente (IP o user_id)
            client_id = request.headers.get("X-User-ID", request.client.host)
            current_time = time.time()
            
            # Verificar límite por minuto
            minute_requests = self.requests_per_minute[client_id]
            if len(minute_requests) >= 100:  # 100 requests por minuto
                oldest_request = min(minute_requests)
                if current_time - oldest_request < 60:
                    raise HTTPException(
                        status_code=429,
                        detail="Demasiadas solicitudes. Límite: 100 por minuto"
                    )
            
            # Verificar límite por hora
            hour_requests = self.requests_per_hour[client_id]
            if len(hour_requests) >= 1000:  # 1000 requests por hora
                oldest_request = min(hour_requests)
                if current_time - oldest_request < 3600:
                    raise HTTPException(
                        status_code=429,
                        detail="Demasiadas solicitudes. Límite: 1000 por hora"
                    )
            
            # Registrar request
            self.requests_per_minute[client_id].append(current_time)
            self.requests_per_hour[client_id].append(current_time)
        
        await self.app(scope, receive, send)
