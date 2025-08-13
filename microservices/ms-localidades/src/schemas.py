"""
Esquemas Pydantic para el microservicio de localidades.
"""

from datetime import datetime
from typing import Optional, List
from decimal import Decimal
from pydantic import BaseModel, Field, validator
from enum import Enum


# Enums
class EstadoLocalidadEnum(str, Enum):
    DISPONIBLE = "disponible"
    RESERVADA = "reservada"
    VENDIDA = "vendida"
    BLOQUEADA = "bloqueada"
    MANTENIMIENTO = "mantenimiento"


class TipoLocalidadEnum(str, Enum):
    GENERAL = "general"
    VIP = "vip"
    PREMIUM = "premium"
    DISCAPACIDAD = "discapacidad"
    COMPAÑIA = "compañia"


# Schemas base
class BaseSchema(BaseModel):
    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v),
            datetime: lambda v: v.isoformat()
        }


# Schemas de respuesta
class UsuarioResponse(BaseSchema):
    id: int
    email: str
    nombre: str
    apellido: str
    activo: bool


class EventoResponse(BaseSchema):
    id: int
    titulo: str
    slug: str
    fecha_inicio: datetime
    fecha_fin: datetime
    activo: bool


class VenueResponse(BaseSchema):
    id: int
    nombre: str
    direccion: str
    ciudad: str
    provincia: str
    pais: str
    codigo_postal: Optional[str]
    capacidad_total: int
    descripcion: Optional[str]
    imagen_url: Optional[str]
    coordenadas_lat: Optional[Decimal]
    coordenadas_lng: Optional[Decimal]
    activo: bool
    created_at: datetime
    updated_at: datetime


class SalaResponse(BaseSchema):
    id: int
    venue_id: int
    nombre: str
    capacidad: int
    descripcion: Optional[str]
    imagen_url: Optional[str]
    activo: bool
    created_at: datetime
    updated_at: datetime


class SeccionResponse(BaseSchema):
    id: int
    sala_id: int
    nombre: str
    descripcion: Optional[str]
    color: Optional[str]
    activo: bool
    created_at: datetime
    updated_at: datetime


class FilaResponse(BaseSchema):
    id: int
    seccion_id: int
    nombre: str
    orden: int
    activo: bool
    created_at: datetime
    updated_at: datetime


class AsientoResponse(BaseSchema):
    id: int
    fila_id: int
    numero: int
    tipo: TipoLocalidadEnum
    activo: bool
    created_at: datetime
    updated_at: datetime


class LocalidadResponse(BaseSchema):
    id: int
    evento_id: int
    asiento_id: int
    precio: Decimal
    estado: EstadoLocalidadEnum
    descripcion: Optional[str]
    activo: bool
    created_at: datetime
    updated_at: datetime


class ReservaResponse(BaseSchema):
    id: int
    localidad_id: int
    usuario_id: int
    estado: EstadoLocalidadEnum
    fecha_expiracion: datetime
    created_at: datetime
    updated_at: datetime


class ConfiguracionLocalidadResponse(BaseSchema):
    id: int
    evento_id: int
    seccion_id: int
    precio_base: Decimal
    descuento_porcentaje: Decimal
    activo: bool
    created_at: datetime
    updated_at: datetime


class HistorialLocalidadResponse(BaseSchema):
    id: int
    localidad_id: int
    estado_anterior: Optional[EstadoLocalidadEnum]
    estado_nuevo: EstadoLocalidadEnum
    usuario_id: Optional[int]
    motivo: Optional[str]
    created_at: datetime


# Schemas de creación
class VenueCreate(BaseSchema):
    nombre: str = Field(..., min_length=1, max_length=255)
    direccion: str = Field(..., min_length=1)
    ciudad: str = Field(..., min_length=1, max_length=100)
    provincia: str = Field(..., min_length=1, max_length=100)
    pais: str = Field(default="Ecuador", max_length=100)
    codigo_postal: Optional[str] = Field(None, max_length=10)
    capacidad_total: int = Field(..., gt=0)
    descripcion: Optional[str] = None
    imagen_url: Optional[str] = Field(None, max_length=500)
    coordenadas_lat: Optional[Decimal] = Field(None, ge=-90, le=90)
    coordenadas_lng: Optional[Decimal] = Field(None, ge=-180, le=180)


class SalaCreate(BaseSchema):
    venue_id: int = Field(..., gt=0)
    nombre: str = Field(..., min_length=1, max_length=255)
    capacidad: int = Field(..., gt=0)
    descripcion: Optional[str] = None
    imagen_url: Optional[str] = Field(None, max_length=500)


class SeccionCreate(BaseSchema):
    sala_id: int = Field(..., gt=0)
    nombre: str = Field(..., min_length=1, max_length=255)
    descripcion: Optional[str] = None
    color: Optional[str] = Field(None, pattern=r'^#[0-9A-Fa-f]{6}$')


class FilaCreate(BaseSchema):
    seccion_id: int = Field(..., gt=0)
    nombre: str = Field(..., min_length=1, max_length=10)
    orden: int = Field(..., ge=0)


class AsientoCreate(BaseSchema):
    fila_id: int = Field(..., gt=0)
    numero: int = Field(..., gt=0)
    tipo: TipoLocalidadEnum = TipoLocalidadEnum.GENERAL


class LocalidadCreate(BaseSchema):
    evento_id: int = Field(..., gt=0)
    asiento_id: int = Field(..., gt=0)
    precio: Decimal = Field(..., gt=0)
    descripcion: Optional[str] = None


class ReservaCreate(BaseSchema):
    localidad_id: int = Field(..., gt=0)
    usuario_id: int = Field(..., gt=0)
    fecha_expiracion: Optional[datetime] = None


class ConfiguracionLocalidadCreate(BaseSchema):
    evento_id: int = Field(..., gt=0)
    seccion_id: int = Field(..., gt=0)
    precio_base: Decimal = Field(..., gt=0)
    descuento_porcentaje: Decimal = Field(default=0, ge=0, le=100)


# Schemas de actualización
class VenueUpdate(BaseSchema):
    nombre: Optional[str] = Field(None, min_length=1, max_length=255)
    direccion: Optional[str] = Field(None, min_length=1)
    ciudad: Optional[str] = Field(None, min_length=1, max_length=100)
    provincia: Optional[str] = Field(None, min_length=1, max_length=100)
    pais: Optional[str] = Field(None, max_length=100)
    codigo_postal: Optional[str] = Field(None, max_length=10)
    capacidad_total: Optional[int] = Field(None, gt=0)
    descripcion: Optional[str] = None
    imagen_url: Optional[str] = Field(None, max_length=500)
    coordenadas_lat: Optional[Decimal] = Field(None, ge=-90, le=90)
    coordenadas_lng: Optional[Decimal] = Field(None, ge=-180, le=180)
    activo: Optional[bool] = None


class SalaUpdate(BaseSchema):
    nombre: Optional[str] = Field(None, min_length=1, max_length=255)
    capacidad: Optional[int] = Field(None, gt=0)
    descripcion: Optional[str] = None
    imagen_url: Optional[str] = Field(None, max_length=500)
    activo: Optional[bool] = None


class SeccionUpdate(BaseSchema):
    nombre: Optional[str] = Field(None, min_length=1, max_length=255)
    descripcion: Optional[str] = None
    color: Optional[str] = Field(None, pattern=r'^#[0-9A-Fa-f]{6}$')
    activo: Optional[bool] = None


class FilaUpdate(BaseSchema):
    nombre: Optional[str] = Field(None, min_length=1, max_length=10)
    orden: Optional[int] = Field(None, ge=0)
    activo: Optional[bool] = None


class AsientoUpdate(BaseSchema):
    numero: Optional[int] = Field(None, gt=0)
    tipo: Optional[TipoLocalidadEnum] = None
    activo: Optional[bool] = None


class LocalidadUpdate(BaseSchema):
    precio: Optional[Decimal] = Field(None, gt=0)
    estado: Optional[EstadoLocalidadEnum] = None
    descripcion: Optional[str] = None
    activo: Optional[bool] = None


class ConfiguracionLocalidadUpdate(BaseSchema):
    precio_base: Optional[Decimal] = Field(None, gt=0)
    descuento_porcentaje: Optional[Decimal] = Field(None, ge=0, le=100)
    activo: Optional[bool] = None


# Schemas especializados
class LocalidadDisponibilidadResponse(BaseSchema):
    id: int
    evento_id: int
    asiento_id: int
    precio: Decimal
    estado: EstadoLocalidadEnum
    descripcion: Optional[str]
    asiento: AsientoResponse
    fila: FilaResponse
    seccion: SeccionResponse
    sala: SalaResponse
    venue: VenueResponse


class MapaAsientosResponse(BaseSchema):
    evento_id: int
    venue: VenueResponse
    salas: List[SalaResponse]
    secciones: List[SeccionResponse]
    filas: List[FilaResponse]
    asientos: List[AsientoResponse]
    localidades: List[LocalidadResponse]
    configuraciones: List[ConfiguracionLocalidadResponse]


class ReservaTemporalResponse(BaseSchema):
    id: int
    localidad_id: int
    usuario_id: int
    estado: EstadoLocalidadEnum
    fecha_expiracion: datetime
    tiempo_restante: int  # segundos restantes
    localidad: LocalidadResponse


class EstadisticasLocalidadesResponse(BaseSchema):
    evento_id: int
    total_localidades: int
    disponibles: int
    reservadas: int
    vendidas: int
    bloqueadas: int
    mantenimiento: int
    porcentaje_ocupacion: Decimal
    precio_promedio: Decimal
    precio_minimo: Decimal
    precio_maximo: Decimal


# Schemas de filtros y búsqueda
class FiltroLocalidades(BaseSchema):
    evento_id: Optional[int] = None
    venue_id: Optional[int] = None
    sala_id: Optional[int] = None
    seccion_id: Optional[int] = None
    estado: Optional[EstadoLocalidadEnum] = None
    tipo: Optional[TipoLocalidadEnum] = None
    precio_min: Optional[Decimal] = None
    precio_max: Optional[Decimal] = None
    activo: Optional[bool] = True


class PaginacionLocalidades(BaseSchema):
    pagina: int = Field(default=1, ge=1)
    por_pagina: int = Field(default=20, ge=1, le=100)
    total: int
    total_paginas: int
    localidades: List[LocalidadResponse]


# Schemas de WebSocket
class WebSocketMessage(BaseSchema):
    tipo: str
    evento_id: int
    data: dict
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class WebSocketLocalidadUpdate(BaseSchema):
    tipo: str = "localidad_update"
    localidad_id: int
    estado: EstadoLocalidadEnum
    usuario_id: Optional[int]
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class WebSocketReservaUpdate(BaseSchema):
    tipo: str = "reserva_update"
    reserva_id: int
    localidad_id: int
    usuario_id: int
    estado: EstadoLocalidadEnum
    fecha_expiracion: datetime
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# Schemas de respuesta de API
class APIResponse(BaseSchema):
    success: bool
    message: str
    data: Optional[dict] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ErrorResponse(BaseSchema):
    success: bool = False
    error: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
