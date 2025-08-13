"""
Dependencias del microservicio de eventos.
"""

from typing import Optional, Generator
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
import httpx
import logging

from .database import get_db
from .config import settings
from .models import Usuario

# Configurar logging
logger = logging.getLogger(__name__)

# Configurar seguridad
security = HTTPBearer()


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> Usuario:
    """
    Obtiene el usuario actual basado en el token JWT.
    
    Args:
        credentials: Credenciales de autenticación
        db: Sesión de base de datos
        
    Returns:
        Usuario: Usuario autenticado
        
    Raises:
        HTTPException: Si la autenticación falla
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticación requerido",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    try:
        # Verificar token con el microservicio de autenticación
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.auth_service_url}/auth/validate-token",
                headers={"Authorization": f"Bearer {token}"},
                timeout=10.0
            )
            
            if response.status_code != 200:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token inválido o expirado",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            
            user_data = response.json()
            user_id = user_data.get("user_id")
            
            if not user_id:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token inválido",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            
            # Crear objeto usuario con los datos del token
            user = Usuario(
                id=user_id,
                email=user_data.get("email", ""),
                nombre=user_data.get("nombre", ""),
                apellido=user_data.get("apellido", ""),
                activo=user_data.get("activo", True)
            )
            
            return user
            
    except httpx.RequestError as e:
        logger.error(f"Error comunicándose con el servicio de autenticación: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Servicio de autenticación no disponible"
        )
    except Exception as e:
        logger.error(f"Error validando token: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Error validando token",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_active_user(
    current_user: Usuario = Depends(get_current_user)
) -> Usuario:
    """
    Obtiene el usuario actual activo.
    
    Args:
        current_user: Usuario actual
        
    Returns:
        Usuario: Usuario activo
        
    Raises:
        HTTPException: Si el usuario no está activo
    """
    if not current_user.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Usuario inactivo"
        )
    return current_user


async def get_current_verified_user(
    current_user: Usuario = Depends(get_current_active_user)
) -> Usuario:
    """
    Obtiene el usuario actual verificado.
    
    Args:
        current_user: Usuario actual activo
        
    Returns:
        Usuario: Usuario verificado
        
    Raises:
        HTTPException: Si el usuario no está verificado
    """
    # TODO: Implementar verificación de usuario
    # Por ahora, asumimos que todos los usuarios están verificados
    return current_user


def require_role(required_role: str):
    """
    Factory para crear dependencias que requieren un rol específico.
    
    Args:
        required_role: Rol requerido
        
    Returns:
        Dependencia que verifica el rol
    """
    async def _require_role(
        current_user: Usuario = Depends(get_current_active_user),
        db: AsyncSession = Depends(get_db)
    ) -> Usuario:
        """
        Verifica que el usuario tenga el rol requerido.
        
        Args:
            current_user: Usuario actual
            db: Sesión de base de datos
            
        Returns:
            Usuario: Usuario con el rol requerido
            
        Raises:
            HTTPException: Si el usuario no tiene el rol requerido
        """
        try:
            # Verificar rol con el microservicio de autenticación
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{settings.auth_service_url}/auth/users/{current_user.id}/roles",
                    headers={"Authorization": f"Bearer {current_user.id}"},  # TODO: Usar token real
                    timeout=10.0
                )
                
                if response.status_code != 200:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="No se pudo verificar el rol del usuario"
                    )
                
                user_roles = response.json()
                roles = [role.get("nombre") for role in user_roles]
                
                if required_role not in roles:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Se requiere el rol: {required_role}"
                    )
                
                return current_user
                
        except httpx.RequestError as e:
            logger.error(f"Error comunicándose con el servicio de autenticación: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Servicio de autenticación no disponible"
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error verificando rol: {e}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Error verificando rol del usuario"
            )
    
    return _require_role


# Dependencias predefinidas para roles comunes
require_admin = require_role("ADMIN")
require_moderator = require_role("MODERADOR")
require_organizer = require_role("ORGANIZADOR")




async def get_client_info(request: Request) -> dict:
    """
    Obtiene información del cliente que hace la petición.
    
    Args:
        request: Request de FastAPI
        
    Returns:
        dict: Información del cliente
    """
    client_info = {
        "ip": request.client.host if request.client else None,
        "user_agent": request.headers.get("user-agent"),
        "referer": request.headers.get("referer"),
        "accept_language": request.headers.get("accept-language"),
        "x_forwarded_for": request.headers.get("x-forwarded-for"),
        "x_real_ip": request.headers.get("x-real-ip")
    }
    
    return client_info


async def get_rate_limit_key(
    request: Request,
    current_user: Optional[Usuario] = Depends(get_current_user)
) -> str:
    """
    Genera una clave para rate limiting.
    
    Args:
        request: Request de FastAPI
        current_user: Usuario actual (opcional)
        
    Returns:
        str: Clave para rate limiting
    """
    if current_user:
        return f"user:{current_user.id}:{request.url.path}"
    else:
        client_ip = request.client.host if request.client else "unknown"
        return f"ip:{client_ip}:{request.url.path}"


async def validate_password_strength(password: str) -> bool:
    """
    Valida la fortaleza de una contraseña.
    
    Args:
        password: Contraseña a validar
        
    Returns:
        bool: True si la contraseña es fuerte
    """
    # TODO: Implementar validación de contraseña
    # Por ahora, solo verificamos longitud mínima
    if len(password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La contraseña debe tener al menos 8 caracteres"
        )
    
    return True


async def check_service_health() -> dict:
    """
    Verifica la salud de los servicios dependientes.
    
    Returns:
        dict: Estado de salud de los servicios
    """
    health_status = {}
    
    try:
        # Verificar servicio de autenticación
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.auth_service_url}/health/",
                timeout=5.0
            )
            health_status["auth_service"] = "healthy" if response.status_code == 200 else "unhealthy"
    except Exception as e:
        health_status["auth_service"] = "error"
        logger.error(f"Error verificando servicio de autenticación: {e}")
    
    try:
        # Verificar servicio de localidades
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.localidades_service_url}/health/",
                timeout=5.0
            )
            health_status["localidades_service"] = "healthy" if response.status_code == 200 else "unhealthy"
    except Exception as e:
        health_status["localidades_service"] = "error"
        logger.error(f"Error verificando servicio de localidades: {e}")
    
    try:
        # Verificar servicio de compras
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.compras_service_url}/health/",
                timeout=5.0
            )
            health_status["compras_service"] = "healthy" if response.status_code == 200 else "unhealthy"
    except Exception as e:
        health_status["compras_service"] = "error"
        logger.error(f"Error verificando servicio de compras: {e}")
    
    try:
        # Verificar servicio de notificaciones
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.notificaciones_service_url}/health/",
                timeout=5.0
            )
            health_status["notificaciones_service"] = "healthy" if response.status_code == 200 else "unhealthy"
    except Exception as e:
        health_status["notificaciones_service"] = "error"
        logger.error(f"Error verificando servicio de notificaciones: {e}")
    
    return health_status


# Dependencias para testing y desarrollo
async def get_test_db() -> AsyncSession:
    """
    Dependencia para obtener sesión de base de datos de testing.
    """
    # TODO: Implementar base de datos de testing
    pass


async def get_test_auth_service():
    """
    Dependencia para obtener servicio de autenticación de testing.
    """
    # TODO: Implementar servicio de autenticación de testing
    pass


async def get_dev_user() -> Usuario:
    """
    Dependencia para obtener usuario de desarrollo.
    """
    # TODO: Implementar usuario de desarrollo
    pass


async def get_service_metrics() -> dict:
    """
    Obtiene métricas del servicio.
    
    Returns:
        dict: Métricas del servicio
    """
    # TODO: Implementar métricas reales
    metrics = {
        "requests_total": 0,
        "requests_successful": 0,
        "requests_failed": 0,
        "database_connections": 0,
        "memory_usage_mb": 0,
        "uptime_seconds": 0
    }
    
    return metrics
