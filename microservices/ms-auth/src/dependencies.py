"""
Dependencias para FastAPI del microservicio de autenticación.
"""

import asyncio
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from .config import get_jwt_config, settings
from .database import get_db
from .models import Usuario, UsuarioRole, Role
from .services.auth_service import AuthService
from .schemas import UsuarioResponse

# Configuración de JWT
jwt_config = get_jwt_config()

# Esquema de autenticación HTTP Bearer
security = HTTPBearer(auto_error=False)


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
    
    # Verificar token
    auth_service = AuthService(db)
    payload = auth_service.verify_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user_id = int(payload.get("sub"))
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Obtener usuario
    user = await auth_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario inactivo",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user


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
    if not current_user.email_verificado:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email no verificado"
        )
    
    return current_user


async def get_user_with_roles(
    current_user: Usuario = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> UsuarioResponse:
    """
    Obtiene el usuario actual con sus roles.
    
    Args:
        current_user: Usuario actual
        db: Sesión de base de datos
        
    Returns:
        UsuarioResponse: Usuario con roles
    """
    auth_service = AuthService(db)
    roles = await auth_service.get_user_roles(current_user.id)
    
    # Convertir a esquema de respuesta
    user_response = UsuarioResponse.from_orm(current_user)
    user_response.roles = [{"id": role.id, "nombre": role.nombre} for role in roles]
    
    return user_response


async def require_role(required_role: str):
    """
    Dependency factory para requerir un rol específico.
    
    Args:
        required_role: Nombre del rol requerido
        
    Returns:
        Dependency function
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
        auth_service = AuthService(db)
        user_roles = await auth_service.get_user_roles(current_user.id)
        
        role_names = [role.nombre for role in user_roles]
        
        if required_role not in role_names:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Rol '{required_role}' requerido"
            )
        
        return current_user
    
    return _require_role


async def require_admin(
    current_user: Usuario = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Usuario:
    """
    Requiere que el usuario sea administrador.
    
    Args:
        current_user: Usuario actual
        db: Sesión de base de datos
        
    Returns:
        Usuario: Usuario administrador
        
    Raises:
        HTTPException: Si el usuario no es administrador
    """
    auth_service = AuthService(db)
    user_roles = await auth_service.get_user_roles(current_user.id)
    
    role_names = [role.nombre for role in user_roles]
    
    if "ADMIN" not in role_names:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso denegado: Se requiere rol de administrador"
        )
    
    return current_user


async def require_organizer(
    current_user: Usuario = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Usuario:
    """
    Requiere que el usuario sea organizador.
    
    Args:
        current_user: Usuario actual
        db: Sesión de base de datos
        
    Returns:
        Usuario: Usuario organizador
        
    Raises:
        HTTPException: Si el usuario no es organizador
    """
    auth_service = AuthService(db)
    user_roles = await auth_service.get_user_roles(current_user.id)
    
    role_names = [role.nombre for role in user_roles]
    
    if "ORGANIZADOR" not in role_names:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso denegado: Se requiere rol de organizador"
        )
    
    return current_user


async def require_moderator(
    current_user: Usuario = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Usuario:
    """
    Requiere que el usuario sea moderador.
    
    Args:
        current_user: Usuario actual
        db: Sesión de base de datos
        
    Returns:
        Usuario: Usuario moderador
        
    Raises:
        HTTPException: Si el usuario no es moderador
    """
    auth_service = AuthService(db)
    user_roles = await auth_service.get_user_roles(current_user.id)
    
    role_names = [role.nombre for role in user_roles]
    
    if "MODERADOR" not in role_names and "ADMIN" not in role_names:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso denegado: Se requiere rol de moderador o administrador"
        )
    
    return current_user


async def get_client_info(request: Request) -> dict:
    """
    Obtiene información del cliente.
    
    Args:
        request: Request de FastAPI
        
    Returns:
        dict: Información del cliente
    """
    client_host = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    
    return {
        "ip_address": client_host,
        "user_agent": user_agent,
        "headers": dict(request.headers),
    }


async def get_rate_limit_key(request: Request) -> str:
    """
    Genera una clave para rate limiting.
    
    Args:
        request: Request de FastAPI
        
    Returns:
        str: Clave para rate limiting
    """
    client_host = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", "")
    
    # Usar IP + User Agent como clave
    return f"{client_host}:{hash(user_agent)}"


async def validate_password_strength(password: str) -> bool:
    """
    Valida la fortaleza de una contraseña.
    
    Args:
        password: Contraseña a validar
        
    Returns:
        bool: True si la contraseña es válida
        
    Raises:
        HTTPException: Si la contraseña no cumple los requisitos
    """
    if len(password) < settings.password_min_length:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"La contraseña debe tener al menos {settings.password_min_length} caracteres"
        )
    
    if not any(c.isupper() for c in password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La contraseña debe contener al menos una mayúscula"
        )
    
    if not any(c.islower() for c in password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La contraseña debe contener al menos una minúscula"
        )
    
    if not any(c.isdigit() for c in password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La contraseña debe contener al menos un número"
        )
    
    return True


async def check_service_health() -> bool:
    """
    Verifica la salud del servicio.
    
    Returns:
        bool: True si el servicio está saludable
    """
    try:
        # Aquí se pueden agregar más verificaciones
        # Por ejemplo, verificar conexiones a BD, Redis, etc.
        return True
    except Exception:
        return False


# Dependencias para testing
async def get_test_db() -> AsyncSession:
    """
    Dependency para testing que retorna una sesión de base de datos de prueba.
    
    Returns:
        AsyncSession: Sesión de base de datos de prueba
    """
    # En testing, se puede usar una base de datos en memoria
    # o una base de datos de prueba separada
    from .database import get_db
    async for session in get_db():
        return session


async def get_test_auth_service(
    db: AsyncSession = Depends(get_test_db)
) -> AuthService:
    """
    Dependency para testing que retorna un servicio de autenticación de prueba.
    
    Args:
        db: Sesión de base de datos de prueba
        
    Returns:
        AuthService: Servicio de autenticación de prueba
    """
    return AuthService(db)


# Dependencias para desarrollo
async def get_dev_user(
    db: AsyncSession = Depends(get_db)
) -> Optional[Usuario]:
    """
    Dependency para desarrollo que retorna un usuario de prueba.
    Solo disponible en modo desarrollo.
    
    Args:
        db: Sesión de base de datos
        
    Returns:
        Optional[Usuario]: Usuario de desarrollo si existe
    """
    if settings.environment != "development":
        return None
    
    # Buscar usuario de desarrollo
    auth_service = AuthService(db)
    dev_user = await auth_service.get_user_by_email("dev@espe.edu.ec")
    
    return dev_user


# Dependencias para monitoreo
async def get_service_metrics() -> dict:
    """
    Obtiene métricas del servicio.
    
    Returns:
        dict: Métricas del servicio
    """
    return {
        "service": "ms-auth",
        "version": settings.version,
        "environment": settings.environment,
        "timestamp": asyncio.get_event_loop().time(),
    }
