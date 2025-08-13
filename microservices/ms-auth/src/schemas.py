"""
Esquemas Pydantic para el microservicio de autenticación.
"""

from datetime import datetime, timedelta
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, validator


# =====================================================
# ESQUEMAS BASE
# =====================================================

class BaseSchema(BaseModel):
    """Esquema base con configuración común."""

    model_config = {
        "from_attributes": True,
        "json_encoders": {
            datetime: lambda v: v.isoformat(),
            timedelta: lambda v: v.total_seconds(),
        }
    }


# =====================================================
# ESQUEMAS DE USUARIO
# =====================================================

class UsuarioBase(BaseSchema):
    """Esquema base para usuarios."""
    email: EmailStr
    nombre: str = Field(..., min_length=2, max_length=100)
    apellido: str = Field(..., min_length=2, max_length=100)
    telefono: Optional[str] = Field(None, max_length=20)
    fecha_nacimiento: Optional[datetime] = None
    genero: Optional[str] = Field(None, pattern="^(M|F|O)$")
    documento_identidad: Optional[str] = Field(None, max_length=20)
    tipo_documento: str = Field(default="CEDULA", max_length=10)
    direccion: Optional[str] = None
    ciudad: Optional[str] = Field(None, max_length=100)
    pais: str = Field(default="Ecuador", max_length=100)
    codigo_postal: Optional[str] = Field(None, max_length=10)


class UsuarioCreate(UsuarioBase):
    """Esquema para crear un usuario."""
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    
    @validator("confirm_password")
    def passwords_match(cls, v, values):
        if "password" in values and v != values["password"]:
            raise ValueError("Las contraseñas no coinciden")
        return v
    
    @validator("fecha_nacimiento", pre=True)
    def parse_fecha_nacimiento(cls, v):
        if isinstance(v, str) and v:
            try:
                return datetime.fromisoformat(v)
            except ValueError:
                raise ValueError("Formato de fecha inválido. Use YYYY-MM-DD")
        return v


class UsuarioUpdate(BaseSchema):
    """Esquema para actualizar un usuario."""
    nombre: Optional[str] = Field(None, min_length=2, max_length=100)
    apellido: Optional[str] = Field(None, min_length=2, max_length=100)
    telefono: Optional[str] = Field(None, max_length=20)
    fecha_nacimiento: Optional[str] = None
    genero: Optional[str] = Field(None, pattern="^(M|F|O)$")
    direccion: Optional[str] = None
    ciudad: Optional[str] = Field(None, max_length=100)
    pais: Optional[str] = Field(None, max_length=100)
    codigo_postal: Optional[str] = Field(None, max_length=10)
    avatar_url: Optional[str] = None


class UsuarioResponse(UsuarioBase):
    """Esquema de respuesta para usuarios."""
    id: int
    email_verificado: bool
    telefono_verificado: bool
    activo: bool
    ultimo_acceso: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class UsuarioDetailResponse(UsuarioResponse):
    """Esquema de respuesta detallada para usuarios."""
    roles: list["RoleResponse"] = []


# =====================================================
# ESQUEMAS DE ROL
# =====================================================

class RoleBase(BaseSchema):
    """Esquema base para roles."""
    nombre: str = Field(..., min_length=2, max_length=50)
    descripcion: Optional[str] = None
    permisos: dict = Field(default_factory=dict)


class RoleCreate(RoleBase):
    """Esquema para crear un rol."""
    pass


class RoleUpdate(BaseSchema):
    """Esquema para actualizar un rol."""
    nombre: Optional[str] = Field(None, min_length=2, max_length=50)
    descripcion: Optional[str] = None
    permisos: Optional[dict] = None
    activo: Optional[bool] = None


class RoleResponse(RoleBase):
    """Esquema de respuesta para roles."""
    id: int
    activo: bool
    created_at: datetime
    updated_at: datetime


# =====================================================
# ESQUEMAS DE AUTENTICACIÓN
# =====================================================

class LoginRequest(BaseSchema):
    """Esquema para solicitud de login."""
    email: EmailStr
    password: str = Field(..., min_length=1)
    remember_me: bool = Field(default=False)


class LoginResponse(BaseSchema):
    """Esquema de respuesta para login exitoso."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # segundos
    user: UsuarioResponse


class RefreshTokenRequest(BaseSchema):
    """Esquema para solicitud de refresh token."""
    refresh_token: str


class RefreshTokenResponse(BaseSchema):
    """Esquema de respuesta para refresh token."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class LogoutRequest(BaseSchema):
    """Esquema para solicitud de logout."""
    refresh_token: str


class LogoutResponse(BaseSchema):
    """Esquema de respuesta para logout."""
    message: str = "Logout exitoso"


# =====================================================
# ESQUEMAS DE VERIFICACIÓN
# =====================================================

class VerificacionEmailRequest(BaseSchema):
    """Esquema para solicitud de verificación de email."""
    email: EmailStr


class VerificacionTelefonoRequest(BaseSchema):
    """Esquema para solicitud de verificación de teléfono."""
    telefono: str = Field(..., min_length=10, max_length=20)


class VerificacionCodigoRequest(BaseSchema):
    """Esquema para verificar código de verificación."""
    email: EmailStr
    codigo: str = Field(..., min_length=6, max_length=10)
    tipo: str = Field(..., pattern="^(EMAIL|TELEFONO|RESET_PASSWORD)$")


class VerificacionResponse(BaseSchema):
    """Esquema de respuesta para verificación."""
    message: str
    verificado: bool


# =====================================================
# ESQUEMAS DE CAMBIO DE CONTRASEÑA
# =====================================================

class CambioPasswordRequest(BaseSchema):
    """Esquema para solicitud de cambio de contraseña."""
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_new_password: str = Field(..., min_length=8, max_length=128)
    
    @validator("confirm_new_password")
    def passwords_match(cls, v, values):
        if "new_password" in values and v != values["new_password"]:
            raise ValueError("Las nuevas contraseñas no coinciden")
        return v


class ResetPasswordRequest(BaseSchema):
    """Esquema para solicitud de reset de contraseña."""
    email: EmailStr


class ResetPasswordConfirmRequest(BaseSchema):
    """Esquema para confirmar reset de contraseña."""
    email: EmailStr
    codigo: str = Field(..., min_length=6, max_length=10)
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_new_password: str = Field(..., min_length=8, max_length=128)
    
    @validator("confirm_new_password")
    def passwords_match(cls, v, values):
        if "new_password" in values and v != values["new_password"]:
            raise ValueError("Las nuevas contraseñas no coinciden")
        return v


class PasswordResponse(BaseSchema):
    """Esquema de respuesta para operaciones de contraseña."""
    message: str
    success: bool


# =====================================================
# ESQUEMAS DE SESIÓN
# =====================================================

class SesionResponse(BaseSchema):
    """Esquema de respuesta para sesiones."""
    id: int
    ip_address: Optional[str]
    user_agent: Optional[str]
    expira_en: datetime
    activa: bool
    created_at: datetime
    tiempo_restante: Optional[int]  # segundos


class SesionListResponse(BaseSchema):
    """Esquema de respuesta para lista de sesiones."""
    sesiones: list[SesionResponse]
    total: int
    activas: int


# =====================================================
# ESQUEMAS DE PERFIL
# =====================================================

class PerfilUpdateRequest(BaseSchema):
    """Esquema para actualizar perfil de usuario."""
    nombre: Optional[str] = Field(None, min_length=2, max_length=100)
    apellido: Optional[str] = Field(None, min_length=2, max_length=100)
    telefono: Optional[str] = Field(None, max_length=20)
    fecha_nacimiento: Optional[str] = None
    genero: Optional[str] = Field(None, pattern="^(M|F|O)$")
    direccion: Optional[str] = None
    ciudad: Optional[str] = Field(None, max_length=100)
    pais: Optional[str] = Field(None, max_length=100)
    codigo_postal: Optional[str] = Field(None, max_length=10)
    avatar_url: Optional[str] = None


class PerfilResponse(BaseSchema):
    """Esquema de respuesta para perfil de usuario."""
    usuario: UsuarioDetailResponse
    sesiones_activas: int
    ultima_actividad: Optional[datetime]


# =====================================================
# ESQUEMAS DE ADMINISTRACIÓN
# =====================================================

class UsuarioAdminUpdate(BaseSchema):
    """Esquema para administradores actualizar usuarios."""
    activo: Optional[bool] = None
    email_verificado: Optional[bool] = None
    telefono_verificado: Optional[bool] = None
    roles: Optional[list[int]] = None  # IDs de roles


class UsuarioListResponse(BaseSchema):
    """Esquema de respuesta para lista de usuarios."""
    usuarios: list[UsuarioResponse]
    total: int
    pagina: int
    por_pagina: int
    total_paginas: int


class UsuarioFiltros(BaseSchema):
    """Esquema para filtros de búsqueda de usuarios."""
    search: Optional[str] = None
    activo: Optional[bool] = None
    email_verificado: Optional[bool] = None
    rol_id: Optional[int] = None
    ciudad: Optional[str] = None
    fecha_desde: Optional[datetime] = None
    fecha_hasta: Optional[datetime] = None
    pagina: int = Field(default=1, ge=1)
    por_pagina: int = Field(default=20, ge=1, le=100)


# =====================================================
# ESQUEMAS DE AUDITORÍA
# =====================================================

class AuditLogResponse(BaseSchema):
    """Esquema de respuesta para logs de auditoría."""
    id: int
    usuario_id: Optional[int]
    accion: str
    detalles: dict
    ip_address: Optional[str]
    user_agent: Optional[str]
    resultado: str
    created_at: datetime


class AuditLogFiltros(BaseSchema):
    """Esquema para filtros de logs de auditoría."""
    usuario_id: Optional[int] = None
    accion: Optional[str] = None
    resultado: Optional[str] = None
    fecha_desde: Optional[datetime] = None
    fecha_hasta: Optional[datetime] = None
    pagina: int = Field(default=1, ge=1)
    por_pagina: int = Field(default=50, ge=1, le=200)


# =====================================================
# ESQUEMAS DE HEALTH CHECK
# =====================================================

class HealthCheckResponse(BaseSchema):
    """Esquema de respuesta para health check."""
    status: str
    timestamp: str
    service: str
    version: str
    environment: str
    database: str
    redis: str
    rabbitmq: str
    uptime: float


# =====================================================
# ESQUEMAS DE ERROR
# =====================================================

class ErrorResponse(BaseSchema):
    """Esquema de respuesta para errores."""
    error: str
    message: str
    details: Optional[dict] = None
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class ValidationErrorResponse(BaseSchema):
    """Esquema de respuesta para errores de validación."""
    error: str = "Validation Error"
    message: str = "Los datos proporcionados no son válidos"
    details: list[dict]
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


# =====================================================
# ESQUEMAS DE PAGINACIÓN
# =====================================================

class PaginationResponse(BaseSchema):
    """Esquema base para respuestas paginadas."""
    total: int
    pagina: int
    por_pagina: int
    total_paginas: int
    siguiente: Optional[str] = None
    anterior: Optional[str] = None


# =====================================================
# ESQUEMAS DE MENSAJES
# =====================================================

class MessageResponse(BaseSchema):
    """Esquema de respuesta para mensajes simples."""
    message: str
    success: bool = True
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


# =====================================================
# ESQUEMAS DE ESTADÍSTICAS
# =====================================================

class EstadisticasResponse(BaseSchema):
    """Esquema de respuesta para estadísticas del sistema."""
    total_usuarios: int
    usuarios_activos: int
    usuarios_verificados: int
    sesiones_activas: int
    logins_hoy: int
    registros_hoy: int
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
