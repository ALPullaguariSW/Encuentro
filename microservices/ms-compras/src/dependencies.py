import httpx
import logging
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from .config import settings
from .schemas import UsuarioResponse

logger = logging.getLogger(__name__)

# Esquema de autenticación
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> UsuarioResponse:
    """Obtiene el usuario actual basado en el token JWT."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.auth_service_url}/auth/me",
                headers={"Authorization": f"Bearer {credentials.credentials}"},
                timeout=10.0
            )
            
            if response.status_code != 200:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token inválido o expirado"
                )
            
            user_data = response.json()
            return UsuarioResponse(**user_data)
            
    except httpx.RequestError as e:
        logger.error(f"Error comunicándose con el servicio de autenticación: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Servicio de autenticación no disponible"
        )
    except Exception as e:
        logger.error(f"Error obteniendo usuario actual: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Error de autenticación"
        )


async def get_current_active_user(
    current_user: UsuarioResponse = Depends(get_current_user)
) -> UsuarioResponse:
    """Verifica que el usuario actual esté activo."""
    if not current_user.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Usuario inactivo"
        )
    return current_user


async def get_current_verified_user(
    current_user: UsuarioResponse = Depends(get_current_active_user)
) -> UsuarioResponse:
    """Verifica que el usuario actual esté verificado."""
    # TODO: Implementar verificación de usuario
    # Por ahora, asumimos que todos los usuarios están verificados
    return current_user


def require_role(required_role: str):
    """Factory para crear dependencias de roles específicos."""
    async def _require_role(
        current_user: UsuarioResponse = Depends(get_current_active_user)
    ) -> UsuarioResponse:
        try:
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


async def get_client_info(
    user_agent: Optional[str] = None,
    x_forwarded_for: Optional[str] = None,
    x_real_ip: Optional[str] = None
) -> dict:
    """Obtiene información del cliente."""
    return {
        "user_agent": user_agent,
        "ip_address": x_real_ip or x_forwarded_for,
        "timestamp": datetime.utcnow().isoformat()
    }


async def get_rate_limit_key(
    current_user: UsuarioResponse = Depends(get_current_active_user)
) -> str:
    """Genera una clave para rate limiting basada en el usuario."""
    return f"rate_limit:compras:{current_user.id}"


async def validate_password_strength(password: str) -> bool:
    """Valida la fortaleza de una contraseña."""
    if len(password) < 8:
        return False
    
    has_upper = any(c.isupper() for c in password)
    has_lower = any(c.islower() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_special = any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password)
    
    return has_upper and has_lower and has_digit and has_special


async def check_service_health(service_name: str, service_url: str) -> dict:
    """Verifica la salud de un servicio externo."""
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
                    "status_code": response.status_code
                }
                
    except httpx.RequestError as e:
        return {
            "service": service_name,
            "status": "unreachable",
            "error": str(e)
        }
    except Exception as e:
        return {
            "service": service_name,
            "status": "error",
            "error": str(e)
        }


# Dependencias específicas del microservicio de compras
async def validate_carrito_access(
    carrito_id: int,
    current_user: UsuarioResponse = Depends(get_current_active_user)
) -> bool:
    """Valida que el usuario tenga acceso al carrito."""
    # TODO: Implementar validación de acceso al carrito
    # Por ahora, asumimos que el usuario puede acceder a su propio carrito
    return True


async def validate_transaccion_access(
    transaccion_id: int,
    current_user: UsuarioResponse = Depends(get_current_active_user)
) -> bool:
    """Valida que el usuario tenga acceso a la transacción."""
    # TODO: Implementar validación de acceso a la transacción
    # Por ahora, asumimos que el usuario puede acceder a sus propias transacciones
    return True


async def validate_payment_method(
    metodo_pago: str,
    datos_pago: dict
) -> bool:
    """Valida que el método de pago y los datos sean válidos."""
    # TODO: Implementar validación de métodos de pago
    # Por ahora, asumimos que todos los métodos son válidos
    return True


async def validate_discount_code(
    codigo_descuento: str
) -> bool:
    """Valida que el código de descuento sea válido."""
    # TODO: Implementar validación de códigos de descuento
    # Por ahora, asumimos que todos los códigos son válidos
    return True


async def check_localidad_availability(
    localidad_id: int,
    cantidad: int
) -> bool:
    """Verifica la disponibilidad de una localidad."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.localidades_service_url}/localidades/{localidad_id}/disponibilidad",
                params={"cantidad": cantidad},
                timeout=10.0
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get("disponible", False)
            else:
                logger.warning(f"No se pudo verificar disponibilidad de localidad {localidad_id}")
                return False
                
    except httpx.RequestError as e:
        logger.error(f"Error verificando disponibilidad de localidad: {e}")
        return False
    except Exception as e:
        logger.error(f"Error inesperado verificando disponibilidad: {e}")
        return False


async def check_event_status(
    evento_id: int
) -> bool:
    """Verifica que el evento esté activo y disponible para compras."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.eventos_service_url}/eventos/{evento_id}",
                timeout=10.0
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get("activo", False) and data.get("estado") == "activo"
            else:
                logger.warning(f"No se pudo verificar estado del evento {evento_id}")
                return False
                
    except httpx.RequestError as e:
        logger.error(f"Error verificando estado del evento: {e}")
        return False
    except Exception as e:
        logger.error(f"Error inesperado verificando evento: {e}")
        return False


# Importar datetime para las funciones que lo necesitan
from datetime import datetime
