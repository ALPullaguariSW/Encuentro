"""
Modelos SQLAlchemy para el microservicio de autenticación.
"""

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import expression

Base = declarative_base()


class Role(Base):
    """Modelo para roles del sistema."""
    
    __tablename__ = "roles"
    __table_args__ = {"schema": "auth"}
    
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(50), unique=True, nullable=False, index=True)
    descripcion = Column(Text)
    permisos = Column(JSONB, default=dict)
    activo = Column(Boolean, default=True)
    created_at = Column(
        DateTime(timezone=True), 
        server_default=func.now(),
        nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True), 
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
    
    # Relaciones
    usuario_roles = relationship("UsuarioRole", back_populates="rol")
    
    def __repr__(self) -> str:
        return f"<Role(id={self.id}, nombre='{self.nombre}')>"


class Usuario(Base):
    """Modelo para usuarios del sistema."""
    
    __tablename__ = "usuarios"
    __table_args__ = {"schema": "auth"}
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    nombre = Column(String(100), nullable=False)
    apellido = Column(String(100), nullable=False)
    telefono = Column(String(20))
    fecha_nacimiento = Column(DateTime)
    genero = Column(String(10))
    documento_identidad = Column(String(20), unique=True, index=True)
    tipo_documento = Column(String(10), default="CEDULA")
    direccion = Column(Text)
    ciudad = Column(String(100))
    pais = Column(String(100), default="Ecuador")
    codigo_postal = Column(String(10))
    avatar_url = Column(Text)
    email_verificado = Column(Boolean, default=False)
    telefono_verificado = Column(Boolean, default=False)
    activo = Column(Boolean, default=True)
    ultimo_acceso = Column(DateTime(timezone=True))
    created_at = Column(
        DateTime(timezone=True), 
        server_default=func.now(),
        nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True), 
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
    
    # Relaciones
    usuario_roles = relationship("UsuarioRole", back_populates="usuario")
    sesiones = relationship("Sesion", back_populates="usuario")
    codigos_verificacion = relationship("CodigoVerificacion", back_populates="usuario")
    
    @property
    def nombre_completo(self) -> str:
        """Retorna el nombre completo del usuario."""
        return f"{self.nombre} {self.apellido}"
    
    @property
    def es_verificado(self) -> bool:
        """Verifica si el usuario está completamente verificado."""
        return self.email_verificado and (
            not self.telefono or self.telefono_verificado
        )
    
    def __repr__(self) -> str:
        return f"<Usuario(id={self.id}, email='{self.email}')>"


class UsuarioRole(Base):
    """Modelo para la relación muchos a muchos entre usuarios y roles."""
    
    __tablename__ = "usuario_roles"
    __table_args__ = {"schema": "auth"}
    
    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(
        Integer, 
        ForeignKey("auth.usuarios.id", ondelete="CASCADE"), 
        nullable=False
    )
    rol_id = Column(
        Integer, 
        ForeignKey("auth.roles.id", ondelete="CASCADE"), 
        nullable=False
    )
    activo = Column(Boolean, default=True)
    created_at = Column(
        DateTime(timezone=True), 
        server_default=func.now(),
        nullable=False
    )
    
    # Relaciones
    usuario = relationship("Usuario", back_populates="usuario_roles")
    rol = relationship("Role", back_populates="usuario_roles")
    
    # Constraint único
    __table_args__ = (
        UniqueConstraint("usuario_id", "rol_id", name="uq_usuario_rol"),
    )
    
    def __repr__(self) -> str:
        return f"<UsuarioRole(usuario_id={self.usuario_id}, rol_id={self.rol_id})>"


class Sesion(Base):
    """Modelo para sesiones activas de usuarios."""
    
    __tablename__ = "sesiones"
    __table_args__ = {"schema": "auth"}
    
    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(
        Integer, 
        ForeignKey("auth.usuarios.id", ondelete="CASCADE"), 
        nullable=False
    )
    token_hash = Column(String(255), unique=True, nullable=False, index=True)
    ip_address = Column(INET)
    user_agent = Column(Text)
    expira_en = Column(DateTime(timezone=True), nullable=False)
    activa = Column(Boolean, default=True)
    created_at = Column(
        DateTime(timezone=True), 
        server_default=func.now(),
        nullable=False
    )
    
    # Relaciones
    usuario = relationship("Usuario", back_populates="sesiones")
    
    @property
    def expirada(self) -> bool:
        """Verifica si la sesión ha expirado."""
        return datetime.utcnow() > self.expira_en
    
    @property
    def tiempo_restante(self) -> Optional[timedelta]:
        """Retorna el tiempo restante antes de que expire la sesión."""
        if self.expirada:
            return None
        return self.expira_en - datetime.utcnow()
    
    def __repr__(self) -> str:
        return f"<Sesion(id={self.id}, usuario_id={self.usuario_id}, activa={self.activa})>"


class CodigoVerificacion(Base):
    """Modelo para códigos de verificación (email, teléfono, reset password)."""
    
    __tablename__ = "codigos_verificacion"
    __table_args__ = {"schema": "auth"}
    
    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(
        Integer, 
        ForeignKey("auth.usuarios.id", ondelete="CASCADE"), 
        nullable=False
    )
    codigo = Column(String(10), nullable=False)
    tipo = Column(String(20), nullable=False)  # EMAIL, TELEFONO, RESET_PASSWORD
    expira_en = Column(DateTime(timezone=True), nullable=False)
    usado = Column(Boolean, default=False)
    created_at = Column(
        DateTime(timezone=True), 
        server_default=func.now(),
        nullable=False
    )
    
    # Relaciones
    usuario = relationship("Usuario", back_populates="codigos_verificacion")
    
    @property
    def expirado(self) -> bool:
        """Verifica si el código ha expirado."""
        return datetime.utcnow() > self.expira_en
    
    @property
    def valido(self) -> bool:
        """Verifica si el código es válido (no expirado y no usado)."""
        return not self.expirado and not self.usado
    
    @property
    def tiempo_restante(self) -> Optional[timedelta]:
        """Retorna el tiempo restante antes de que expire el código."""
        if self.expirado:
            return None
        return self.expira_en - datetime.utcnow()
    
    def __repr__(self) -> str:
        return f"<CodigoVerificacion(id={self.id}, tipo='{self.tipo}', usado={self.usado})>"


# Modelos adicionales para funcionalidades extendidas


class LoginAttempt(Base):
    """Modelo para registrar intentos de login fallidos."""
    
    __tablename__ = "login_attempts"
    __table_args__ = {"schema": "auth"}
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), nullable=False, index=True)
    ip_address = Column(INET, nullable=False)
    user_agent = Column(Text)
    exito = Column(Boolean, default=False)
    motivo_fallo = Column(String(100))  # CREDENCIALES_INVALIDAS, CUENTA_BLOQUEADA, etc.
    created_at = Column(
        DateTime(timezone=True), 
        server_default=func.now(),
        nullable=False
    )
    
    def __repr__(self) -> str:
        return f"<LoginAttempt(id={self.id}, email='{self.email}', exito={self.exito})>"


class PasswordHistory(Base):
    """Modelo para historial de contraseñas (evitar reutilización)."""
    
    __tablename__ = "password_history"
    __table_args__ = {"schema": "auth"}
    
    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(
        Integer, 
        ForeignKey("auth.usuarios.id", ondelete="CASCADE"), 
        nullable=False
    )
    password_hash = Column(String(255), nullable=False)
    created_at = Column(
        DateTime(timezone=True), 
        server_default=func.now(),
        nullable=False
    )
    
    # Relaciones
    usuario = relationship("Usuario")
    
    def __repr__(self) -> str:
        return f"<PasswordHistory(id={self.id}, usuario_id={self.usuario_id})>"


class AuditLog(Base):
    """Modelo para auditoría de acciones de usuarios."""
    
    __tablename__ = "audit_logs"
    __table_args__ = {"schema": "auth"}
    
    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(
        Integer, 
        ForeignKey("auth.usuarios.id", ondelete="SET NULL")
    )
    accion = Column(String(100), nullable=False)  # LOGIN, LOGOUT, CAMBIO_PASSWORD, etc.
    detalles = Column(JSONB, default=dict)
    ip_address = Column(INET)
    user_agent = Column(Text)
    resultado = Column(String(20))  # EXITOSO, FALLIDO, ERROR
    created_at = Column(
        DateTime(timezone=True), 
        server_default=func.now(),
        nullable=False
    )
    
    # Relaciones
    usuario = relationship("Usuario")
    
    def __repr__(self) -> str:
        return f"<AuditLog(id={self.id}, usuario_id={self.usuario_id}, accion='{self.accion}')>"


# Función para obtener todos los modelos
def get_all_models():
    """Retorna todos los modelos del microservicio."""
    return [
        Role,
        Usuario,
        UsuarioRole,
        Sesion,
        CodigoVerificacion,
        LoginAttempt,
        PasswordHistory,
        AuditLog,
    ]
