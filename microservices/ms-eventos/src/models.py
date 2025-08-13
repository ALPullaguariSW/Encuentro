"""
Modelos de base de datos para el microservicio de eventos.
"""

from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    Boolean, Column, DateTime, ForeignKey, Integer, String, Text, 
    Float, JSON, Enum, Index, CheckConstraint, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

Base = declarative_base()


# =====================================================
# MODELO DE USUARIO (para dependencias)
# =====================================================

class Usuario(Base):
    """Modelo simplificado de usuario para dependencias."""
    
    __tablename__ = "usuarios"
    __table_args__ = {"schema": "auth"}

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    nombre = Column(String(100), nullable=False)
    apellido = Column(String(100), nullable=False)
    activo = Column(Boolean, default=True)


# =====================================================
# CATEGORÍAS Y SUBCATEGORÍAS
# =====================================================

class CategoriaEvento(Base):
    """Modelo para categorías de eventos."""

    __tablename__ = "categorias"
    __table_args__ = {"schema": "eventos"}

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False, unique=True)
    descripcion = Column(Text)
    icono = Column(String(100))
    color = Column(String(7))  # Código hexadecimal de color
    activo = Column(Boolean, default=True)
    orden = Column(Integer, default=0)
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
    subcategorias = relationship("SubcategoriaEvento", back_populates="categoria")
    eventos = relationship("Evento", back_populates="categoria")


class SubcategoriaEvento(Base):
    """Modelo para subcategorías de eventos."""

    __tablename__ = "subcategorias"
    __table_args__ = {"schema": "eventos"}

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    descripcion = Column(Text)
    categoria_id = Column(Integer, ForeignKey("eventos.categorias.id"), nullable=False)
    activo = Column(Boolean, default=True)
    orden = Column(Integer, default=0)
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
    categoria = relationship("CategoriaEvento", back_populates="subcategorias")
    eventos = relationship("Evento", back_populates="subcategoria")

    # Índices y restricciones
    __table_args__ = (
        UniqueConstraint("nombre", "categoria_id", name="uq_subcategoria_nombre_categoria"),
        Index("idx_subcategoria_categoria", "categoria_id"),
    )


# =====================================================
# TIPOS DE EVENTOS
# =====================================================

class TipoEvento(Base):
    """Modelo para tipos de eventos."""

    __tablename__ = "tipos_evento"
    __table_args__ = {"schema": "eventos"}

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False, unique=True)
    descripcion = Column(Text)
    caracteristicas = Column(JSON)  # Características específicas del tipo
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
    eventos = relationship("Evento", back_populates="tipo_evento")


# =====================================================
# ORGANIZADORES
# =====================================================

class Organizador(Base):
    """Modelo para organizadores de eventos."""

    __tablename__ = "organizadores"
    __table_args__ = {"schema": "eventos"}

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("auth.usuarios.id"), nullable=False, unique=True)
    nombre_organizacion = Column(String(200), nullable=False)
    descripcion = Column(Text)
    sitio_web = Column(String(255))
    telefono = Column(String(20))
    email_contacto = Column(String(255))
    direccion = Column(Text)
    ciudad = Column(String(100))
    pais = Column(String(100), default="Ecuador")
    codigo_postal = Column(String(10))
    logo_url = Column(Text)
    banner_url = Column(Text)
    documentos_verificacion = Column(ARRAY(String))  # URLs de documentos
    verificado = Column(Boolean, default=False)
    fecha_verificacion = Column(DateTime(timezone=True))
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
    eventos = relationship("Evento", back_populates="organizador")
    permisos = relationship("PermisoOrganizador", back_populates="organizador")

    # Índices
    __table_args__ = (
        Index("idx_organizador_usuario", "usuario_id"),
        Index("idx_organizador_verificado", "verificado"),
        Index("idx_organizador_activo", "activo"),
    )


class PermisoOrganizador(Base):
    """Modelo para permisos de organizadores."""

    __tablename__ = "permisos_organizador"
    __table_args__ = {"schema": "eventos"}

    id = Column(Integer, primary_key=True, index=True)
    organizador_id = Column(Integer, ForeignKey("eventos.organizadores.id"), nullable=False)
    usuario_id = Column(Integer, nullable=False)  # Usuario con permisos
    tipo_permiso = Column(String(50), nullable=False)  # ADMIN, EDITOR, VIEWER
    activo = Column(Boolean, default=True)
    fecha_asignacion = Column(DateTime(timezone=True), server_default=func.now())
    fecha_expiracion = Column(DateTime(timezone=True))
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
    organizador = relationship("Organizador", back_populates="permisos")

    # Índices y restricciones
    __table_args__ = (
        UniqueConstraint("organizador_id", "usuario_id", name="uq_permiso_organizador_usuario"),
        Index("idx_permiso_organizador", "organizador_id"),
        Index("idx_permiso_usuario", "usuario_id"),
    )


# =====================================================
# EVENTOS
# =====================================================

class Evento(Base):
    """Modelo principal para eventos."""

    __tablename__ = "eventos"
    __table_args__ = {"schema": "eventos"}

    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(200), nullable=False)
    descripcion = Column(Text)
    descripcion_corta = Column(String(500))
    slug = Column(String(255), unique=True, nullable=False)
    
    # Categorización
    categoria_id = Column(Integer, ForeignKey("eventos.categorias.id"), nullable=False)
    subcategoria_id = Column(Integer, ForeignKey("eventos.subcategorias.id"))
    tipo_evento_id = Column(Integer, ForeignKey("eventos.tipos_evento.id"), nullable=False)
    
    # Organizador
    organizador_id = Column(Integer, ForeignKey("eventos.organizadores.id"), nullable=False)
    
    # Fechas y horarios
    fecha_inicio = Column(DateTime(timezone=True), nullable=False)
    fecha_fin = Column(DateTime(timezone=True), nullable=False)
    hora_inicio = Column(String(5))  # Formato HH:MM
    hora_fin = Column(String(5))     # Formato HH:MM
    zona_horaria = Column(String(50), default="America/Guayaquil")
    
    # Ubicación
    lugar_nombre = Column(String(200), nullable=False)
    lugar_direccion = Column(Text)
    lugar_ciudad = Column(String(100))
    lugar_pais = Column(String(100), default="Ecuador")
    lugar_latitud = Column(Float)
    lugar_longitud = Column(Float)
    
    # Detalles del evento
    capacidad_maxima = Column(Integer)
    capacidad_disponible = Column(Integer)
    precio_minimo = Column(Float)
    precio_maximo = Column(Float)
    moneda = Column(String(3), default="USD")
    
    # Estado y visibilidad
    estado = Column(String(20), default="BORRADOR")  # BORRADOR, PUBLICADO, CANCELADO, FINALIZADO
    visibilidad = Column(String(20), default="PUBLICO")  # PUBLICO, PRIVADO, SOLO_INVITADOS
    destacado = Column(Boolean, default=False)
    aprobado = Column(Boolean, default=False)
    fecha_aprobacion = Column(DateTime(timezone=True))
    
    # Metadatos
    tags = Column(ARRAY(String))
    palabras_clave = Column(ARRAY(String))
    idioma_principal = Column(String(10), default="es")
    idiomas_disponibles = Column(ARRAY(String))
    
    # Configuración
    permite_reservas = Column(Boolean, default=True)
    requiere_aprobacion = Column(Boolean, default=False)
    max_reservas_por_usuario = Column(Integer, default=1)
    
    # Estadísticas
    vistas_totales = Column(Integer, default=0)
    me_gusta = Column(Integer, default=0)
    compartidos = Column(Integer, default=0)
    
    # Timestamps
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
    publicado_at = Column(DateTime(timezone=True))

    # Relaciones
    categoria = relationship("CategoriaEvento", back_populates="eventos")
    subcategoria = relationship("SubcategoriaEvento", back_populates="eventos")
    tipo_evento = relationship("TipoEvento", back_populates="eventos")
    organizador = relationship("Organizador", back_populates="eventos")
    imagenes = relationship("ImagenEvento", back_populates="evento")
    documentos = relationship("DocumentoEvento", back_populates="evento")
    localidades = relationship("LocalidadEvento", back_populates="evento")
    sesiones = relationship("SesionEvento", back_populates="evento")
    promociones = relationship("PromocionEvento", back_populates="evento")

    # Índices y restricciones
    __table_args__ = (
        Index("idx_evento_slug", "slug"),
        Index("idx_evento_organizador", "organizador_id"),
        Index("idx_evento_categoria", "categoria_id"),
        Index("idx_evento_fecha_inicio", "fecha_inicio"),
        Index("idx_evento_estado", "estado"),
        Index("idx_evento_aprobado", "aprobado"),
        Index("idx_evento_destacado", "destacado"),
        Index("idx_evento_ubicacion", "lugar_ciudad", "lugar_pais"),
        CheckConstraint("fecha_fin > fecha_inicio", name="chk_evento_fechas"),
        CheckConstraint("precio_maximo >= precio_minimo", name="chk_evento_precios"),
        CheckConstraint("capacidad_disponible <= capacidad_maxima", name="chk_evento_capacidad"),
    )


# =====================================================
# IMÁGENES Y DOCUMENTOS
# =====================================================

class ImagenEvento(Base):
    """Modelo para imágenes de eventos."""

    __tablename__ = "imagenes_evento"
    __table_args__ = {"schema": "eventos"}

    id = Column(Integer, primary_key=True, index=True)
    evento_id = Column(Integer, ForeignKey("eventos.eventos.id"), nullable=False)
    nombre_archivo = Column(String(255), nullable=False)
    url_original = Column(Text, nullable=False)
    url_thumbnail = Column(Text)
    url_medium = Column(Text)
    url_large = Column(Text)
    alt_text = Column(String(255))
    titulo = Column(String(200))
    descripcion = Column(Text)
    orden = Column(Integer, default=0)
    principal = Column(Boolean, default=False)
    activo = Column(Boolean, default=True)
    # imagen_metadata = Column(JSON)  # Dimensiones, tamaño, formato, etc. - TEMPORALMENTE COMENTADO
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
    evento = relationship("Evento", back_populates="imagenes")

    # Índices
    __table_args__ = (
        Index("idx_imagen_evento", "evento_id"),
        Index("idx_imagen_principal", "evento_id", "principal"),
        Index("idx_imagen_orden", "evento_id", "orden"),
    )


class DocumentoEvento(Base):
    """Modelo para documentos de eventos."""

    __tablename__ = "documentos_evento"
    __table_args__ = {"schema": "eventos"}

    id = Column(Integer, primary_key=True, index=True)
    evento_id = Column(Integer, ForeignKey("eventos.eventos.id"), nullable=False)
    nombre_archivo = Column(String(255), nullable=False)
    nombre_mostrar = Column(String(200), nullable=False)
    url_archivo = Column(Text, nullable=False)
    tipo_documento = Column(String(50), nullable=False)  # PDF, DOC, etc.
    tamano_bytes = Column(Integer)
    descripcion = Column(Text)
    version = Column(String(20), default="1.0")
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
    evento = relationship("Evento", back_populates="documentos")

    # Índices
    __table_args__ = (
        Index("idx_documento_evento", "evento_id"),
        Index("idx_documento_tipo", "tipo_documento"),
    )


# =====================================================
# LOCALIDADES Y SESIONES
# =====================================================

class LocalidadEvento(Base):
    """Modelo para localidades de eventos."""

    __tablename__ = "localidades_evento"
    __table_args__ = {"schema": "eventos"}

    id = Column(Integer, primary_key=True, index=True)
    evento_id = Column(Integer, ForeignKey("eventos.eventos.id"), nullable=False)
    nombre = Column(String(100), nullable=False)
    descripcion = Column(Text)
    tipo_localidad = Column(String(50), nullable=False)  # VIP, GENERAL, PREFERENCIAL, etc.
    capacidad_total = Column(Integer, nullable=False)
    capacidad_disponible = Column(Integer, nullable=False)
    precio = Column(Float, nullable=False)
    moneda = Column(String(3), default="USD")
    color = Column(String(7))  # Código hexadecimal
    orden = Column(Integer, default=0)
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
    evento = relationship("Evento", back_populates="localidades")

    # Índices y restricciones
    __table_args__ = (
        Index("idx_localidad_evento", "evento_id"),
        Index("idx_localidad_tipo", "evento_id", "tipo_localidad"),
        Index("idx_localidad_orden", "evento_id", "orden"),
        CheckConstraint("capacidad_disponible <= capacidad_total", name="chk_localidad_capacidad"),
        CheckConstraint("precio >= 0", name="chk_localidad_precio"),
    )


class SesionEvento(Base):
    """Modelo para sesiones múltiples de eventos."""

    __tablename__ = "sesiones_evento"
    __table_args__ = {"schema": "eventos"}

    id = Column(Integer, primary_key=True, index=True)
    evento_id = Column(Integer, ForeignKey("eventos.eventos.id"), nullable=False)
    nombre = Column(String(200))
    fecha_inicio = Column(DateTime(timezone=True), nullable=False)
    fecha_fin = Column(DateTime(timezone=True), nullable=False)
    hora_inicio = Column(String(5))
    hora_fin = Column(String(5))
    capacidad_maxima = Column(Integer)
    capacidad_disponible = Column(Integer)
    estado = Column(String(20), default="ACTIVA")  # ACTIVA, CANCELADA, COMPLETADA
    notas = Column(Text)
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
    evento = relationship("Evento", back_populates="sesiones")

    # Índices y restricciones
    __table_args__ = (
        Index("idx_sesion_evento", "evento_id"),
        Index("idx_sesion_fecha", "fecha_inicio"),
        Index("idx_sesion_estado", "estado"),
        CheckConstraint("fecha_fin > fecha_inicio", name="chk_sesion_fechas"),
        CheckConstraint("capacidad_disponible <= capacidad_maxima", name="chk_sesion_capacidad"),
    )


# =====================================================
# PROMOCIONES Y FAVORITOS
# =====================================================

class PromocionEvento(Base):
    """Modelo para promociones de eventos."""

    __tablename__ = "promociones_evento"
    __table_args__ = {"schema": "eventos"}

    id = Column(Integer, primary_key=True, index=True)
    evento_id = Column(Integer, ForeignKey("eventos.eventos.id"), nullable=False)
    codigo = Column(String(50), unique=True, nullable=False)
    nombre = Column(String(200), nullable=False)
    descripcion = Column(Text)
    tipo_descuento = Column(String(20), nullable=False)  # PORCENTAJE, MONTO_FIJO
    valor_descuento = Column(Float, nullable=False)
    moneda = Column(String(3), default="USD")
    fecha_inicio = Column(DateTime(timezone=True), nullable=False)
    fecha_fin = Column(DateTime(timezone=True), nullable=False)
    max_usos = Column(Integer)
    usos_actuales = Column(Integer, default=0)
    min_compra = Column(Float)
    max_descuento = Column(Float)
    aplica_a_localidades = Column(ARRAY(String))  # Tipos de localidad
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
    evento = relationship("Evento", back_populates="promociones")

    # Índices y restricciones
    __table_args__ = (
        Index("idx_promocion_evento", "evento_id"),
        Index("idx_promocion_codigo", "codigo"),
        Index("idx_promocion_fechas", "fecha_inicio", "fecha_fin"),
        Index("idx_promocion_activa", "activo"),
        CheckConstraint("fecha_fin > fecha_inicio", name="chk_promocion_fechas"),
        CheckConstraint("valor_descuento > 0", name="chk_promocion_valor"),
        CheckConstraint("usos_actuales <= max_usos", name="chk_promocion_usos"),
    )


class EventoFavorito(Base):
    """Modelo para eventos favoritos de usuarios."""

    __tablename__ = "eventos_favoritos"
    __table_args__ = {"schema": "eventos"}

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("auth.usuarios.id"), nullable=False)
    evento_id = Column(Integer, ForeignKey("eventos.eventos.id"), nullable=False)
    fecha_agregado = Column(DateTime(timezone=True), server_default=func.now())
    notas = Column(Text)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # Índices y restricciones
    __table_args__ = (
        UniqueConstraint("usuario_id", "evento_id", name="uq_favorito_usuario_evento"),
        Index("idx_favorito_usuario", "usuario_id"),
        Index("idx_favorito_evento", "evento_id"),
    )


class EventoVista(Base):
    """Modelo para registrar vistas de eventos."""

    __tablename__ = "eventos_vistas"
    __table_args__ = {"schema": "eventos"}

    id = Column(Integer, primary_key=True, index=True)
    evento_id = Column(Integer, ForeignKey("eventos.eventos.id"), nullable=False)
    usuario_id = Column(Integer, ForeignKey("auth.usuarios.id"))  # NULL para usuarios anónimos
    ip_address = Column(String(45))  # IPv6 compatible
    user_agent = Column(Text)
    referer = Column(Text)
    fecha_vista = Column(DateTime(timezone=True), server_default=func.now())
    duracion_vista = Column(Integer)  # Segundos
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # Índices
    __table_args__ = (
        Index("idx_vista_evento", "evento_id"),
        Index("idx_vista_usuario", "usuario_id"),
        Index("idx_vista_fecha", "fecha_vista"),
        Index("idx_vista_ip", "ip_address"),
    )


class EventoCompartido(Base):
    """Modelo para registrar compartidos de eventos."""

    __tablename__ = "eventos_compartidos"
    __table_args__ = {"schema": "eventos"}

    id = Column(Integer, primary_key=True, index=True)
    evento_id = Column(Integer, ForeignKey("eventos.eventos.id"), nullable=False)
    usuario_id = Column(Integer, ForeignKey("auth.usuarios.id"), nullable=False)
    plataforma = Column(String(50), nullable=False)  # FACEBOOK, TWITTER, WHATSAPP, etc.
    url_compartida = Column(Text)
    fecha_compartido = Column(DateTime(timezone=True), server_default=func.now())
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # Índices
    __table_args__ = (
        Index("idx_compartido_evento", "evento_id"),
        Index("idx_compartido_usuario", "usuario_id"),
        Index("idx_compartido_plataforma", "plataforma"),
        Index("idx_compartido_fecha", "fecha_compartido"),
    )


# =====================================================
# ÍNDICES Y CONSTRAINTS
# =====================================================

# Índices para mejorar rendimiento de consultas
Index("idx_eventos_fecha_inicio", Evento.fecha_inicio)
Index("idx_eventos_estado", Evento.estado)
Index("idx_eventos_organizador", Evento.organizador_id)
Index("idx_eventos_categoria", Evento.categoria_id)
Index("idx_eventos_destacado", Evento.destacado)
Index("idx_eventos_aprobado", Evento.aprobado)
Index("idx_eventos_slug", Evento.slug)

# Constraint para verificar que fecha_fin > fecha_inicio
CheckConstraint(
    "fecha_fin > fecha_inicio",
    name="check_fecha_fin_mayor_inicio"
)
