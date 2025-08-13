"""
Modelos de base de datos para el microservicio de localidades.
"""

from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, ForeignKey, 
    Text, Numeric, Index, CheckConstraint, UniqueConstraint,
    Enum as SQLEnum
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

Base = declarative_base()


class EstadoLocalidad(str, enum.Enum):
    """Estados posibles de una localidad."""
    DISPONIBLE = "disponible"
    RESERVADA = "reservada"
    VENDIDA = "vendida"
    BLOQUEADA = "bloqueada"
    MANTENIMIENTO = "mantenimiento"


class TipoLocalidad(str, enum.Enum):
    """Tipos de localidades."""
    GENERAL = "general"
    VIP = "vip"
    PREMIUM = "premium"
    DISCAPACIDAD = "discapacidad"
    COMPAÑIA = "compañia"


class Usuario(Base):
    """Modelo simplificado de usuario para dependencias."""
    
    __tablename__ = "usuarios"
    __table_args__ = {}
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    nombre = Column(String(100), nullable=False)
    apellido = Column(String(100), nullable=False)
    activo = Column(Boolean, default=True)


class Evento(Base):
    """Modelo simplificado de evento para dependencias."""
    
    __tablename__ = "eventos"
    __table_args__ = {}
    
    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(255), nullable=False)
    slug = Column(String(255), unique=True, nullable=False, index=True)
    fecha_inicio = Column(DateTime, nullable=False)
    fecha_fin = Column(DateTime, nullable=False)
    activo = Column(Boolean, default=True)


class Venue(Base):
    """Venue o lugar donde se realiza el evento."""
    
    __tablename__ = "venues"
    __table_args__ = {}
    
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(255), nullable=False)
    direccion = Column(Text, nullable=False)
    ciudad = Column(String(100), nullable=False)
    provincia = Column(String(100), nullable=False)
    pais = Column(String(100), nullable=False, default="Ecuador")
    codigo_postal = Column(String(10))
    capacidad_total = Column(Integer, nullable=False)
    descripcion = Column(Text)
    imagen_url = Column(String(500))
    coordenadas_lat = Column(Numeric(10, 8))
    coordenadas_lng = Column(Numeric(11, 8))
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relaciones
    salas = relationship("Sala", back_populates="venue", cascade="all, delete-orphan")
    
    # Índices
    __table_args__ = (
        Index("idx_venue_ciudad", "ciudad"),
        Index("idx_venue_provincia", "provincia"),
        Index("idx_venue_activo", "activo"),
    )


class Sala(Base):
    """Sala específica dentro de un venue."""
    
    __tablename__ = "salas"
    __table_args__ = {}
    
    id = Column(Integer, primary_key=True, index=True)
    venue_id = Column(Integer, ForeignKey("venues.id"), nullable=False)
    nombre = Column(String(255), nullable=False)
    capacidad = Column(Integer, nullable=False)
    descripcion = Column(Text)
    imagen_url = Column(String(500))
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relaciones
    venue = relationship("Venue", back_populates="salas")
    secciones = relationship("Seccion", back_populates="sala", cascade="all, delete-orphan")
    
    # Índices
    __table_args__ = (
        Index("idx_sala_venue", "venue_id"),
        Index("idx_sala_activo", "activo"),
    )


class Seccion(Base):
    """Sección dentro de una sala."""
    
    __tablename__ = "secciones"
    __table_args__ = {}
    
    id = Column(Integer, primary_key=True, index=True)
    sala_id = Column(Integer, ForeignKey("salas.id"), nullable=False)
    nombre = Column(String(255), nullable=False)
    descripcion = Column(Text)
    color = Column(String(7))  # Código hexadecimal del color
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relaciones
    sala = relationship("Sala", back_populates="secciones")
    filas = relationship("Fila", back_populates="seccion", cascade="all, delete-orphan")
    
    # Índices
    __table_args__ = (
        Index("idx_seccion_sala", "sala_id"),
        Index("idx_seccion_activo", "activo"),
    )


class Fila(Base):
    """Fila dentro de una sección."""
    
    __tablename__ = "filas"
    __table_args__ = {}
    
    id = Column(Integer, primary_key=True, index=True)
    seccion_id = Column(Integer, ForeignKey("secciones.id"), nullable=False)
    nombre = Column(String(10), nullable=False)  # A, B, C, 1, 2, 3, etc.
    orden = Column(Integer, nullable=False)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relaciones
    seccion = relationship("Seccion", back_populates="filas")
    asientos = relationship("Asiento", back_populates="fila", cascade="all, delete-orphan")
    
    # Índices
    __table_args__ = (
        Index("idx_fila_seccion", "seccion_id"),
        Index("idx_fila_orden", "orden"),
        Index("idx_fila_activo", "activo"),
        UniqueConstraint("seccion_id", "nombre", name="uq_fila_seccion_nombre"),
    )


class Asiento(Base):
    """Asiento individual dentro de una fila."""
    
    __tablename__ = "asientos"
    __table_args__ = {}
    
    id = Column(Integer, primary_key=True, index=True)
    fila_id = Column(Integer, ForeignKey("filas.id"), nullable=False)
    numero = Column(Integer, nullable=False)
    tipo = Column(SQLEnum(TipoLocalidad), nullable=False, default=TipoLocalidad.GENERAL)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relaciones
    fila = relationship("Fila", back_populates="asientos")
    localidades = relationship("Localidad", back_populates="asiento", cascade="all, delete-orphan")
    
    # Índices
    __table_args__ = (
        Index("idx_asiento_fila", "fila_id"),
        Index("idx_asiento_tipo", "tipo"),
        Index("idx_asiento_activo", "activo"),
        UniqueConstraint("fila_id", "numero", name="uq_asiento_fila_numero"),
    )


class Localidad(Base):
    """Localidad específica para un evento."""
    
    __tablename__ = "localidades"
    __table_args__ = {}
    
    id = Column(Integer, primary_key=True, index=True)
    evento_id = Column(Integer, ForeignKey("eventos.id"), nullable=False)
    asiento_id = Column(Integer, ForeignKey("asientos.id"), nullable=False)
    precio = Column(Numeric(10, 2), nullable=False)
    estado = Column(SQLEnum(EstadoLocalidad), nullable=False, default=EstadoLocalidad.DISPONIBLE)
    descripcion = Column(Text)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relaciones
    asiento = relationship("Asiento", back_populates="localidades")
    reservas = relationship("Reserva", back_populates="localidad", cascade="all, delete-orphan")
    
    # Índices
    __table_args__ = (
        Index("idx_localidad_evento", "evento_id"),
        Index("idx_localidad_asiento", "asiento_id"),
        Index("idx_localidad_estado", "estado"),
        Index("idx_localidad_precio", "precio"),
        Index("idx_localidad_activo", "activo"),
        UniqueConstraint("evento_id", "asiento_id", name="uq_localidad_evento_asiento"),
    )


class Reserva(Base):
    """Reserva temporal de una localidad."""
    
    __tablename__ = "reservas"
    __table_args__ = {}
    
    id = Column(Integer, primary_key=True, index=True)
    localidad_id = Column(Integer, ForeignKey("localidades.id"), nullable=False)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    estado = Column(SQLEnum(EstadoLocalidad), nullable=False, default=EstadoLocalidad.RESERVADA)
    fecha_expiracion = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relaciones
    localidad = relationship("Localidad", back_populates="reservas")
    
    # Índices
    __table_args__ = (
        Index("idx_reserva_localidad", "localidad_id"),
        Index("idx_reserva_usuario", "usuario_id"),
        Index("idx_reserva_estado", "estado"),
        Index("idx_reserva_expiracion", "fecha_expiracion"),
        CheckConstraint("fecha_expiracion > created_at", name="chk_reserva_expiracion_futura"),
    )


class ConfiguracionLocalidad(Base):
    """Configuración específica de localidades para un evento."""
    
    __tablename__ = "configuraciones_localidades"
    __table_args__ = {}
    
    id = Column(Integer, primary_key=True, index=True)
    evento_id = Column(Integer, ForeignKey("eventos.id"), nullable=False)
    seccion_id = Column(Integer, ForeignKey("secciones.id"), nullable=False)
    precio_base = Column(Numeric(10, 2), nullable=False)
    descuento_porcentaje = Column(Numeric(5, 2), default=0)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Índices
    __table_args__ = (
        Index("idx_config_evento", "evento_id"),
        Index("idx_config_seccion", "seccion_id"),
        Index("idx_config_activo", "activo"),
        UniqueConstraint("evento_id", "seccion_id", name="uq_config_evento_seccion"),
    )


class HistorialLocalidad(Base):
    """Historial de cambios de estado de localidades."""
    
    __tablename__ = "historial_localidades"
    __table_args__ = {}
    
    id = Column(Integer, primary_key=True, index=True)
    localidad_id = Column(Integer, ForeignKey("localidades.id"), nullable=False)
    estado_anterior = Column(SQLEnum(EstadoLocalidad))
    estado_nuevo = Column(SQLEnum(EstadoLocalidad), nullable=False)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    motivo = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Índices
    __table_args__ = (
        Index("idx_historial_localidad", "localidad_id"),
        Index("idx_historial_estado", "estado_nuevo"),
        Index("idx_historial_usuario", "usuario_id"),
        Index("idx_historial_fecha", "created_at"),
    )
