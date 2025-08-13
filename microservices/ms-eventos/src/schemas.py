"""
Esquemas Pydantic para el microservicio de eventos.
"""

from datetime import datetime
from typing import List, Optional, Union
from decimal import Decimal

from pydantic import BaseModel, Field, validator, HttpUrl


class BaseSchema(BaseModel):
    """Esquema base con configuración común."""

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: float(v)
        }


# =====================================================
# ESQUEMAS DE CATEGORÍAS
# =====================================================

class CategoriaBase(BaseSchema):
    """Esquema base para categorías."""
    nombre: str = Field(..., min_length=1, max_length=100)
    descripcion: Optional[str] = None
    icono: Optional[str] = Field(None, max_length=100)
    color: Optional[str] = Field(None, pattern=r'^#[0-9A-Fa-f]{6}$')
    orden: int = Field(0, ge=0)


class CategoriaCreate(CategoriaBase):
    """Esquema para crear una categoría."""
    pass


class CategoriaUpdate(BaseSchema):
    """Esquema para actualizar una categoría."""
    nombre: Optional[str] = Field(None, min_length=1, max_length=100)
    descripcion: Optional[str] = None
    icono: Optional[str] = Field(None, max_length=100)
    color: Optional[str] = Field(None, pattern=r'^#[0-9A-Fa-f]{6}$')
    orden: Optional[int] = Field(None, ge=0)
    activo: Optional[bool] = None


class CategoriaResponse(CategoriaBase):
    """Esquema de respuesta para categorías."""
    id: int
    activo: bool
    created_at: datetime
    updated_at: datetime


# =====================================================
# ESQUEMAS DE SUBCATEGORÍAS
# =====================================================

class SubcategoriaBase(BaseSchema):
    """Esquema base para subcategorías."""
    nombre: str = Field(..., min_length=1, max_length=100)
    descripcion: Optional[str] = None
    categoria_id: int
    orden: int = Field(0, ge=0)


class SubcategoriaCreate(SubcategoriaBase):
    """Esquema para crear una subcategoría."""
    pass


class SubcategoriaUpdate(BaseSchema):
    """Esquema para actualizar una subcategoría."""
    nombre: Optional[str] = Field(None, min_length=1, max_length=100)
    descripcion: Optional[str] = None
    orden: Optional[int] = Field(None, ge=0)
    activo: Optional[bool] = None


class SubcategoriaResponse(SubcategoriaBase):
    """Esquema de respuesta para subcategorías."""
    id: int
    activo: bool
    created_at: datetime
    updated_at: datetime
    categoria_padre: CategoriaResponse


# =====================================================
# ESQUEMAS DE TIPOS DE EVENTO
# =====================================================

class TipoEventoBase(BaseSchema):
    """Esquema base para tipos de evento."""
    nombre: str = Field(..., min_length=1, max_length=100)
    descripcion: Optional[str] = None
    caracteristicas: Optional[dict] = None


class TipoEventoCreate(TipoEventoBase):
    """Esquema para crear un tipo de evento."""
    pass


class TipoEventoUpdate(BaseSchema):
    """Esquema para actualizar un tipo de evento."""
    nombre: Optional[str] = Field(None, min_length=1, max_length=100)
    descripcion: Optional[str] = None
    caracteristicas: Optional[dict] = None
    activo: Optional[bool] = None


class TipoEventoResponse(TipoEventoBase):
    """Esquema de respuesta para tipos de evento."""
    id: int
    activo: bool
    created_at: datetime
    updated_at: datetime


# =====================================================
# ESQUEMAS DE ORGANIZADORES
# =====================================================

class OrganizadorBase(BaseSchema):
    """Esquema base para organizadores."""
    nombre_organizacion: str = Field(..., min_length=1, max_length=200)
    descripcion: Optional[str] = None
    sitio_web: Optional[HttpUrl] = None
    telefono: Optional[str] = Field(None, max_length=20)
    email_contacto: Optional[str] = Field(None, max_length=255)
    direccion: Optional[str] = None
    ciudad: Optional[str] = Field(None, max_length=100)
    pais: str = Field("Ecuador", max_length=100)
    codigo_postal: Optional[str] = Field(None, max_length=10)


class OrganizadorCreate(OrganizadorBase):
    """Esquema para crear un organizador."""
    usuario_id: int


class OrganizadorUpdate(BaseSchema):
    """Esquema para actualizar un organizador."""
    nombre_organizacion: Optional[str] = Field(None, min_length=1, max_length=200)
    descripcion: Optional[str] = None
    sitio_web: Optional[HttpUrl] = None
    telefono: Optional[str] = Field(None, max_length=20)
    email_contacto: Optional[str] = Field(None, max_length=255)
    direccion: Optional[str] = None
    ciudad: Optional[str] = Field(None, max_length=100)
    pais: Optional[str] = Field(None, max_length=100)
    codigo_postal: Optional[str] = Field(None, max_length=10)
    logo_url: Optional[str] = None
    banner_url: Optional[str] = None
    verificado: Optional[bool] = None
    activo: Optional[bool] = None


class OrganizadorResponse(OrganizadorBase):
    """Esquema de respuesta para organizadores."""
    id: int
    usuario_id: int
    logo_url: Optional[str] = None
    banner_url: Optional[str] = None
    documentos_verificacion: List[str] = []
    verificado: bool
    fecha_verificacion: Optional[datetime] = None
    activo: bool
    created_at: datetime
    updated_at: datetime


# =====================================================
# ESQUEMAS DE PERMISOS
# =====================================================

class PermisoOrganizadorBase(BaseSchema):
    """Esquema base para permisos de organizador."""
    organizador_id: int
    usuario_id: int
    tipo_permiso: str = Field(..., pattern=r'^(ADMIN|EDITOR|VIEWER)$')
    fecha_expiracion: Optional[datetime] = None


class PermisoOrganizadorCreate(PermisoOrganizadorBase):
    """Esquema para crear un permiso."""
    pass


class PermisoOrganizadorUpdate(BaseSchema):
    """Esquema para actualizar un permiso."""
    tipo_permiso: Optional[str] = Field(None, pattern=r'^(ADMIN|EDITOR|VIEWER)$')
    fecha_expiracion: Optional[datetime] = None
    activo: Optional[bool] = None


class PermisoOrganizadorResponse(PermisoOrganizadorBase):
    """Esquema de respuesta para permisos."""
    id: int
    activo: bool
    fecha_asignacion: datetime
    created_at: datetime
    updated_at: datetime


# =====================================================
# ESQUEMAS DE EVENTOS
# =====================================================

class EventoBase(BaseSchema):
    """Esquema base para eventos."""
    titulo: str = Field(..., min_length=1, max_length=200)
    descripcion: Optional[str] = None
    descripcion_corta: Optional[str] = Field(None, max_length=500)
    
    # Categorización
    categoria_id: int
    subcategoria_id: Optional[int] = None
    tipo_evento_id: int
    
    # Fechas y horarios
    fecha_inicio: datetime
    fecha_fin: datetime
    hora_inicio: Optional[str] = Field(None, pattern=r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$')
    hora_fin: Optional[str] = Field(None, pattern=r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$')
    zona_horaria: str = Field("America/Guayaquil", max_length=50)
    
    # Ubicación
    lugar_nombre: str = Field(..., min_length=1, max_length=200)
    lugar_direccion: Optional[str] = None
    lugar_ciudad: Optional[str] = Field(None, max_length=100)
    lugar_pais: str = Field("Ecuador", max_length=100)
    lugar_latitud: Optional[float] = Field(None, ge=-90, le=90)
    lugar_longitud: Optional[float] = Field(None, ge=-180, le=180)
    
    # Detalles del evento
    capacidad_maxima: Optional[int] = Field(None, gt=0)
    precio_minimo: Optional[float] = Field(None, ge=0)
    precio_maximo: Optional[float] = Field(None, ge=0)
    moneda: str = Field("USD", max_length=3)
    
    # Estado y visibilidad
    estado: str = Field("BORRADOR", pattern=r'^(BORRADOR|PUBLICADO|CANCELADO|FINALIZADO)$')
    visibilidad: str = Field("PUBLICO", pattern=r'^(PUBLICO|PRIVADO|SOLO_INVITADOS)$')
    destacado: bool = False
    requiere_aprobacion: bool = False
    max_reservas_por_usuario: int = Field(1, ge=1)
    
    # Metadatos
    tags: Optional[List[str]] = None
    palabras_clave: Optional[List[str]] = None
    idioma_principal: str = Field("es", max_length=10)
    idiomas_disponibles: Optional[List[str]] = None

    @validator('fecha_fin')
    def fecha_fin_mayor_inicio(cls, v, values):
        if 'fecha_inicio' in values and v <= values['fecha_inicio']:
            raise ValueError('La fecha de fin debe ser posterior a la fecha de inicio')
        return v

    @validator('precio_maximo')
    def precio_maximo_mayor_minimo(cls, v, values):
        if v is not None and 'precio_minimo' in values and values['precio_minimo'] is not None:
            if v < values['precio_minimo']:
                raise ValueError('El precio máximo debe ser mayor o igual al precio mínimo')
        return v


class EventoCreate(EventoBase):
    """Esquema para crear un evento."""
    organizador_id: int


class EventoUpdate(BaseSchema):
    """Esquema para actualizar un evento."""
    titulo: Optional[str] = Field(None, min_length=1, max_length=200)
    descripcion: Optional[str] = None
    descripcion_corta: Optional[str] = Field(None, max_length=500)
    categoria_id: Optional[int] = None
    subcategoria_id: Optional[int] = None
    tipo_evento_id: Optional[int] = None
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    hora_inicio: Optional[str] = Field(None, pattern=r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$')
    hora_fin: Optional[str] = Field(None, pattern=r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$')
    zona_horaria: Optional[str] = Field(None, max_length=50)
    lugar_nombre: Optional[str] = Field(None, min_length=1, max_length=200)
    lugar_direccion: Optional[str] = None
    lugar_ciudad: Optional[str] = Field(None, max_length=100)
    lugar_pais: Optional[str] = Field(None, max_length=100)
    lugar_latitud: Optional[float] = Field(None, ge=-90, le=90)
    lugar_longitud: Optional[float] = Field(None, ge=-180, le=180)
    capacidad_maxima: Optional[int] = Field(None, gt=0)
    precio_minimo: Optional[float] = Field(None, ge=0)
    precio_maximo: Optional[float] = Field(None, ge=0)
    moneda: Optional[str] = Field(None, max_length=3)
    estado: Optional[str] = Field(None, pattern=r'^(BORRADOR|PUBLICADO|CANCELADO|FINALIZADO)$')
    visibilidad: Optional[str] = Field(None, pattern=r'^(PUBLICO|PRIVADO|SOLO_INVITADOS)$')
    destacado: Optional[bool] = None
    aprobado: Optional[bool] = None
    tags: Optional[List[str]] = None
    palabras_clave: Optional[List[str]] = None
    idioma_principal: Optional[str] = Field(None, max_length=10)
    idiomas_disponibles: Optional[List[str]] = None


class EventoResponse(EventoBase):
    """Esquema de respuesta para eventos."""
    id: int
    slug: str
    organizador_id: int
    capacidad_disponible: Optional[int] = None
    aprobado: bool
    fecha_aprobacion: Optional[datetime] = None
    publicado_at: Optional[datetime] = None
    vistas_totales: int
    me_gusta: int
    compartidos: int
    created_at: datetime
    updated_at: datetime
    
    # Relaciones
    categoria: CategoriaResponse
    subcategoria: Optional[SubcategoriaResponse] = None
    tipo_evento: TipoEventoResponse
    organizador: OrganizadorResponse


class EventoListResponse(BaseSchema):
    """Esquema de respuesta para listas de eventos."""
    id: int
    titulo: str
    descripcion_corta: Optional[str] = None
    slug: str
    fecha_inicio: datetime
    fecha_fin: datetime
    lugar_nombre: str
    lugar_ciudad: Optional[str] = None
    precio_minimo: Optional[float] = None
    precio_maximo: Optional[float] = None
    moneda: str
    estado: str
    destacado: bool
    aprobado: bool
    vistas_totales: int
    me_gusta: int
    categoria: CategoriaResponse
    organizador: OrganizadorResponse


# =====================================================
# ESQUEMAS DE IMÁGENES
# =====================================================

class ImagenEventoBase(BaseSchema):
    """Esquema base para imágenes de eventos."""
    nombre_archivo: str = Field(..., max_length=255)
    alt_text: Optional[str] = Field(None, max_length=255)
    titulo: Optional[str] = Field(None, max_length=200)
    descripcion: Optional[str] = None
    orden: int = Field(0, ge=0)
    principal: bool = False


class ImagenEventoCreate(ImagenEventoBase):
    """Esquema para crear una imagen."""
    evento_id: int


class ImagenEventoUpdate(BaseSchema):
    """Esquema para actualizar una imagen."""
    alt_text: Optional[str] = Field(None, max_length=255)
    titulo: Optional[str] = Field(None, max_length=200)
    descripcion: Optional[str] = None
    orden: Optional[int] = Field(None, ge=0)
    principal: Optional[bool] = None
    activo: Optional[bool] = None


class ImagenEventoResponse(ImagenEventoBase):
    """Esquema de respuesta para imágenes."""
    id: int
    evento_id: int
    url_original: str
    url_thumbnail: Optional[str] = None
    url_medium: Optional[str] = None
    url_large: Optional[str] = None
    activo: bool
    # metadata: Optional[dict] = None  # TEMPORALMENTE COMENTADO
    created_at: datetime
    updated_at: datetime


# =====================================================
# ESQUEMAS DE DOCUMENTOS
# =====================================================

class DocumentoEventoBase(BaseSchema):
    """Esquema base para documentos de eventos."""
    nombre_archivo: str = Field(..., max_length=255)
    nombre_mostrar: str = Field(..., max_length=200)
    tipo_documento: str = Field(..., max_length=50)
    descripcion: Optional[str] = None
    version: str = Field("1.0", max_length=20)


class DocumentoEventoCreate(DocumentoEventoBase):
    """Esquema para crear un documento."""
    evento_id: int


class DocumentoEventoUpdate(BaseSchema):
    """Esquema para actualizar un documento."""
    nombre_mostrar: Optional[str] = Field(None, max_length=200)
    descripcion: Optional[str] = None
    version: Optional[str] = Field(None, max_length=20)
    activo: Optional[bool] = None


class DocumentoEventoResponse(DocumentoEventoBase):
    """Esquema de respuesta para documentos."""
    id: int
    evento_id: int
    url_archivo: str
    tamano_bytes: Optional[int] = None
    activo: bool
    created_at: datetime
    updated_at: datetime


# =====================================================
# ESQUEMAS DE LOCALIDADES
# =====================================================

class LocalidadEventoBase(BaseSchema):
    """Esquema base para localidades de eventos."""
    nombre: str = Field(..., min_length=1, max_length=100)
    descripcion: Optional[str] = None
    tipo_localidad: str = Field(..., max_length=50)
    capacidad_total: int = Field(..., gt=0)
    precio: float = Field(..., ge=0)
    moneda: str = Field("USD", max_length=3)
    color: Optional[str] = Field(None, pattern=r'^#[0-9A-Fa-f]{6}$')
    orden: int = Field(0, ge=0)


class LocalidadEventoCreate(LocalidadEventoBase):
    """Esquema para crear una localidad."""
    evento_id: int


class LocalidadEventoUpdate(BaseSchema):
    """Esquema para actualizar una localidad."""
    nombre: Optional[str] = Field(None, min_length=1, max_length=100)
    descripcion: Optional[str] = None
    tipo_localidad: Optional[str] = Field(None, max_length=50)
    capacidad_total: Optional[int] = Field(None, gt=0)
    precio: Optional[float] = Field(None, ge=0)
    moneda: Optional[str] = Field(None, max_length=3)
    color: Optional[str] = Field(None, pattern=r'^#[0-9A-Fa-f]{6}$')
    orden: Optional[int] = Field(None, ge=0)
    activo: Optional[bool] = None


class LocalidadEventoResponse(LocalidadEventoBase):
    """Esquema de respuesta para localidades."""
    id: int
    evento_id: int
    capacidad_disponible: int
    activo: bool
    created_at: datetime
    updated_at: datetime


# =====================================================
# ESQUEMAS DE SESIONES
# =====================================================

class SesionEventoBase(BaseSchema):
    """Esquema base para sesiones de eventos."""
    nombre: Optional[str] = Field(None, max_length=200)
    fecha_inicio: datetime
    fecha_fin: datetime
    hora_inicio: Optional[str] = Field(None, pattern=r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$')
    hora_fin: Optional[str] = Field(None, pattern=r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$')
    capacidad_maxima: Optional[int] = Field(None, gt=0)
    notas: Optional[str] = None

    @validator('fecha_fin')
    def fecha_fin_mayor_inicio(cls, v, values):
        if 'fecha_inicio' in values and v <= values['fecha_inicio']:
            raise ValueError('La fecha de fin debe ser posterior a la fecha de inicio')
        return v


class SesionEventoCreate(SesionEventoBase):
    """Esquema para crear una sesión."""
    evento_id: int


class SesionEventoUpdate(BaseSchema):
    """Esquema para actualizar una sesión."""
    nombre: Optional[str] = Field(None, max_length=200)
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    hora_inicio: Optional[str] = Field(None, pattern=r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$')
    hora_fin: Optional[str] = Field(None, pattern=r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$')
    capacidad_maxima: Optional[int] = Field(None, gt=0)
    notas: Optional[str] = None
    estado: Optional[str] = Field(None, pattern=r'^(ACTIVA|CANCELADA|COMPLETADA)$')


class SesionEventoResponse(SesionEventoBase):
    """Esquema de respuesta para sesiones."""
    id: int
    evento_id: int
    capacidad_disponible: Optional[int] = None
    estado: str
    created_at: datetime
    updated_at: datetime


# =====================================================
# ESQUEMAS DE PROMOCIONES
# =====================================================

class PromocionEventoBase(BaseSchema):
    """Esquema base para promociones de eventos."""
    codigo: str = Field(..., min_length=1, max_length=50)
    nombre: str = Field(..., min_length=1, max_length=200)
    descripcion: Optional[str] = None
    tipo_descuento: str = Field(..., pattern=r'^(PORCENTAJE|MONTO_FIJO)$')
    valor_descuento: float = Field(..., gt=0)
    moneda: str = Field("USD", max_length=3)
    fecha_inicio: datetime
    fecha_fin: datetime
    max_usos: Optional[int] = Field(None, gt=0)
    min_compra: Optional[float] = Field(None, ge=0)
    max_descuento: Optional[float] = Field(None, ge=0)
    aplica_a_localidades: Optional[List[str]] = None

    @validator('fecha_fin')
    def fecha_fin_mayor_inicio(cls, v, values):
        if 'fecha_inicio' in values and v <= values['fecha_inicio']:
            raise ValueError('La fecha de fin debe ser posterior a la fecha de inicio')
        return v


class PromocionEventoCreate(PromocionEventoBase):
    """Esquema para crear una promoción."""
    evento_id: int


class PromocionEventoUpdate(BaseSchema):
    """Esquema para actualizar una promoción."""
    codigo: Optional[str] = Field(None, min_length=1, max_length=50)
    nombre: Optional[str] = Field(None, min_length=1, max_length=200)
    descripcion: Optional[str] = None
    tipo_descuento: Optional[str] = Field(None, pattern=r'^(PORCENTAJE|MONTO_FIJO)$')
    valor_descuento: Optional[float] = Field(None, gt=0)
    moneda: Optional[str] = Field(None, max_length=3)
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    max_usos: Optional[int] = Field(None, gt=0)
    min_compra: Optional[float] = Field(None, ge=0)
    max_descuento: Optional[float] = Field(None, ge=0)
    aplica_a_localidades: Optional[List[str]] = None
    activo: Optional[bool] = None


class PromocionEventoResponse(PromocionEventoBase):
    """Esquema de respuesta para promociones."""
    id: int
    evento_id: int
    usos_actuales: int
    activo: bool
    created_at: datetime
    updated_at: datetime


# =====================================================
# ESQUEMAS DE BÚSQUEDA Y FILTROS
# =====================================================

class EventoFiltros(BaseSchema):
    """Esquema para filtros de búsqueda de eventos."""
    q: Optional[str] = None  # Búsqueda por texto
    categoria_id: Optional[int] = None
    subcategoria_id: Optional[int] = None
    tipo_evento_id: Optional[int] = None
    organizador_id: Optional[int] = None
    fecha_desde: Optional[datetime] = None
    fecha_hasta: Optional[datetime] = None
    precio_min: Optional[float] = None
    precio_max: Optional[float] = None
    moneda: Optional[str] = None
    ciudad: Optional[str] = None
    pais: Optional[str] = None
    estado: Optional[str] = None
    destacado: Optional[bool] = None
    aprobado: Optional[bool] = None
    tags: Optional[List[str]] = None
    idioma: Optional[str] = None
    ordenar_por: str = Field("fecha_inicio", pattern=r'^(fecha_inicio|precio_minimo|vistas_totales|me_gusta|created_at)$')
    orden: str = Field("asc", pattern=r'^(asc|desc)$')
    pagina: int = Field(1, ge=1)
    por_pagina: int = Field(20, ge=1, le=100)


class EventoBusquedaResponse(BaseSchema):
    """Esquema de respuesta para búsquedas de eventos."""
    eventos: List[EventoListResponse]
    total: int
    pagina: int
    por_pagina: int
    total_paginas: int
    filtros_aplicados: EventoFiltros


# =====================================================
# ESQUEMAS DE ESTADÍSTICAS
# =====================================================

class EstadisticasEvento(BaseSchema):
    """Esquema para estadísticas de un evento."""
    evento_id: int
    vistas_totales: int
    vistas_hoy: int
    vistas_semana: int
    vistas_mes: int
    me_gusta: int
    compartidos: int
    reservas_totales: int
    reservas_pendientes: int
    reservas_confirmadas: int
    ingresos_totales: float
    ingresos_mes: float
    capacidad_ocupada: float  # Porcentaje


class EstadisticasOrganizador(BaseSchema):
    """Esquema para estadísticas de un organizador."""
    organizador_id: int
    total_eventos: int
    eventos_activos: int
    eventos_publicados: int
    eventos_borrador: int
    eventos_cancelados: int
    total_vistas: int
    total_me_gusta: int
    total_compartidos: int
    total_reservas: int
    total_ingresos: float
    eventos_por_categoria: dict
    eventos_por_mes: dict


# =====================================================
# ESQUEMAS DE RESPUESTA COMÚN
# =====================================================

class MensajeResponse(BaseSchema):
    """Esquema para respuestas de mensajes."""
    mensaje: str
    tipo: str = Field("success", pattern=r'^(success|info|warning|error)$')


class ErrorResponse(BaseSchema):
    """Esquema para respuestas de error."""
    error: str
    detalle: Optional[str] = None
    codigo: Optional[str] = None


class PaginacionResponse(BaseSchema):
    """Esquema para respuestas paginadas."""
    pagina: int
    por_pagina: int
    total: int
    total_paginas: int
    tiene_siguiente: bool
    tiene_anterior: bool


class HealthCheckResponse(BaseSchema):
    """Esquema para health checks."""
    status: str
    timestamp: datetime
    service: str
    version: str
    environment: str
    database: str
    redis: str
    rabbitmq: str
    uptime: float
