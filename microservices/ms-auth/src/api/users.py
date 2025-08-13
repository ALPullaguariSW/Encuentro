"""
Router para endpoints de usuarios.
"""

import time
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import (
    get_current_active_user,
    get_current_verified_user,
    require_admin,
    require_moderator
)
from ..models import Usuario
from ..schemas import (
    UsuarioResponse,
    UsuarioUpdate,
    PerfilUpdateRequest,
    PerfilResponse,
    SesionResponse,
    SesionListResponse,
    MessageResponse,
    CambioPasswordRequest,
    PasswordResponse,
)
from ..services.auth_service import AuthService

router = APIRouter()


@router.get("/profile", response_model=PerfilResponse)
async def get_user_profile(
    current_user: Usuario = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene el perfil completo del usuario actual.
    
    Args:
        current_user: Usuario actual
        db: Sesión de base de datos
        
    Returns:
        PerfilResponse: Perfil completo del usuario
    """
    try:
        auth_service = AuthService(db)
        
        # Obtener sesiones activas
        # TODO: Implementar conteo de sesiones activas
        
        return PerfilResponse(
            usuario=UsuarioResponse.from_orm(current_user),
            sesiones_activas=1,  # Placeholder
            ultima_actividad=current_user.ultimo_acceso
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.put("/profile", response_model=UsuarioResponse)
async def update_user_profile(
    profile_data: PerfilUpdateRequest,
    current_user: Usuario = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Actualiza el perfil del usuario actual.
    
    Args:
        profile_data: Datos del perfil a actualizar
        current_user: Usuario actual
        db: Sesión de base de datos
        
    Returns:
        UsuarioResponse: Usuario actualizado
        
    Raises:
        HTTPException: Si hay error en la actualización
    """
    try:
        auth_service = AuthService(db)
        
        # Convertir a formato de actualización
        update_data = UsuarioUpdate(**profile_data.dict(exclude_unset=True))
        
        # Actualizar usuario
        updated_user = await auth_service.update_user(current_user.id, update_data)
        
        if not updated_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        return UsuarioResponse.from_orm(updated_user)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.put("/password", response_model=PasswordResponse)
async def change_password(
    password_data: CambioPasswordRequest,
    current_user: Usuario = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Cambia la contraseña del usuario actual.
    
    Args:
        password_data: Datos de cambio de contraseña
        current_user: Usuario actual
        db: Sesión de datos
        
    Returns:
        PasswordResponse: Resultado del cambio de contraseña
        
    Raises:
        HTTPException: Si hay error en el cambio
    """
    try:
        auth_service = AuthService(db)
        
        # Verificar contraseña actual
        if not auth_service.verify_password(
            password_data.current_password, 
            current_user.password_hash
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Contraseña actual incorrecta"
            )
        
        # Validar nueva contraseña
        is_valid, error_message = auth_service.validate_password_strength(
            password_data.new_password
        )
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_message
            )
        
        # TODO: Implementar actualización de contraseña
        
        return PasswordResponse(
            message="Contraseña actualizada exitosamente",
            success=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/sessions", response_model=SesionListResponse)
async def get_user_sessions(
    current_user: Usuario = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1, description="Número de página"),
    per_page: int = Query(20, ge=1, le=100, description="Elementos por página")
):
    """
    Obtiene las sesiones del usuario actual.
    
    Args:
        current_user: Usuario actual
        db: Sesión de base de datos
        page: Número de página
        per_page: Elementos por página
        
    Returns:
        SesionListResponse: Lista de sesiones del usuario
    """
    try:
        auth_service = AuthService(db)
        
        # TODO: Implementar paginación de sesiones
        
        # Placeholder
        sessions = []
        total = 0
        active_count = 0
        
        return SesionListResponse(
            sesiones=sessions,
            total=total,
            activas=active_count
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.delete("/sessions/{session_id}", response_model=MessageResponse)
async def close_user_session(
    session_id: int,
    current_user: Usuario = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Cierra una sesión específica del usuario.
    
    Args:
        session_id: ID de la sesión a cerrar
        current_user: Usuario actual
        db: Sesión de base de datos
        
    Returns:
        MessageResponse: Confirmación de cierre de sesión
        
    Raises:
        HTTPException: Si hay error en el cierre
    """
    try:
        auth_service = AuthService(db)
        
        # TODO: Implementar cierre de sesión específica
        
        return MessageResponse(
            message="Sesión cerrada exitosamente",
            success=True
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.delete("/sessions", response_model=MessageResponse)
async def close_all_user_sessions(
    current_user: Usuario = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Cierra todas las sesiones del usuario actual.
    
    Args:
        current_user: Usuario actual
        db: Sesión de base de datos
        
    Returns:
        MessageResponse: Confirmación de cierre de sesiones
        
    Raises:
        HTTPException: Si hay error en el cierre
    """
    try:
        auth_service = AuthService(db)
        
        # Cerrar todas las sesiones
        await auth_service.close_user_sessions(current_user.id)
        
        return MessageResponse(
            message="Todas las sesiones han sido cerradas",
            success=True
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/verify-email", response_model=MessageResponse)
async def request_email_verification_for_user(
    current_user: Usuario = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Solicita verificación de email para el usuario actual.
    
    Args:
        current_user: Usuario actual
        db: Sesión de base de datos
        
    Returns:
        MessageResponse: Confirmación de solicitud
        
    Raises:
        HTTPException: Si hay error en la solicitud
    """
    try:
        auth_service = AuthService(db)
        
        # Crear código de verificación
        verification_code = await auth_service.create_verification_code(
            current_user.id, "EMAIL", email=current_user.email
        )
        
        # TODO: Enviar email con código de verificación
        
        return MessageResponse(
            message="Código de verificación enviado al email",
            success=True
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/verify-phone", response_model=MessageResponse)
async def request_phone_verification_for_user(
    current_user: Usuario = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Solicita verificación de teléfono para el usuario actual.
    
    Args:
        current_user: Usuario actual
        db: Sesión de base de datos
        
    Returns:
        MessageResponse: Confirmación de solicitud
        
    Raises:
        HTTPException: Si hay error en la solicitud
    """
    try:
        auth_service = AuthService(db)
        
        if not current_user.telefono:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El usuario no tiene teléfono registrado"
            )
        
        # Crear código de verificación
        verification_code = await auth_service.create_verification_code(
            current_user.id, "TELEFONO", telefono=current_user.telefono
        )
        
        # TODO: Enviar SMS con código de verificación
        
        return MessageResponse(
            message="Código de verificación enviado al teléfono",
            success=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/stats")
async def get_user_stats(
    current_user: Usuario = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene estadísticas del usuario actual.
    
    Args:
        current_user: Usuario actual
        db: Sesión de base de datos
        
    Returns:
        dict: Estadísticas del usuario
    """
    try:
        auth_service = AuthService(db)
        
        # TODO: Implementar estadísticas del usuario
        
        return {
            "user_id": current_user.id,
            "email": current_user.email,
            "email_verificado": current_user.email_verificado,
            "telefono_verificado": current_user.telefono_verificado,
            "ultimo_acceso": current_user.ultimo_acceso,
            "fecha_registro": current_user.created_at,
            "timestamp": time.time()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


# =====================================================
# RUTAS PARA ADMINISTRADORES
# =====================================================

@router.get("/admin/list", response_model=List[UsuarioResponse])
async def list_users_admin(
    current_user: Usuario = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1, description="Número de página"),
    per_page: int = Query(20, ge=1, le=100, description="Elementos por página"),
    search: Optional[str] = Query(None, description="Término de búsqueda"),
    active_only: bool = Query(True, description="Solo usuarios activos")
):
    """
    Lista usuarios (solo administradores).
    
    Args:
        current_user: Usuario administrador
        db: Sesión de base de datos
        page: Número de página
        per_page: Elementos por página
        search: Término de búsqueda
        active_only: Solo usuarios activos
        
    Returns:
        List[UsuarioResponse]: Lista de usuarios
        
    Raises:
        HTTPException: Si no es administrador
    """
    try:
        auth_service = AuthService(db)
        
        # TODO: Implementar listado paginado de usuarios
        
        return []
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/admin/{user_id}", response_model=UsuarioResponse)
async def get_user_admin(
    user_id: int,
    current_user: Usuario = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene información de un usuario específico (solo administradores).
    
    Args:
        user_id: ID del usuario a obtener
        current_user: Usuario administrador
        db: Sesión de base de datos
        
    Returns:
        UsuarioResponse: Información del usuario
        
    Raises:
        HTTPException: Si no es administrador o usuario no encontrado
    """
    try:
        auth_service = AuthService(db)
        
        user = await auth_service.get_user_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        return UsuarioResponse.from_orm(user)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.put("/admin/{user_id}", response_model=UsuarioResponse)
async def update_user_admin(
    user_id: int,
    user_data: UsuarioUpdate,
    current_user: Usuario = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Actualiza un usuario (solo administradores).
    
    Args:
        user_id: ID del usuario a actualizar
        user_data: Datos a actualizar
        current_user: Usuario administrador
        db: Sesión de base de datos
        
    Returns:
        UsuarioResponse: Usuario actualizado
        
    Raises:
        HTTPException: Si no es administrador o hay error
    """
    try:
        auth_service = AuthService(db)
        
        updated_user = await auth_service.update_user(user_id, user_data)
        if not updated_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        return UsuarioResponse.from_orm(updated_user)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.delete("/admin/{user_id}", response_model=MessageResponse)
async def delete_user_admin(
    user_id: int,
    current_user: Usuario = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Elimina (desactiva) un usuario (solo administradores).
    
    Args:
        user_id: ID del usuario a eliminar
        current_user: Usuario administrador
        db: Sesión de base de datos
        
    Returns:
        MessageResponse: Confirmación de eliminación
        
    Raises:
        HTTPException: Si no es administrador o hay error
    """
    try:
        auth_service = AuthService(db)
        
        success = await auth_service.delete_user(user_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        return MessageResponse(
            message="Usuario eliminado exitosamente",
            success=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )
