import logging
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Optional, Tuple

from sqlalchemy import select, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..models import (
    Carrito, CarritoItem, Transaccion, Pago, Ticket, Descuento,
    EstadoCarrito, EstadoTransaccion, EstadoPago, MetodoPago
)
from ..schemas import (
    CarritoCreate, CarritoItemCreate, TransaccionCreate, PagoCreate,
    TicketCreate, DescuentoCreate
)
from ..config import settings

logger = logging.getLogger(__name__)


class CompraService:
    """Servicio principal para la gestión de compras."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # Métodos de Carrito
    async def create_carrito(self, carrito_data: CarritoCreate, usuario_id: int) -> Carrito:
        """Crea un nuevo carrito de compras."""
        try:
            # Verificar que no exista un carrito activo para el mismo usuario y evento
            existing_carrito = await self.get_carrito_activo_usuario_evento(usuario_id, carrito_data.evento_id)
            if existing_carrito:
                # Actualizar el carrito existente
                existing_carrito.fecha_expiracion = datetime.utcnow() + timedelta(seconds=settings.max_carrito_tiempo)
                await self.db.commit()
                await self.db.refresh(existing_carrito)
                return existing_carrito
            
            # Crear nuevo carrito
            fecha_expiracion = datetime.utcnow() + timedelta(seconds=settings.max_carrito_tiempo)
            
            carrito = Carrito(
                usuario_id=usuario_id,
                evento_id=carrito_data.evento_id,
                moneda=carrito_data.moneda,
                fecha_expiracion=fecha_expiracion
            )
            
            self.db.add(carrito)
            await self.db.commit()
            await self.db.refresh(carrito)
            
            logger.info(f"Carrito creado: {carrito.id} para usuario {usuario_id}")
            return carrito
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creando carrito: {e}")
            raise
    
    async def get_carrito(self, carrito_id: int) -> Optional[Carrito]:
        """Obtiene un carrito por ID."""
        try:
            result = await self.db.execute(
                select(Carrito)
                .options(selectinload(Carrito.items).selectinload(CarritoItem.localidad))
                .where(Carrito.id == carrito_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error obteniendo carrito {carrito_id}: {e}")
            return None
    
    async def get_carrito_activo_usuario_evento(self, usuario_id: int, evento_id: int) -> Optional[Carrito]:
        """Obtiene el carrito activo de un usuario para un evento específico."""
        try:
            result = await self.db.execute(
                select(Carrito)
                .where(
                    and_(
                        Carrito.usuario_id == usuario_id,
                        Carrito.evento_id == evento_id,
                        Carrito.estado == EstadoCarrito.ACTIVO,
                        Carrito.activo == True
                    )
                )
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error obteniendo carrito activo: {e}")
            return None
    
    async def add_item_carrito(self, carrito_id: int, item_data: CarritoItemCreate) -> Optional[CarritoItem]:
        """Agrega un item al carrito."""
        try:
            carrito = await self.get_carrito(carrito_id)
            if not carrito:
                raise ValueError("Carrito no encontrado")
            
            if carrito.estado != EstadoCarrito.ACTIVO:
                raise ValueError("Carrito no está activo")
            
            # Verificar disponibilidad de la localidad
            # TODO: Implementar verificación con ms-localidades
            
            # Calcular precios
            precio_total = item_data.precio_unitario * item_data.cantidad
            
            item = CarritoItem(
                carrito_id=carrito_id,
                localidad_id=item_data.localidad_id,
                cantidad=item_data.cantidad,
                precio_unitario=item_data.precio_unitario,
                precio_total=precio_total
            )
            
            self.db.add(item)
            
            # Actualizar totales del carrito
            await self._actualizar_totales_carrito(carrito_id)
            
            await self.db.commit()
            await self.db.refresh(item)
            
            logger.info(f"Item agregado al carrito {carrito_id}: {item.id}")
            return item
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error agregando item al carrito: {e}")
            raise
    
    async def remove_item_carrito(self, carrito_id: int, item_id: int) -> bool:
        """Elimina un item del carrito."""
        try:
            result = await self.db.execute(
                select(CarritoItem).where(
                    and_(
                        CarritoItem.id == item_id,
                        CarritoItem.carrito_id == carrito_id
                    )
                )
            )
            item = result.scalar_one_or_none()
            
            if not item:
                return False
            
            self.db.delete(item)
            
            # Actualizar totales del carrito
            await self._actualizar_totales_carrito(carrito_id)
            
            await self.db.commit()
            
            logger.info(f"Item eliminado del carrito {carrito_id}: {item_id}")
            return True
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error eliminando item del carrito: {e}")
            raise
    
    async def _actualizar_totales_carrito(self, carrito_id: int):
        """Actualiza los totales del carrito."""
        try:
            # Obtener todos los items del carrito
            result = await self.db.execute(
                select(CarritoItem).where(CarritoItem.carrito_id == carrito_id)
            )
            items = result.scalars().all()
            
            # Calcular subtotal
            subtotal = sum(item.precio_total for item in items)
            
            # Aplicar descuentos si existen
            descuento = Decimal('0')
            # TODO: Implementar lógica de descuentos
            
            # Calcular IVA
            iva = subtotal * (settings.iva_porcentaje / 100) if settings.iva_habilitado else Decimal('0')
            
            # Calcular total
            total = subtotal - descuento + iva
            
            # Actualizar carrito
            await self.db.execute(
                select(Carrito).where(Carrito.id == carrito_id)
            )
            carrito = result.scalar_one_or_none()
            
            if carrito:
                carrito.subtotal = subtotal
                carrito.descuento = descuento
                carrito.iva = iva
                carrito.total = total
                carrito.fecha_actualizacion = datetime.utcnow()
            
        except Exception as e:
            logger.error(f"Error actualizando totales del carrito: {e}")
            raise
    
    async def limpiar_carritos_expirados(self) -> int:
        """Limpia carritos expirados."""
        try:
            result = await self.db.execute(
                select(Carrito).where(
                    and_(
                        Carrito.fecha_expiracion < datetime.utcnow(),
                        Carrito.estado == EstadoCarrito.ACTIVO
                    )
                )
            )
            carritos_expirados = result.scalars().all()
            
            for carrito in carritos_expirados:
                carrito.estado = EstadoCarrito.EXPIRADO
            
            await self.db.commit()
            
            logger.info(f"Limpiados {len(carritos_expirados)} carritos expirados")
            return len(carritos_expirados)
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error limpiando carritos expirados: {e}")
            raise
    
    # Métodos de Transacciones
    async def create_transaccion(self, transaccion_data: TransaccionCreate, usuario_id: int) -> Transaccion:
        """Crea una nueva transacción."""
        try:
            carrito = await self.get_carrito(transaccion_data.carrito_id)
            if not carrito:
                raise ValueError("Carrito no encontrado")
            
            if carrito.usuario_id != usuario_id:
                raise ValueError("No tienes acceso a este carrito")
            
            if carrito.estado != EstadoCarrito.ACTIVO:
                raise ValueError("Carrito no está activo")
            
            # Generar número de transacción único
            numero_transaccion = f"TXN-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
            
            transaccion = Transaccion(
                carrito_id=transaccion_data.carrito_id,
                usuario_id=usuario_id,
                evento_id=carrito.evento_id,
                numero_transaccion=numero_transaccion,
                metodo_pago=transaccion_data.metodo_pago,
                subtotal=carrito.subtotal,
                descuento=carrito.descuento,
                iva=carrito.iva,
                total=carrito.total,
                moneda=carrito.moneda
            )
            
            self.db.add(transaccion)
            
            # Cambiar estado del carrito
            carrito.estado = EstadoCarrito.COMPLETADO
            
            await self.db.commit()
            await self.db.refresh(transaccion)
            
            logger.info(f"Transacción creada: {transaccion.id} - {numero_transaccion}")
            return transaccion
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creando transacción: {e}")
            raise
    
    async def get_transaccion(self, transaccion_id: int) -> Optional[Transaccion]:
        """Obtiene una transacción por ID."""
        try:
            result = await self.db.execute(
                select(Transaccion)
                .options(
                    selectinload(Transaccion.pagos),
                    selectinload(Transaccion.tickets)
                )
                .where(Transaccion.id == transaccion_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error obteniendo transacción {transaccion_id}: {e}")
            return None
    
    async def update_transaccion_estado(self, transaccion_id: int, nuevo_estado: EstadoTransaccion, motivo: str = None) -> bool:
        """Actualiza el estado de una transacción."""
        try:
            transaccion = await self.get_transaccion(transaccion_id)
            if not transaccion:
                return False
            
            transaccion.estado = nuevo_estado
            
            if nuevo_estado == EstadoTransaccion.COMPLETADA:
                transaccion.fecha_confirmacion = datetime.utcnow()
            elif nuevo_estado == EstadoTransaccion.CANCELADA:
                transaccion.fecha_cancelacion = datetime.utcnow()
                transaccion.motivo_cancelacion = motivo
            
            await self.db.commit()
            
            logger.info(f"Estado de transacción {transaccion_id} actualizado a {nuevo_estado}")
            return True
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error actualizando estado de transacción: {e}")
            raise
    
    # Métodos de Pagos
    async def create_pago(self, pago_data: PagoCreate) -> Pago:
        """Crea un nuevo registro de pago."""
        try:
            pago = Pago(
                transaccion_id=pago_data.transaccion_id,
                proveedor_pago=pago_data.proveedor_pago,
                id_pago_proveedor=pago_data.id_pago_proveedor,
                monto=pago_data.monto,
                moneda=pago_data.moneda,
                datos_pago=pago_data.datos_pago
            )
            
            self.db.add(pago)
            await self.db.commit()
            await self.db.refresh(pago)
            
            logger.info(f"Pago creado: {pago.id} para transacción {pago_data.transaccion_id}")
            return pago
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creando pago: {e}")
            raise
    
    async def update_pago_estado(self, pago_id: int, nuevo_estado: EstadoPago) -> bool:
        """Actualiza el estado de un pago."""
        try:
            result = await self.db.execute(
                select(Pago).where(Pago.id == pago_id)
            )
            pago = result.scalar_one_or_none()
            
            if not pago:
                return False
            
            pago.estado = nuevo_estado
            
            if nuevo_estado == EstadoPago.CAPTURADO:
                pago.fecha_confirmacion = datetime.utcnow()
            
            await self.db.commit()
            
            logger.info(f"Estado de pago {pago_id} actualizado a {nuevo_estado}")
            return True
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error actualizando estado de pago: {e}")
            raise
    
    # Métodos de Tickets
    async def create_ticket(self, ticket_data: TicketCreate) -> Ticket:
        """Crea un nuevo ticket."""
        try:
            ticket = Ticket(
                transaccion_id=ticket_data.transaccion_id,
                localidad_id=ticket_data.localidad_id,
                codigo_ticket=ticket_data.codigo_ticket,
                precio=ticket_data.precio
            )
            
            self.db.add(ticket)
            await self.db.commit()
            await self.db.refresh(ticket)
            
            logger.info(f"Ticket creado: {ticket.id} - {ticket_data.codigo_ticket}")
            return ticket
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creando ticket: {e}")
            raise
    
    async def generate_tickets_for_transaction(self, transaccion_id: int) -> List[Ticket]:
        """Genera tickets para todos los items de una transacción."""
        try:
            transaccion = await self.get_transaccion(transaccion_id)
            if not transaccion:
                raise ValueError("Transacción no encontrada")
            
            carrito = await self.get_carrito(transaccion.carrito_id)
            if not carrito:
                raise ValueError("Carrito no encontrado")
            
            tickets = []
            
            for item in carrito.items:
                # Generar código único para cada ticket
                codigo_ticket = f"TKT-{transaccion.numero_transaccion}-{item.localidad_id}-{uuid.uuid4().hex[:6].upper()}"
                
                ticket_data = TicketCreate(
                    transaccion_id=transaccion_id,
                    localidad_id=item.localidad_id,
                    codigo_ticket=codigo_ticket,
                    precio=item.precio_total
                )
                
                ticket = await self.create_ticket(ticket_data)
                tickets.append(ticket)
            
            logger.info(f"Generados {len(tickets)} tickets para transacción {transaccion_id}")
            return tickets
            
        except Exception as e:
            logger.error(f"Error generando tickets: {e}")
            raise
    
    # Métodos de Descuentos
    async def get_descuento(self, codigo: str) -> Optional[Descuento]:
        """Obtiene un descuento por código."""
        try:
            result = await self.db.execute(
                select(Descuento).where(
                    and_(
                        Descuento.codigo == codigo,
                        Descuento.activo == True,
                        Descuento.fecha_inicio <= datetime.utcnow(),
                        Descuento.fecha_fin >= datetime.utcnow(),
                        Descuento.uso_actual < Descuento.uso_maximo
                    )
                )
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error obteniendo descuento {codigo}: {e}")
            return None
    
    async def aplicar_descuento(self, carrito_id: int, codigo_descuento: str) -> Tuple[bool, Decimal, str]:
        """Aplica un descuento a un carrito."""
        try:
            descuento = await self.get_descuento(codigo_descuento)
            if not descuento:
                return False, Decimal('0'), "Código de descuento inválido o expirado"
            
            carrito = await self.get_carrito(carrito_id)
            if not carrito:
                return False, Decimal('0'), "Carrito no encontrado"
            
            # Calcular monto del descuento
            if descuento.tipo == "porcentaje":
                monto_descuento = carrito.subtotal * (descuento.valor / 100)
            else:
                monto_descuento = descuento.valor
            
            # Verificar límite máximo
            if monto_descuento > carrito.subtotal * (descuento.porcentaje_maximo / 100):
                monto_descuento = carrito.subtotal * (descuento.porcentaje_maximo / 100)
            
            # Aplicar descuento
            carrito.descuento = monto_descuento
            
            # Recalcular totales
            await self._actualizar_totales_carrito(carrito_id)
            
            # Incrementar uso del descuento
            descuento.uso_actual += 1
            
            await self.db.commit()
            
            logger.info(f"Descuento {codigo_descuento} aplicado al carrito {carrito_id}")
            return True, monto_descuento, "Descuento aplicado correctamente"
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error aplicando descuento: {e}")
            raise
    
    # Métodos de Estadísticas
    async def get_estadisticas_compras(self) -> dict:
        """Obtiene estadísticas generales de compras."""
        try:
            # Total de transacciones
            result = await self.db.execute(select(func.count(Transaccion.id)))
            total_transacciones = result.scalar()
            
            # Transacciones por estado
            result = await self.db.execute(
                select(Transaccion.estado, func.count(Transaccion.id))
                .group_by(Transaccion.estado)
            )
            transacciones_por_estado = dict(result.all())
            
            # Total de ventas
            result = await self.db.execute(
                select(func.sum(Transaccion.total))
                .where(Transaccion.estado == EstadoTransaccion.COMPLETADA)
            )
            total_ventas = result.scalar() or Decimal('0')
            
            # Promedio de ticket
            result = await self.db.execute(
                select(func.avg(Transaccion.total))
                .where(Transaccion.estado == EstadoTransaccion.COMPLETADA)
            )
            promedio_ticket = result.scalar() or Decimal('0')
            
            return {
                "total_transacciones": total_transacciones,
                "transacciones_por_estado": transacciones_por_estado,
                "total_ventas": total_ventas,
                "promedio_ticket": promedio_ticket,
                "fecha_estadisticas": datetime.utcnow()
            }
            
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas: {e}")
            raise
    
    async def get_estadisticas_evento(self, evento_id: int) -> dict:
        """Obtiene estadísticas de compras para un evento específico."""
        try:
            # Total de entradas vendidas
            result = await self.db.execute(
                select(func.count(Ticket.id))
                .join(Transaccion)
                .where(
                    and_(
                        Transaccion.evento_id == evento_id,
                        Transaccion.estado == EstadoTransaccion.COMPLETADA
                    )
                )
            )
            total_entradas = result.scalar()
            
            # Total de ventas
            result = await self.db.execute(
                select(func.sum(Transaccion.total))
                .where(
                    and_(
                        Transaccion.evento_id == evento_id,
                        Transaccion.estado == EstadoTransaccion.COMPLETADA
                    )
                )
            )
            total_ventas = result.scalar() or Decimal('0')
            
            # Promedio de precio
            result = await self.db.execute(
                select(func.avg(Transaccion.total))
                .where(
                    and_(
                        Transaccion.evento_id == evento_id,
                        Transaccion.estado == EstadoTransaccion.COMPLETADA
                    )
                )
            )
            promedio_precio = result.scalar() or Decimal('0')
            
            # Distribución por método de pago
            result = await self.db.execute(
                select(Transaccion.metodo_pago, func.count(Transaccion.id))
                .where(
                    and_(
                        Transaccion.evento_id == evento_id,
                        Transaccion.estado == EstadoTransaccion.COMPLETADA
                    )
                )
                .group_by(Transaccion.metodo_pago)
            )
            metodo_pago_distribucion = dict(result.all())
            
            return {
                "evento_id": evento_id,
                "total_entradas_vendidas": total_entradas,
                "total_ventas": total_ventas,
                "promedio_precio": promedio_precio,
                "metodo_pago_distribucion": metodo_pago_distribucion,
                "fecha_estadisticas": datetime.utcnow()
            }
            
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas del evento: {e}")
            raise
