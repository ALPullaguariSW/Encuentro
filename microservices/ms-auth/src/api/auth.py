"""
Router para endpoints de autenticación.
"""

import time
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import get_current_user, get_client_info, validate_password_strength
from ..models import Usuario
from ..schemas import (
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    LogoutRequest,
    LogoutResponse,
    UsuarioCreate,
    UsuarioResponse,
    VerificacionEmailRequest,
    VerificacionTelefonoRequest,
    VerificacionCodigoRequest,
    VerificacionResponse,
    ResetPasswordRequest,
    ResetPasswordConfirmRequest,
    PasswordResponse,
    MessageResponse,
)
from ..services.auth_service import AuthService

router = APIRouter()


@router.post("/register", response_model=UsuarioResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    user_data: UsuarioCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    client_info: dict = Depends(get_client_info)
):
    """
    Registra un nuevo usuario.
    
    Args:
        user_data: Datos del usuario a registrar
        request: Request de FastAPI
        db: Sesión de base de datos
        client_info: Información del cliente
        
    Returns:
        UsuarioResponse: Usuario registrado
        
    Raises:
        HTTPException: Si hay error en el registro
    """
    try:
        # Validar fortaleza de la contraseña
        await validate_password_strength(user_data.password)
        
        # Crear servicio de autenticación
        auth_service = AuthService(db)
        
        # Crear usuario
        user = await auth_service.create_user(user_data)
        
        # Crear código de verificación de email
        if user.email:
            verification_code = await auth_service.create_verification_code(
                user.id, "EMAIL", email=user.email
            )
            # TODO: Enviar email con código de verificación
        
        return UsuarioResponse.from_orm(user)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/login", response_model=LoginResponse)
async def login_user(
    login_data: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Autentica un usuario.
    
    Args:
        login_data: Datos de login
        request: Request de FastAPI
        db: Sesión de base de datos
        client_info: Información del cliente
        
    Returns:
        LoginResponse: Respuesta con tokens de autenticación
        
    Raises:
        HTTPException: Si la autenticación falla
    """
    try:
        # Crear servicio de autenticación
        auth_service = AuthService(db)
        
        # Autenticar usuario
        user = await auth_service.authenticate_user(
            login_data, 
            "127.0.0.1", 
            "test"
        )
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales inválidas"
            )
        
        # Crear sesión
        access_token, refresh_token = await auth_service.create_user_session(
            user.id,
            client_info["ip_address"],
            client_info["user_agent"],
            login_data.remember_me
        )
        
        # Calcular tiempo de expiración
        expires_in = 30 * 60 if not login_data.remember_me else 30 * 24 * 60 * 60  # segundos
        
        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=expires_in,
            user=UsuarioResponse.from_orm(user)
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/refresh", response_model=RefreshTokenResponse)
async def refresh_token(
    refresh_data: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresca el token de acceso.
    
    Args:
        refresh_data: Datos del refresh token
        db: Sesión de base de datos
        
    Returns:
        RefreshTokenResponse: Nuevo access token
        
    Raises:
        HTTPException: Si el refresh token es inválido
    """
    try:
        # Crear servicio de autenticación
        auth_service = AuthService(db)
        
        # Refrescar token
        new_access_token = await auth_service.refresh_user_session(refresh_data.refresh_token)
        
        if not new_access_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token inválido o expirado"
            )
        
        return RefreshTokenResponse(
            access_token=new_access_token,
            token_type="bearer",
            expires_in=30 * 60  # 30 minutos
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/logout", response_model=LogoutResponse)
async def logout_user(
    logout_data: LogoutRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Cierra la sesión de un usuario.
    
    Args:
        logout_data: Datos de logout
        db: Sesión de base de datos
        
    Returns:
        LogoutResponse: Confirmación de logout
        
    Raises:
        HTTPException: Si hay error en el logout
    """
    try:
        # Crear servicio de autenticación
        auth_service = AuthService(db)
        
        # Cerrar sesión
        success = await auth_service.logout_user(logout_data.refresh_token)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Error al cerrar sesión"
            )
        
        return LogoutResponse(message="Logout exitoso")
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/verify-email", response_model=MessageResponse)
async def request_email_verification(
    verification_data: VerificacionEmailRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Solicita verificación de email.
    
    Args:
        verification_data: Datos de verificación
        db: Sesión de base de datos
        
    Returns:
        MessageResponse: Confirmación de solicitud
        
    Raises:
        HTTPException: Si hay error en la solicitud
    """
    try:
        # Crear servicio de autenticación
        auth_service = AuthService(db)
        
        # Buscar usuario
        user = await auth_service.get_user_by_email(verification_data.email)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        # Crear código de verificación
        verification_code = await auth_service.create_verification_code(
            user.id, "EMAIL", email=verification_data.email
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
async def request_phone_verification(
    verification_data: VerificacionTelefonoRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Solicita verificación de teléfono.
    
    Args:
        verification_data: Datos de verificación
        db: Sesión de base de datos
        
    Returns:
        MessageResponse: Confirmación de solicitud
        
    Raises:
        HTTPException: Si hay error en la solicitud
    """
    try:
        # Crear servicio de autenticación
        auth_service = AuthService(db)
        
        # Buscar usuario por teléfono
        # TODO: Implementar búsqueda por teléfono
        
        return MessageResponse(
            message="Código de verificación enviado al teléfono",
            success=True
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/verify-code", response_model=VerificacionResponse)
async def verify_code(
    verification_data: VerificacionCodigoRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Verifica un código de verificación.
    
    Args:
        verification_data: Datos de verificación
        db: Sesión de base de datos
        
    Returns:
        VerificacionResponse: Resultado de la verificación
        
    Raises:
        HTTPException: Si hay error en la verificación
    """
    try:
        # Crear servicio de autenticación
        auth_service = AuthService(db)
        
        # Verificar código
        is_valid = await auth_service.verify_code(verification_data)
        
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Código de verificación inválido o expirado"
            )
        
        return VerificacionResponse(
            message="Código verificado exitosamente",
            verificado=True
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/reset-password", response_model=MessageResponse)
async def request_password_reset(
    reset_data: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Solicita reset de contraseña.
    
    Args:
        reset_data: Datos de reset
        db: Sesión de base de datos
        
    Returns:
        MessageResponse: Confirmación de solicitud
        
    Raises:
        HTTPException: Si hay error en la solicitud
    """
    try:
        # Crear servicio de autenticación
        auth_service = AuthService(db)
        
        # Buscar usuario
        user = await auth_service.get_user_by_email(reset_data.email)
        if not user:
            # Por seguridad, no revelar si el email existe o no
            return MessageResponse(
                message="Si el email existe, se enviará un código de reset",
                success=True
            )
        
        # Crear código de verificación para reset
        verification_code = await auth_service.create_verification_code(
            user.id, "RESET_PASSWORD", email=reset_data.email
        )
        
        # TODO: Enviar email con código de reset
        
        return MessageResponse(
            message="Si el email existe, se enviará un código de reset",
            success=True
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/reset-password-confirm", response_model=PasswordResponse)
async def confirm_password_reset(
    reset_data: ResetPasswordConfirmRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Confirma reset de contraseña.
    
    Args:
        reset_data: Datos de confirmación
        db: Sesión de base de datos
        
    Returns:
        PasswordResponse: Resultado del reset
        
    Raises:
        HTTPException: Si hay error en la confirmación
    """
    try:
        # Validar fortaleza de la nueva contraseña
        await validate_password_strength(reset_data.new_password)
        
        # Crear servicio de autenticación
        auth_service = AuthService(db)
        
        # Verificar código
        is_valid = await auth_service.verify_code(
            VerificacionCodigoRequest(
                email=reset_data.email,
                codigo=reset_data.codigo,
                tipo="RESET_PASSWORD"
            )
        )
        
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Código de reset inválido o expirado"
            )
        
        # Buscar usuario
        user = await auth_service.get_user_by_email(reset_data.email)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        # Actualizar contraseña
        # TODO: Implementar actualización de contraseña
        
        return PasswordResponse(
            message="Contraseña actualizada exitosamente",
            success=True
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/me", response_model=UsuarioResponse)
async def get_current_user_info(
    current_user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Obtiene información del usuario actual.
    
    Args:
        current_user: Usuario actual
        db: Sesión de base de datos
        
    Returns:
        UsuarioResponse: Información del usuario
    """
    return UsuarioResponse.from_orm(current_user)


@router.get("/validate-token")
async def validate_token(
    current_user: Usuario = Depends(get_current_user)
):
    """
    Valida un token de autenticación.
    
    Args:
        current_user: Usuario actual
        
    Returns:
        dict: Confirmación de token válido
    """
    return {
        "valid": True,
        "user_id": current_user.id,
        "email": current_user.email,
        "timestamp": time.time()
    }
