from datetime import datetime
from decimal import Decimal
from enum import Enum as SQLEnum
from typing import Optional

from sqlalchemy import (
    Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, Text,
    Index, UniqueConstraint, CheckConstraint
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

Base = declarative_base()


class EstadoCarrito(str, SQLEnum):
    ACTIVO = "activo"
    ABANDONADO = "abandonado"
    COMPLETADO = "completado"
    EXPIRADO = "expirado"


class EstadoTransaccion(str, SQLEnum):
    PENDIENTE = "pendiente"
    PROCESANDO = "procesando"
    COMPLETADA = "completada"
    FALLIDA = "fallida"
    CANCELADA = "cancelada"
    REEMBOLSADA = "reembolsada"


class MetodoPago(str, SQLEnum):
    TARJETA_CREDITO = "tarjeta_credito"
    TARJETA_DEBITO = "tarjeta_debito"
    PAYPAL = "paypal"
    TRANSFERENCIA = "transferencia"
    EFECTIVO = "efectivo"
    CRYPTO = "crypto"


class TipoDescuento(str, SQLEnum):
    PORCENTAJE = "porcentaje"
    MONTO_FIJO = "monto_fijo"
    DESCUENTO_2X1 = "2x1"
    DESCUENTO_GRUPO = "grupo"


class EstadoPago(str, SQLEnum):
    PENDIENTE = "pendiente"
    AUTORIZADO = "autorizado"
    CAPTURADO = "capturado"
    RECHAZADO = "rechazado"
    REEMBOLSADO = "reembolsado"


# Modelos simplificados para referencias externas
class Usuario(Base):
    __tablename__ = "usuarios"
    __table_args__ = {"schema": "auth"}

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True)
    nombre = Column(String(255))
    activo = Column(Boolean, default=True)


class Evento(Base):
    __tablename__ = "eventos"
    __table_args__ = {"schema": "eventos"}

    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(255))
    fecha_inicio = Column(DateTime)
    activo = Column(Boolean, default=True)


class Localidad(Base):
    __tablename__ = "localidades"
    __table_args__ = {"schema": "localidades"}

    id = Column(Integer, primary_key=True, index=True)
    evento_id = Column(Integer, ForeignKey("eventos.eventos.id"))
    precio = Column(Numeric(10, 2))
    estado = Column(String(50))
    activo = Column(Boolean, default=True)


# Modelos del esquema de compras
class Carrito(Base):
    __tablename__ = "carritos"
    __table_args__ = {"schema": "compras"}

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("auth.usuarios.id"), nullable=False)
    evento_id = Column(Integer, ForeignKey("eventos.eventos.id"), nullable=False)
    estado = Column(SQLEnum(EstadoCarrito), nullable=False, default=EstadoCarrito.ACTIVO)
    subtotal = Column(Numeric(10, 2), nullable=False, default=0)
    descuento = Column(Numeric(10, 2), nullable=False, default=0)
    iva = Column(Numeric(10, 2), nullable=False, default=0)
    total = Column(Numeric(10, 2), nullable=False, default=0)
    moneda = Column(String(3), nullable=False, default="USD")
    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    fecha_expiracion = Column(DateTime, nullable=False)
    activo = Column(Boolean, default=True)

    # Relaciones
    usuario = relationship("Usuario", foreign_keys=[usuario_id])
    evento = relationship("Evento", foreign_keys=[evento_id])
    items = relationship("CarritoItem", back_populates="carrito", cascade="all, delete-orphan")
    transacciones = relationship("Transaccion", back_populates="carrito", cascade="all, delete-orphan")

    # Índices
    __table_args__ = (
        Index("idx_carrito_usuario_evento", "usuario_id", "evento_id"),
        Index("idx_carrito_estado", "estado"),
        Index("idx_carrito_expiracion", "fecha_expiracion"),
        {"schema": "compras"}
    )


class CarritoItem(Base):
    __tablename__ = "carrito_items"
    __table_args__ = {"schema": "compras"}

    id = Column(Integer, primary_key=True, index=True)
    carrito_id = Column(Integer, ForeignKey("compras.carritos.id"), nullable=False)
    localidad_id = Column(Integer, ForeignKey("localidades.localidades.id"), nullable=False)
    cantidad = Column(Integer, nullable=False, default=1)
    precio_unitario = Column(Numeric(10, 2), nullable=False)
    precio_total = Column(Numeric(10, 2), nullable=False)
    descuento_aplicado = Column(Numeric(10, 2), nullable=False, default=0)
    fecha_agregado = Column(DateTime, default=datetime.utcnow)
    activo = Column(Boolean, default=True)

    # Relaciones
    carrito = relationship("Carrito", back_populates="items")
    localidad = relationship("Localidad", foreign_keys=[localidad_id])

    # Índices
    __table_args__ = (
        Index("idx_carrito_item_carrito", "carrito_id"),
        Index("idx_carrito_item_localidad", "localidad_id"),
        {"schema": "compras"}
    )


class Transaccion(Base):
    __tablename__ = "transacciones"
    __table_args__ = {"schema": "compras"}

    id = Column(Integer, primary_key=True, index=True)
    carrito_id = Column(Integer, ForeignKey("compras.carritos.id"), nullable=False)
    usuario_id = Column(Integer, ForeignKey("auth.usuarios.id"), nullable=False)
    evento_id = Column(Integer, ForeignKey("eventos.eventos.id"), nullable=False)
    numero_transaccion = Column(String(50), unique=True, nullable=False)
    estado = Column(SQLEnum(EstadoTransaccion), nullable=False, default=EstadoTransaccion.PENDIENTE)
    metodo_pago = Column(SQLEnum(MetodoPago), nullable=False)
    subtotal = Column(Numeric(10, 2), nullable=False)
    descuento = Column(Numeric(10, 2), nullable=False, default=0)
    iva = Column(Numeric(10, 2), nullable=False, default=0)
    total = Column(Numeric(10, 2), nullable=False)
    moneda = Column(String(3), nullable=False, default="USD")
    fecha_transaccion = Column(DateTime, default=datetime.utcnow)
    fecha_confirmacion = Column(DateTime)
    fecha_cancelacion = Column(DateTime)
    motivo_cancelacion = Column(Text)
    activo = Column(Boolean, default=True)

    # Relaciones
    carrito = relationship("Carrito", back_populates="transacciones")
    usuario = relationship("Usuario", foreign_keys=[usuario_id])
    evento = relationship("Evento", foreign_keys=[evento_id])
    pagos = relationship("Pago", back_populates="transaccion", cascade="all, delete-orphan")
    tickets = relationship("Ticket", back_populates="transaccion", cascade="all, delete-orphan")

    # Índices
    __table_args__ = (
        Index("idx_transaccion_numero", "numero_transaccion"),
        Index("idx_transaccion_usuario", "usuario_id"),
        Index("idx_transaccion_evento", "evento_id"),
        Index("idx_transaccion_estado", "estado"),
        Index("idx_transaccion_fecha", "fecha_transaccion"),
        {"schema": "compras"}
    )


class Pago(Base):
    __tablename__ = "pagos"
    __table_args__ = {"schema": "compras"}

    id = Column(Integer, primary_key=True, index=True)
    transaccion_id = Column(Integer, ForeignKey("compras.transacciones.id"), nullable=False)
    proveedor_pago = Column(String(50), nullable=False)  # stripe, paypal, etc.
    id_pago_proveedor = Column(String(255), nullable=False)
    estado = Column(SQLEnum(EstadoPago), nullable=False, default=EstadoPago.PENDIENTE)
    monto = Column(Numeric(10, 2), nullable=False)
    moneda = Column(String(3), nullable=False, default="USD")
    datos_pago = Column(Text)  # JSON con detalles del pago
    fecha_pago = Column(DateTime, default=datetime.utcnow)
    fecha_confirmacion = Column(DateTime)
    fecha_reembolso = Column(DateTime)
    motivo_reembolso = Column(Text)
    activo = Column(Boolean, default=True)

    # Relaciones
    transaccion = relationship("Transaccion", back_populates="pagos")

    # Índices
    __table_args__ = (
        Index("idx_pago_transaccion", "transaccion_id"),
        Index("idx_pago_proveedor", "proveedor_pago"),
        Index("idx_pago_estado", "estado"),
        {"schema": "compras"}
    )


class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = {"schema": "compras"}

    id = Column(Integer, primary_key=True, index=True)
    transaccion_id = Column(Integer, ForeignKey("compras.transacciones.id"), nullable=False)
    localidad_id = Column(Integer, ForeignKey("localidades.localidades.id"), nullable=False)
    codigo_ticket = Column(String(100), unique=True, nullable=False)
    estado = Column(String(50), nullable=False, default="activo")
    precio = Column(Numeric(10, 2), nullable=False)
    fecha_emision = Column(DateTime, default=datetime.utcnow)
    fecha_uso = Column(DateTime)
    fecha_cancelacion = Column(DateTime)
    motivo_cancelacion = Column(Text)
    activo = Column(Boolean, default=True)

    # Relaciones
    transaccion = relationship("Transaccion", back_populates="tickets")
    localidad = relationship("Localidad", foreign_keys=[localidad_id])

    # Índices
    __table_args__ = (
        Index("idx_ticket_codigo", "codigo_ticket"),
        Index("idx_ticket_transaccion", "transaccion_id"),
        Index("idx_ticket_localidad", "localidad_id"),
        Index("idx_ticket_estado", "estado"),
        {"schema": "compras"}
    )


class Descuento(Base):
    __tablename__ = "descuentos"
    __table_args__ = {"schema": "compras"}

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(50), unique=True, nullable=False)
    descripcion = Column(Text, nullable=False)
    tipo = Column(SQLEnum(TipoDescuento), nullable=False)
    valor = Column(Numeric(10, 2), nullable=False)
    porcentaje_maximo = Column(Numeric(5, 2), nullable=False, default=100)
    fecha_inicio = Column(DateTime, nullable=False)
    fecha_fin = Column(DateTime, nullable=False)
    uso_maximo = Column(Integer, nullable=False, default=1)
    uso_actual = Column(Integer, nullable=False, default=0)
    activo = Column(Boolean, default=True)

    # Índices
    __table_args__ = (
        Index("idx_descuento_codigo", "codigo"),
        Index("idx_descuento_fechas", "fecha_inicio", "fecha_fin"),
        Index("idx_descuento_activo", "activo"),
        {"schema": "compras"}
    )


class HistorialPrecio(Base):
    __tablename__ = "historial_precios"
    __table_args__ = {"schema": "compras"}

    id = Column(Integer, primary_key=True, index=True)
    localidad_id = Column(Integer, ForeignKey("localidades.localidades.id"), nullable=False)
    precio_anterior = Column(Numeric(10, 2), nullable=False)
    precio_nuevo = Column(Numeric(10, 2), nullable=False)
    motivo_cambio = Column(Text)
    fecha_cambio = Column(DateTime, default=datetime.utcnow)
    usuario_cambio = Column(Integer, ForeignKey("auth.usuarios.id"))
    activo = Column(Boolean, default=True)

    # Relaciones
    localidad = relationship("Localidad", foreign_keys=[localidad_id])
    usuario = relationship("Usuario", foreign_keys=[usuario_cambio])

    # Índices
    __table_args__ = (
        Index("idx_historial_localidad", "localidad_id"),
        Index("idx_historial_fecha", "fecha_cambio"),
        {"schema": "compras"}
    )


class ConfiguracionPago(Base):
    __tablename__ = "configuraciones_pago"
    __table_args__ = {"schema": "compras"}

    id = Column(Integer, primary_key=True, index=True)
    proveedor = Column(String(50), nullable=False, unique=True)
    configuracion = Column(Text, nullable=False)  # JSON con configuración
    habilitado = Column(Boolean, default=True)
    modo_prueba = Column(Boolean, default=True)
    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    activo = Column(Boolean, default=True)

    # Índices
    __table_args__ = (
        Index("idx_config_proveedor", "proveedor"),
        Index("idx_config_habilitado", "habilitado"),
        {"schema": "compras"}
    )
