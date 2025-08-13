from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, validator
from enum import Enum


# Esquemas base
class BaseSchema(BaseModel):
    model_config = {
        "from_attributes": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: float(v)
        },
        "use_enum_values": True,
        "validate_assignment": True,
        "strict": False
    }


# Enums para los esquemas
class EstadoCarritoEnum(str, Enum):
    ACTIVO = "activo"
    ABANDONADO = "abandonado"
    COMPLETADO = "completado"
    EXPIRADO = "expirado"


class EstadoTransaccionEnum(str, Enum):
    PENDIENTE = "pendiente"
    PROCESANDO = "procesando"
    COMPLETADA = "completada"
    FALLIDA = "fallida"
    CANCELADA = "cancelada"
    REEMBOLSADA = "reembolsada"


class MetodoPagoEnum(str, Enum):
    TARJETA_CREDITO = "tarjeta_credito"
    TARJETA_DEBITO = "tarjeta_debito"
    PAYPAL = "paypal"
    TRANSFERENCIA = "transferencia"
    EFECTIVO = "efectivo"
    CRYPTO = "crypto"


class TipoDescuentoEnum(str, Enum):
    PORCENTAJE = "porcentaje"
    MONTO_FIJO = "monto_fijo"
    DESCUENTO_2X1 = "2x1"
    DESCUENTO_GRUPO = "grupo"


class EstadoPagoEnum(str, Enum):
    PENDIENTE = "pendiente"
    AUTORIZADO = "autorizado"
    CAPTURADO = "capturado"
    RECHAZADO = "rechazado"
    REEMBOLSADO = "reembolsado"


# Esquemas de respuesta
class UsuarioResponse(BaseSchema):
    id: int
    email: str
    nombre: str
    activo: bool


class EventoResponse(BaseSchema):
    id: int
    titulo: str
    fecha_inicio: datetime
    activo: bool


class LocalidadResponse(BaseSchema):
    id: int
    evento_id: int
    precio: Decimal
    estado: str
    activo: bool


class CarritoItemResponse(BaseSchema):
    id: int
    localidad_id: int
    cantidad: int
    precio_unitario: Decimal
    precio_total: Decimal
    descuento_aplicado: Decimal
    fecha_agregado: datetime
    localidad: LocalidadResponse


class CarritoResponse(BaseSchema):
    id: int
    usuario_id: int
    evento_id: int
    estado: EstadoCarritoEnum
    subtotal: Decimal
    descuento: Decimal
    iva: Decimal
    total: Decimal
    moneda: str
    fecha_creacion: datetime
    fecha_actualizacion: datetime
    fecha_expiracion: datetime
    usuario: UsuarioResponse
    evento: EventoResponse
    items: List[CarritoItemResponse]


class PagoResponse(BaseSchema):
    id: int
    transaccion_id: int
    proveedor_pago: str
    id_pago_proveedor: str
    estado: EstadoPagoEnum
    monto: Decimal
    moneda: str
    datos_pago: Optional[str]
    fecha_pago: datetime
    fecha_confirmacion: Optional[datetime]
    fecha_reembolso: Optional[datetime]
    motivo_reembolso: Optional[str]


class TicketResponse(BaseSchema):
    id: int
    transaccion_id: int
    localidad_id: int
    codigo_ticket: str
    estado: str
    precio: Decimal
    fecha_emision: datetime
    fecha_uso: Optional[datetime]
    fecha_cancelacion: Optional[datetime]
    motivo_cancelacion: Optional[str]
    localidad: LocalidadResponse


class TransaccionResponse(BaseSchema):
    id: int
    carrito_id: int
    usuario_id: int
    evento_id: int
    numero_transaccion: str
    estado: EstadoTransaccionEnum
    metodo_pago: MetodoPagoEnum
    subtotal: Decimal
    descuento: Decimal
    iva: Decimal
    total: Decimal
    moneda: str
    fecha_transaccion: datetime
    fecha_confirmacion: Optional[datetime]
    fecha_cancelacion: Optional[datetime]
    motivo_cancelacion: Optional[str]
    usuario: UsuarioResponse
    evento: EventoResponse
    pagos: List[PagoResponse]
    tickets: List[TicketResponse]


class DescuentoResponse(BaseSchema):
    id: int
    codigo: str
    descripcion: str
    tipo: TipoDescuentoEnum
    valor: Decimal
    porcentaje_maximo: Decimal
    fecha_inicio: datetime
    fecha_fin: datetime
    uso_maximo: int
    uso_actual: int
    activo: bool


class HistorialPrecioResponse(BaseSchema):
    id: int
    localidad_id: int
    precio_anterior: Decimal
    precio_nuevo: Decimal
    motivo_cambio: Optional[str]
    fecha_cambio: datetime
    usuario_cambio: Optional[int]


class ConfiguracionPagoResponse(BaseSchema):
    id: int
    proveedor: str
    configuracion: str
    habilitado: bool
    modo_prueba: bool
    fecha_creacion: datetime
    fecha_actualizacion: datetime
    activo: bool


# Esquemas de creación
class CarritoItemCreate(BaseSchema):
    localidad_id: int
    cantidad: int = Field(ge=1, le=10)

    @validator('cantidad')
    def validate_cantidad(cls, v):
        if v < 1 or v > 10:
            raise ValueError('La cantidad debe estar entre 1 y 10')
        return v


class CarritoCreate(BaseSchema):
    evento_id: int
    moneda: str = "USD"


class CarritoUpdate(BaseSchema):
    estado: Optional[EstadoCarritoEnum] = None
    fecha_expiracion: Optional[datetime] = None


class TransaccionCreate(BaseSchema):
    carrito_id: int
    metodo_pago: MetodoPagoEnum
    datos_pago: Optional[dict] = None


class TransaccionUpdate(BaseSchema):
    estado: Optional[EstadoTransaccionEnum] = None
    fecha_confirmacion: Optional[datetime] = None
    fecha_cancelacion: Optional[datetime] = None
    motivo_cancelacion: Optional[str] = None


class PagoCreate(BaseSchema):
    transaccion_id: int
    proveedor_pago: str
    id_pago_proveedor: str
    monto: Decimal
    moneda: str = "USD"
    datos_pago: Optional[str] = None


class PagoUpdate(BaseSchema):
    estado: Optional[EstadoPagoEnum] = None
    fecha_confirmacion: Optional[datetime] = None
    fecha_reembolso: Optional[datetime] = None
    motivo_reembolso: Optional[str] = None


class TicketCreate(BaseSchema):
    transaccion_id: int
    localidad_id: int
    codigo_ticket: str
    precio: Decimal


class TicketUpdate(BaseSchema):
    estado: Optional[str] = None
    fecha_uso: Optional[datetime] = None
    fecha_cancelacion: Optional[datetime] = None
    motivo_cancelacion: Optional[str] = None


class DescuentoCreate(BaseSchema):
    codigo: str = Field(min_length=3, max_length=50)
    descripcion: str = Field(min_length=10, max_length=500)
    tipo: TipoDescuentoEnum
    valor: Decimal = Field(gt=0)
    porcentaje_maximo: Decimal = Field(ge=0, le=100)
    fecha_inicio: datetime
    fecha_fin: datetime
    uso_maximo: int = Field(ge=1)


class DescuentoUpdate(BaseSchema):
    descripcion: Optional[str] = None
    valor: Optional[Decimal] = None
    porcentaje_maximo: Optional[Decimal] = None
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    uso_maximo: Optional[int] = None
    activo: Optional[bool] = None


class ConfiguracionPagoCreate(BaseSchema):
    proveedor: str = Field(min_length=2, max_length=50)
    configuracion: str
    habilitado: bool = True
    modo_prueba: bool = True


class ConfiguracionPagoUpdate(BaseSchema):
    configuracion: Optional[str] = None
    habilitado: Optional[bool] = None
    modo_prueba: Optional[bool] = None


# Esquemas especializados
class CarritoResumenResponse(BaseSchema):
    id: int
    evento_id: int
    estado: EstadoCarritoEnum
    total_items: int
    subtotal: Decimal
    descuento: Decimal
    iva: Decimal
    total: Decimal
    moneda: str
    fecha_expiracion: datetime
    evento: EventoResponse


class TransaccionResumenResponse(BaseSchema):
    id: int
    numero_transaccion: str
    estado: EstadoTransaccionEnum
    total: Decimal
    moneda: str
    fecha_transaccion: datetime
    evento: EventoResponse


class ResumenCompraResponse(BaseSchema):
    transaccion: TransaccionResumenResponse
    tickets: List[TicketResponse]
    pago: PagoResponse


class AplicarDescuentoRequest(BaseSchema):
    codigo_descuento: str
    carrito_id: int


class AplicarDescuentoResponse(BaseSchema):
    descuento_aplicado: bool
    monto_descuento: Decimal
    nuevo_total: Decimal
    mensaje: str


class ProcesarPagoRequest(BaseSchema):
    carrito_id: int
    metodo_pago: MetodoPagoEnum
    datos_pago: dict
    aplicar_descuento: Optional[str] = None


class ProcesarPagoResponse(BaseSchema):
    transaccion_id: int
    numero_transaccion: str
    estado: EstadoTransaccionEnum
    total: Decimal
    moneda: str
    tickets_generados: int
    mensaje: str


class FiltroCarrito(BaseSchema):
    usuario_id: Optional[int] = None
    evento_id: Optional[int] = None
    estado: Optional[EstadoCarritoEnum] = None
    fecha_desde: Optional[datetime] = None
    fecha_hasta: Optional[datetime] = None


class FiltroTransaccion(BaseSchema):
    usuario_id: Optional[int] = None
    evento_id: Optional[int] = None
    estado: Optional[EstadoTransaccionEnum] = None
    metodo_pago: Optional[MetodoPagoEnum] = None
    fecha_desde: Optional[datetime] = None
    fecha_hasta: Optional[datetime] = None


class PaginacionBase(BaseSchema):
    skip: int = Field(ge=0, default=0)
    limit: int = Field(ge=1, le=100, default=20)


class PaginacionCarrito(PaginacionBase):
    pass


class PaginacionTransaccion(PaginacionBase):
    pass


# Esquemas de WebSocket
class WebSocketMessage(BaseSchema):
    tipo: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class WebSocketCarritoUpdate(WebSocketMessage):
    tipo: str = "carrito_update"
    carrito_id: int
    usuario_id: int
    evento_id: int
    estado: EstadoCarritoEnum
    total: Decimal
    items_count: int


class WebSocketTransaccionUpdate(WebSocketMessage):
    tipo: str = "transaccion_update"
    transaccion_id: int
    usuario_id: int
    evento_id: int
    estado: EstadoTransaccionEnum
    total: Decimal
    metodo_pago: MetodoPagoEnum


class WebSocketPagoUpdate(WebSocketMessage):
    tipo: str = "pago_update"
    pago_id: int
    transaccion_id: int
    estado: EstadoPagoEnum
    monto: Decimal
    proveedor: str


class WebSocketTicketUpdate(WebSocketMessage):
    tipo: str = "ticket_update"
    ticket_id: int
    transaccion_id: int
    codigo_ticket: str
    estado: str
    localidad_id: int


# Esquemas de estadísticas
class EstadisticasComprasResponse(BaseSchema):
    total_transacciones: int
    transacciones_completadas: int
    transacciones_pendientes: int
    transacciones_canceladas: int
    total_ventas: Decimal
    promedio_ticket: Decimal
    metodo_pago_mas_usado: str
    evento_mas_vendido: Optional[str]
    fecha_estadisticas: datetime


class EstadisticasEventoResponse(BaseSchema):
    evento_id: int
    evento_titulo: str
    total_entradas_vendidas: int
    total_ventas: Decimal
    promedio_precio: Decimal
    metodo_pago_distribucion: dict
    fecha_estadisticas: datetime


# Esquemas de validación
class ValidarLocalidadRequest(BaseSchema):
    localidad_id: int
    cantidad: int = Field(ge=1, le=10)


class ValidarLocalidadResponse(BaseSchema):
    disponible: bool
    precio: Decimal
    mensaje: str


class ValidarDescuentoRequest(BaseSchema):
    codigo: str
    carrito_id: int


class ValidarDescuentoResponse(BaseSchema):
    valido: bool
    descuento: Optional[DescuentoResponse] = None
    mensaje: str
    monto_aplicable: Optional[Decimal] = None
