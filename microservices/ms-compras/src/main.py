import logging
import time
from contextlib import asynccontextmanager
from typing import Dict, List

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.websockets import WebSocket, WebSocketDisconnect
import structlog

from .config import settings
from .database import init_db, close_db
from .api import (
    carritos, transacciones, pagos, tickets, descuentos, 
    configuraciones, admin, health
)

# Configuración de logging estructurado
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Almacenamiento de conexiones WebSocket activas
active_connections: Dict[int, List[WebSocket]] = {}


def notify_carrito_update(evento_id: int, carrito_id: int, usuario_id: int, estado: str, total: float, items_count: int):
    """Notifica actualizaciones del carrito a todos los clientes conectados."""
    if evento_id in active_connections:
        message = {
            "tipo": "carrito_update",
            "carrito_id": carrito_id,
            "usuario_id": usuario_id,
            "evento_id": evento_id,
            "estado": estado,
            "total": total,
            "items_count": items_count,
            "timestamp": time.time()
        }
        for connection in active_connections[evento_id]:
            try:
                connection.send_json(message)
            except Exception as e:
                logger.error(f"Error enviando notificación WebSocket: {e}")


def notify_transaccion_update(evento_id: int, transaccion_id: int, usuario_id: int, estado: str, total: float, metodo_pago: str):
    """Notifica actualizaciones de transacciones a todos los clientes conectados."""
    if evento_id in active_connections:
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
        for connection in active_connections[evento_id]:
            try:
                connection.send_json(message)
            except Exception as e:
                logger.error(f"Error enviando notificación WebSocket: {e}")


def notify_pago_update(evento_id: int, pago_id: int, transaccion_id: int, estado: str, monto: float, proveedor: str):
    """Notifica actualizaciones de pagos a todos los clientes conectados."""
    if evento_id in active_connections:
        message = {
            "tipo": "pago_update",
            "pago_id": pago_id,
            "transaccion_id": transaccion_id,
            "estado": estado,
            "monto": monto,
            "proveedor": proveedor,
            "timestamp": time.time()
        }
        for connection in active_connections[evento_id]:
            try:
                connection.send_json(message)
            except Exception as e:
                logger.error(f"Error enviando notificación WebSocket: {e}")


def notify_ticket_update(evento_id: int, ticket_id: int, transaccion_id: int, codigo_ticket: str, estado: str, localidad_id: int):
    """Notifica actualizaciones de tickets a todos los clientes conectados."""
    if evento_id in active_connections:
        message = {
            "tipo": "ticket_update",
            "ticket_id": ticket_id,
            "transaccion_id": transaccion_id,
            "codigo_ticket": codigo_ticket,
            "estado": estado,
            "localidad_id": localidad_id,
            "timestamp": time.time()
        }
        for connection in active_connections[evento_id]:
            try:
                connection.send_json(message)
            except Exception as e:
                logger.error(f"Error enviando notificación WebSocket: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestión del ciclo de vida de la aplicación."""
    logger.info("🚀 Iniciando Microservicio de Compras")
    
    try:
        # Inicializar base de datos
        await init_db()
        logger.info("✅ Base de datos inicializada")
        
        # TODO: Inicializar Redis, RabbitMQ, Registrar en Consul
        
        logger.info("✅ Microservicio iniciado correctamente")
        
    except Exception as e:
        logger.error(f"❌ Error iniciando microservicio: {e}")
        raise
    
    yield
    
    logger.info("🔄 Cerrando Microservicio de Compras")
    
    try:
        # Cerrar base de datos
        await close_db()
        logger.info("✅ Base de datos cerrada")
        
        # TODO: Cerrar Redis, RabbitMQ, Desregistrar de Consul
        
        logger.info("✅ Microservicio cerrado correctamente")
        
    except Exception as e:
        logger.error(f"❌ Error cerrando microservicio: {e}")


# Crear aplicación FastAPI
app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="Microservicio de Compras para la Plataforma Encuentro",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    openapi_url="/openapi.json" if settings.debug else None,
    lifespan=lifespan
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.debug else [
        "http://localhost:3000",
        "https://encuentro.espe.edu.ec"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configurar Trusted Host
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"] if settings.debug else [
        "localhost",
        "127.0.0.1",
        "encuentro.espe.edu.ec"
    ]
)

# Middleware de logging
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    
    # Log de la petición
    logger.info(
        "Request iniciada",
        method=request.method,
        url=str(request.url),
        client_ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent")
    )
    
    response = await call_next(request)
    
    # Log de la respuesta
    process_time = time.time() - start_time
    logger.info(
        "Request completada",
        method=request.method,
        url=str(request.url),
        status_code=response.status_code,
        process_time=process_time
    )
    
    return response


# Manejador global de excepciones
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(
        "Excepción no manejada",
        method=request.method,
        url=str(request.url),
        error=str(exc),
        exc_info=True
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Error interno del servidor",
            "detail": str(exc) if settings.debug else "Ha ocurrido un error inesperado",
            "timestamp": time.time()
        }
    )


# Endpoint raíz
@app.get("/", tags=["Root"])
async def root():
    """Endpoint raíz del microservicio."""
    return {
        "message": "Microservicio de Compras - Plataforma Encuentro",
        "version": settings.version,
        "status": "activo",
        "timestamp": time.time()
    }


# Endpoint de información
@app.get("/info", tags=["Info"])
async def info():
    """Información del microservicio."""
    return {
        "name": settings.app_name,
        "version": settings.version,
        "description": "Microservicio de Compras para la Plataforma Encuentro",
        "environment": settings.environment,
        "debug": settings.debug,
        "timestamp": time.time()
    }


# Endpoint de estado
@app.get("/status", tags=["Status"])
async def status():
    """Estado del microservicio."""
    return {
        "status": "activo",
        "service": settings.app_name,
        "version": settings.version,
        "environment": settings.environment,
        "timestamp": time.time()
    }


# WebSocket para actualizaciones en tiempo real
@app.websocket("/ws/{evento_id}")
async def websocket_compras(websocket: WebSocket, evento_id: int):
    """WebSocket para recibir actualizaciones en tiempo real de compras."""
    await websocket.accept()
    
    # Agregar conexión a la lista activa
    if evento_id not in active_connections:
        active_connections[evento_id] = []
    active_connections[evento_id].append(websocket)
    
    try:
        # Enviar mensaje de confirmación de conexión
        await websocket.send_json({
            "tipo": "connection_established",
            "evento_id": evento_id,
            "message": "Conectado a las compras del evento"
        })
        
        # Mantener conexión activa
        while True:
            data = await websocket.receive_text()
            
            try:
                import json
                message = json.loads(data)
                
                # Manejar ping/pong para mantener conexión activa
                if message.get("type") == "ping":
                    await websocket.send_json({
                        "type": "pong",
                        "timestamp": message.get("timestamp")
                    })
                    
            except json.JSONDecodeError:
                continue
                
    except WebSocketDisconnect:
        logger.info(f"Cliente desconectado de las compras del evento {evento_id}")
        
    except Exception as e:
        logger.error(f"Error en WebSocket de compras del evento {evento_id}: {e}")
        
    finally:
        # Remover conexión de la lista activa
        if evento_id in active_connections and websocket in active_connections[evento_id]:
            active_connections[evento_id].remove(websocket)
            if not active_connections[evento_id]:
                del active_connections[evento_id]


# Incluir todos los routers
app.include_router(carritos.router, prefix="/api/v1/carritos", tags=["Carritos"])
app.include_router(transacciones.router, prefix="/api/v1/transacciones", tags=["Transacciones"])
app.include_router(pagos.router, prefix="/api/v1/pagos", tags=["Pagos"])
app.include_router(tickets.router, prefix="/api/v1/tickets", tags=["Tickets"])
app.include_router(descuentos.router, prefix="/api/v1/descuentos", tags=["Descuentos"])
app.include_router(configuraciones.router, prefix="/api/v1/configuraciones", tags=["Configuraciones"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["Administración"])
app.include_router(health.router, prefix="/health", tags=["Health"])


# Función para obtener la aplicación (útil para testing)
def get_app() -> FastAPI:
    return app


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "ms_compras.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info" if settings.debug else "warning"
    )
