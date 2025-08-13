"""
Dependencias para el microservicio de localidades.
"""

from typing import Optional
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import httpx
import logging
from datetime import datetime, timedelta

from .config import settings
from .database import get_db
from .models import Usuario

logger = logging.getLogger(__name__)

# Configurar autenticación
security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db = Depends(get_db)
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
    # TODO: Implementar verificación de usuario cuando esté disponible
    return current_user


def require_role(required_role: str):
    """
    Factory para requerir un rol específico.
    
    Args:
        required_role: Rol requerido
        
    Returns:
        function: Dependency que verifica el rol
    """
    async def _require_role(
        current_user: Usuario = Depends(get_current_active_user)
    ) -> Usuario:
        """
        Verifica que el usuario tenga el rol requerido.
        
        Args:
            current_user: Usuario actual
            
        Returns:
            Usuario: Usuario con el rol requerido
            
        Raises:
            HTTPException: Si el usuario no tiene el rol requerido
        """
        try:
            # Verificar rol con el microservicio de autenticación
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{settings.auth_service_url}/auth/user/{current_user.id}/roles",
                    timeout=10.0
                )
                
                if response.status_code != 200:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="No se pudo verificar el rol del usuario"
                    )
                
                user_roles = response.json()
                roles = user_roles.get("roles", [])
                
                if required_role not in roles:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Rol '{required_role}' requerido"
                    )
                
                return current_user
                
        except httpx.RequestError as e:
            logger.error(f"Error comunicándose con el servicio de autenticación: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Servicio de autenticación no disponible"
            )
        except Exception as e:
            logger.error(f"Error verificando rol: {e}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Error verificando rol del usuario"
            )
    
    return _require_role


# Dependencias de roles específicos
require_admin = require_role("admin")
require_moderator = require_role("moderator")
require_organizer = require_role("organizer")


async def get_client_info(request: Request) -> dict:
    """
    Obtiene información del cliente.
    
    Args:
        request: Request de FastAPI
        
    Returns:
        dict: Información del cliente
    """
    return {
        "ip": request.client.host if request.client else None,
        "user_agent": request.headers.get("user-agent"),
        "forwarded_for": request.headers.get("x-forwarded-for"),
        "real_ip": request.headers.get("x-real-ip"),
    }


async def get_rate_limit_key(
    request: Request,
    current_user: Optional[Usuario] = Depends(get_current_user)
) -> str:
    """
    Obtiene la clave para rate limiting.
    
    Args:
        request: Request de FastAPI
        current_user: Usuario actual (opcional)
        
    Returns:
        str: Clave para rate limiting
    """
    if current_user:
        return f"user:{current_user.id}"
    
    client_ip = request.client.host if request.client else "unknown"
    return f"ip:{client_ip}"


async def validate_password_strength(password: str) -> bool:
    """
    Valida la fortaleza de una contraseña.
    
    Args:
        password: Contraseña a validar
        
    Returns:
        bool: True si la contraseña es válida
    """
    if len(password) < 8:
        return False
    
    has_upper = any(c.isupper() for c in password)
    has_lower = any(c.islower() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_special = any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password)
    
    return has_upper and has_lower and has_digit and has_special


async def check_service_health(service_name: str, service_url: str) -> dict:
    """
    Verifica la salud de un servicio.
    
    Args:
        service_name: Nombre del servicio
        service_url: URL del servicio
        
    Returns:
        dict: Estado del servicio
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{service_url}/health",
                timeout=5.0
            )
            
            if response.status_code == 200:
                return {
                    "service": service_name,
                    "status": "healthy",
                    "response_time": response.elapsed.total_seconds()
                }
            else:
                return {
                    "service": service_name,
                    "status": "unhealthy",
                    "error": f"HTTP {response.status_code}"
                }
                
    except Exception as e:
        return {
            "service": service_name,
            "status": "unreachable",
            "error": str(e)
        }


# Dependencias específicas para localidades
async def validate_localidad_access(
    localidad_id: int,
    current_user: Usuario = Depends(get_current_active_user),
    db = Depends(get_db)
) -> dict:
    """
    Valida el acceso a una localidad específica.
    
    Args:
        localidad_id: ID de la localidad
        current_user: Usuario actual
        db: Sesión de base de datos
        
    Returns:
        dict: Información de la localidad y permisos
    """
    # TODO: Implementar validación de acceso a localidades
    # Por ahora retorna información básica
    return {
        "localidad_id": localidad_id,
        "user_id": current_user.id,
        "can_reserve": True,
        "can_view": True
    }


async def validate_reserva_limits(
    current_user: Usuario = Depends(get_current_active_user),
    db = Depends(get_db)
) -> bool:
    """
    Valida los límites de reserva del usuario.
    
    Args:
        current_user: Usuario actual
        db: Sesión de base de datos
        
    Returns:
        bool: True si puede hacer más reservas
    """
    # TODO: Implementar validación de límites de reserva
    # Por ahora permite reservas ilimitadas
    return True
