"""
Servicio principal para la gestión de localidades.
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, and_, or_, func
from sqlalchemy.orm import selectinload, joinedload
from datetime import datetime, timedelta
import logging
from decimal import Decimal

from ..models import (
    Venue, Sala, Seccion, Fila, Asiento, Localidad, Reserva,
    ConfiguracionLocalidad, HistorialLocalidad, EstadoLocalidad
)
from ..schemas import (
    VenueCreate, VenueUpdate, SalaCreate, SalaUpdate,
    SeccionCreate, SeccionUpdate, FilaCreate, FilaUpdate,
    AsientoCreate, AsientoUpdate, LocalidadCreate, LocalidadUpdate,
    ReservaCreate, ConfiguracionLocalidadCreate, ConfiguracionLocalidadUpdate
)
from ..config import settings

logger = logging.getLogger(__name__)


class LocalidadService:
    """Servicio para la gestión de localidades."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # Métodos para Venues
    async def create_venue(self, venue_data: VenueCreate) -> Venue:
        """Crea un nuevo venue."""
        try:
            venue = Venue(**venue_data.dict())
            self.db.add(venue)
            await self.db.commit()
            await self.db.refresh(venue)
            
            logger.info(f"Venue creado: {venue.id}")
            return venue
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creando venue: {e}")
            raise
    
    async def get_venue(self, venue_id: int) -> Optional[Venue]:
        """Obtiene un venue por ID."""
        try:
            result = await self.db.execute(
                select(Venue).where(Venue.id == venue_id)
            )
            return result.scalar_one_or_none()
            
        except Exception as e:
            logger.error(f"Error obteniendo venue {venue_id}: {e}")
            raise
    
    async def list_venues(
        self,
        skip: int = 0,
        limit: int = 100,
        ciudad: Optional[str] = None,
        provincia: Optional[str] = None,
        activo: Optional[bool] = None
    ) -> List[Venue]:
        """Lista venues con filtros."""
        try:
            query = select(Venue)
            
            if ciudad:
                query = query.where(Venue.ciudad.ilike(f"%{ciudad}%"))
            if provincia:
                query = query.where(Venue.provincia.ilike(f"%{provincia}%"))
            if activo is not None:
                query = query.where(Venue.activo == activo)
            
            query = query.offset(skip).limit(limit)
            result = await self.db.execute(query)
            
            return result.scalars().all()
            
        except Exception as e:
            logger.error(f"Error listando venues: {e}")
            raise
    
    async def update_venue(self, venue_id: int, venue_data: VenueUpdate) -> Optional[Venue]:
        """Actualiza un venue."""
        try:
            update_data = {k: v for k, v in venue_data.dict().items() if v is not None}
            if update_data:
                update_data["updated_at"] = datetime.utcnow()
                
                result = await self.db.execute(
                    update(Venue)
                    .where(Venue.id == venue_id)
                    .values(**update_data)
                )
                
                if result.rowcount > 0:
                    await self.db.commit()
                    return await self.get_venue(venue_id)
            
            return None
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error actualizando venue {venue_id}: {e}")
            raise
    
    async def delete_venue(self, venue_id: int) -> bool:
        """Elimina un venue (soft delete)."""
        try:
            result = await self.db.execute(
                update(Venue)
                .where(Venue.id == venue_id)
                .values(activo=False, updated_at=datetime.utcnow())
            )
            
            if result.rowcount > 0:
                await self.db.commit()
                logger.info(f"Venue eliminado: {venue_id}")
                return True
            
            return False
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error eliminando venue {venue_id}: {e}")
            raise
    
    # Métodos para Salas
    async def create_sala(self, sala_data: SalaCreate) -> Sala:
        """Crea una nueva sala."""
        try:
            sala = Sala(**sala_data.dict())
            self.db.add(sala)
            await self.db.commit()
            await self.db.refresh(sala)
            
            logger.info(f"Sala creada: {sala.id}")
            return sala
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creando sala: {e}")
            raise
    
    async def get_sala(self, sala_id: int) -> Optional[Sala]:
        """Obtiene una sala por ID."""
        try:
            result = await self.db.execute(
                select(Sala)
                .options(selectinload(Sala.venue))
                .where(Sala.id == sala_id)
            )
            return result.scalar_one_or_none()
            
        except Exception as e:
            logger.error(f"Error obteniendo sala {sala_id}: {e}")
            raise
    
    async def list_salas_by_venue(
        self,
        venue_id: int,
        skip: int = 0,
        limit: int = 100,
        activo: Optional[bool] = None
    ) -> List[Sala]:
        """Lista salas de un venue específico."""
        try:
            query = select(Sala).where(Sala.venue_id == venue_id)
            
            if activo is not None:
                query = query.where(Sala.activo == activo)
            
            query = query.offset(skip).limit(limit)
            result = await self.db.execute(query)
            
            return result.scalars().all()
            
        except Exception as e:
            logger.error(f"Error listando salas del venue {venue_id}: {e}")
            raise
    
    # Métodos para Secciones
    async def create_seccion(self, seccion_data: SeccionCreate) -> Seccion:
        """Crea una nueva sección."""
        try:
            seccion = Seccion(**seccion_data.dict())
            self.db.add(seccion)
            await self.db.commit()
            await self.db.refresh(seccion)
            
            logger.info(f"Sección creada: {seccion.id}")
            return seccion
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creando sección: {e}")
            raise
    
    async def get_seccion(self, seccion_id: int) -> Optional[Seccion]:
        """Obtiene una sección por ID."""
        try:
            result = await self.db.execute(
                select(Seccion)
                .options(selectinload(Seccion.sala))
                .where(Seccion.id == seccion_id)
            )
            return result.scalar_one_or_none()
            
        except Exception as e:
            logger.error(f"Error obteniendo sección {seccion_id}: {e}")
            raise
    
    # Métodos para Filas
    async def create_fila(self, fila_data: FilaCreate) -> Fila:
        """Crea una nueva fila."""
        try:
            fila = Fila(**fila_data.dict())
            self.db.add(fila)
            await self.db.commit()
            await self.db.refresh(fila)
            
            logger.info(f"Fila creada: {fila.id}")
            return fila
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creando fila: {e}")
            raise
    
    async def get_fila(self, fila_id: int) -> Optional[Fila]:
        """Obtiene una fila por ID."""
        try:
            result = await self.db.execute(
                select(Fila)
                .options(selectinload(Fila.seccion))
                .where(Fila.id == fila_id)
            )
            return result.scalar_one_or_none()
            
        except Exception as e:
            logger.error(f"Error obteniendo fila {fila_id}: {e}")
            raise
    
    # Métodos para Asientos
    async def create_asiento(self, asiento_data: AsientoCreate) -> Asiento:
        """Crea un nuevo asiento."""
        try:
            asiento = Asiento(**asiento_data.dict())
            self.db.add(asiento)
            await self.db.commit()
            await self.db.refresh(asiento)
            
            logger.info(f"Asiento creado: {asiento.id}")
            return asiento
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creando asiento: {e}")
            raise
    
    async def get_asiento(self, asiento_id: int) -> Optional[Asiento]:
        """Obtiene un asiento por ID."""
        try:
            result = await self.db.execute(
                select(Asiento)
                .options(selectinload(Asiento.fila))
                .where(Asiento.id == asiento_id)
            )
            return result.scalar_one_or_none()
            
        except Exception as e:
            logger.error(f"Error obteniendo asiento {asiento_id}: {e}")
            raise
    
    # Métodos para Localidades
    async def create_localidad(self, localidad_data: LocalidadCreate) -> Localidad:
        """Crea una nueva localidad."""
        try:
            localidad = Localidad(**localidad_data.dict())
            self.db.add(localidad)
            await self.db.commit()
            await self.db.refresh(localidad)
            
            logger.info(f"Localidad creada: {localidad.id}")
            return localidad
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creando localidad: {e}")
            raise
    
    async def get_localidad(self, localidad_id: int) -> Optional[Localidad]:
        """Obtiene una localidad por ID."""
        try:
            result = await self.db.execute(
                select(Localidad)
                .options(selectinload(Localidad.asiento))
                .where(Localidad.id == localidad_id)
            )
            return result.scalar_one_or_none()
            
        except Exception as e:
            logger.error(f"Error obteniendo localidad {localidad_id}: {e}")
            raise
    
    async def list_localidades_by_evento(
        self,
        evento_id: int,
        skip: int = 0,
        limit: int = 100,
        estado: Optional[EstadoLocalidad] = None
    ) -> List[Localidad]:
        """Lista localidades de un evento específico."""
        try:
            query = select(Localidad).where(Localidad.evento_id == evento_id)
            
            if estado:
                query = query.where(Localidad.estado == estado)
            
            query = query.offset(skip).limit(limit)
            result = await self.db.execute(query)
            
            return result.scalars().all()
            
        except Exception as e:
            logger.error(f"Error listando localidades del evento {evento_id}: {e}")
            raise
    
    async def update_localidad_estado(
        self,
        localidad_id: int,
        nuevo_estado: EstadoLocalidad,
        usuario_id: Optional[int] = None,
        motivo: Optional[str] = None
    ) -> Optional[Localidad]:
        """Actualiza el estado de una localidad y registra el cambio."""
        try:
            # Obtener estado anterior
            localidad = await self.get_localidad(localidad_id)
            if not localidad:
                return None
            
            estado_anterior = localidad.estado
            
            # Actualizar estado
            result = await self.db.execute(
                update(Localidad)
                .where(Localidad.id == localidad_id)
                .values(
                    estado=nuevo_estado,
                    updated_at=datetime.utcnow()
                )
            )
            
            if result.rowcount > 0:
                # Registrar en historial
                historial = HistorialLocalidad(
                    localidad_id=localidad_id,
                    estado_anterior=estado_anterior,
                    estado_nuevo=nuevo_estado,
                    usuario_id=usuario_id,
                    motivo=motivo
                )
                
                self.db.add(historial)
                await self.db.commit()
                
                # Obtener localidad actualizada
                await self.db.refresh(localidad)
                
                logger.info(f"Estado de localidad {localidad_id} actualizado: {estado_anterior} -> {nuevo_estado}")
                return localidad
            
            return None
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error actualizando estado de localidad {localidad_id}: {e}")
            raise
    
    # Métodos para Reservas
    async def create_reserva(
        self,
        reserva_data: ReservaCreate,
        tiempo_expiracion: Optional[int] = None
    ) -> Optional[Reserva]:
        """Crea una nueva reserva temporal."""
        try:
            # Verificar que la localidad esté disponible
            localidad = await self.get_localidad(reserva_data.localidad_id)
            if not localidad or localidad.estado != EstadoLocalidad.DISPONIBLE:
                raise ValueError("Localidad no disponible")
            
            # Calcular fecha de expiración
            if tiempo_expiracion is None:
                tiempo_expiracion = settings.max_reserva_tiempo
            
            fecha_expiracion = datetime.utcnow() + timedelta(seconds=tiempo_expiracion)
            
            # Crear reserva
            reserva = Reserva(
                localidad_id=reserva_data.localidad_id,
                usuario_id=reserva_data.usuario_id,
                fecha_expiracion=fecha_expiracion
            )
            
            self.db.add(reserva)
            
            # Actualizar estado de la localidad
            await self.update_localidad_estado(
                reserva_data.localidad_id,
                EstadoLocalidad.RESERVADA,
                reserva_data.usuario_id,
                "Reserva temporal creada"
            )
            
            await self.db.commit()
            await self.db.refresh(reserva)
            
            logger.info(f"Reserva creada: {reserva.id}")
            return reserva
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creando reserva: {e}")
            raise
    
    async def cancelar_reserva(self, reserva_id: int) -> bool:
        """Cancela una reserva y libera la localidad."""
        try:
            # Obtener reserva
            result = await self.db.execute(
                select(Reserva).where(Reserva.id == reserva_id)
            )
            reserva = result.scalar_one_or_none()
            
            if not reserva:
                return False
            
            # Liberar localidad
            await self.update_localidad_estado(
                reserva.localidad_id,
                EstadoLocalidad.DISPONIBLE,
                reserva.usuario_id,
                "Reserva cancelada"
            )
            
            # Eliminar reserva
            await self.db.execute(
                delete(Reserva).where(Reserva.id == reserva_id)
            )
            
            await self.db.commit()
            
            logger.info(f"Reserva cancelada: {reserva_id}")
            return True
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error cancelando reserva {reserva_id}: {e}")
            raise
    
    async def limpiar_reservas_expiradas(self) -> int:
        """Limpia reservas expiradas y libera localidades."""
        try:
            # Obtener reservas expiradas
            ahora = datetime.utcnow()
            result = await self.db.execute(
                select(Reserva).where(Reserva.fecha_expiracion < ahora)
            )
            reservas_expiradas = result.scalars().all()
            
            localidades_liberadas = 0
            
            for reserva in reservas_expiradas:
                # Liberar localidad
                await self.update_localidad_estado(
                    reserva.localidad_id,
                    EstadoLocalidad.DISPONIBLE,
                    reserva.usuario_id,
                    "Reserva expirada"
                )
                
                # Eliminar reserva
                await self.db.execute(
                    delete(Reserva).where(Reserva.id == reserva.id)
                )
                
                localidades_liberadas += 1
            
            await self.db.commit()
            
            if localidades_liberadas > 0:
                logger.info(f"Limpiadas {localidades_liberadas} reservas expiradas")
            
            return localidades_liberadas
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error limpiando reservas expiradas: {e}")
            raise
    
    # Métodos para Configuraciones
    async def create_configuracion(
        self,
        config_data: ConfiguracionLocalidadCreate
    ) -> ConfiguracionLocalidad:
        """Crea una nueva configuración de localidades."""
        try:
            config = ConfiguracionLocalidad(**config_data.dict())
            self.db.add(config)
            await self.db.commit()
            await self.db.refresh(config)
            
            logger.info(f"Configuración creada: {config.id}")
            return config
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creando configuración: {e}")
            raise
    
    # Métodos de consulta especializados
    async def get_mapa_asientos_evento(self, evento_id: int) -> Dict[str, Any]:
        """Obtiene el mapa completo de asientos para un evento."""
        try:
            # Obtener localidades del evento
            localidades = await self.list_localidades_by_evento(evento_id, limit=10000)
            
            if not localidades:
                return {"evento_id": evento_id, "localidades": []}
            
            # Obtener asientos únicos
            asiento_ids = list(set(l.loc.asiento_id for l in localidades))
            
            # Obtener información completa de asientos
            result = await self.db.execute(
                select(Asiento)
                .options(
                    selectinload(Asiento.fila).selectinload(Fila.seccion)
                    .selectinload(Seccion.sala).selectinload(Sala.venue)
                )
                .where(Asiento.id.in_(asiento_ids))
            )
            
            asientos = result.scalars().all()
            
            # Organizar datos
            mapa = {
                "evento_id": evento_id,
                "venues": {},
                "salas": {},
                "secciones": {},
                "filas": {},
                "asientos": {},
                "localidades": {}
            }
            
            for asiento in asientos:
                # Venue
                if asiento.fila.seccion.sala.venue.id not in mapa["venues"]:
                    mapa["venues"][asiento.fila.seccion.sala.venue.id] = asiento.fila.seccion.sala.venue
                
                # Sala
                if asiento.fila.seccion.sala.id not in mapa["salas"]:
                    mapa["salas"][asiento.fila.seccion.sala.id] = asiento.fila.seccion.sala
                
                # Sección
                if asiento.fila.seccion.id not in mapa["secciones"]:
                    mapa["secciones"][asiento.fila.seccion.id] = asiento.fila.seccion
                
                # Fila
                if asiento.fila.id not in mapa["filas"]:
                    mapa["filas"][asiento.fila.id] = asiento.fila
                
                # Asiento
                mapa["asientos"][asiento.id] = asiento
            
            # Agregar localidades
            for localidad in localidades:
                mapa["localidades"][localidad.id] = localidad
            
            return mapa
            
        except Exception as e:
            logger.error(f"Error obteniendo mapa de asientos del evento {evento_id}: {e}")
            raise
    
    async def get_estadisticas_evento(self, evento_id: int) -> Dict[str, Any]:
        """Obtiene estadísticas de localidades para un evento."""
        try:
            # Contar por estado
            result = await self.db.execute(
                select(
                    Localidad.estado,
                    func.count(Localidad.id).label("count")
                )
                .where(Localidad.evento_id == evento_id)
                .group_by(Localidad.estado)
            )
            
            conteos = {row.estado: row.count for row in result}
            
            # Calcular totales
            total = sum(conteos.values())
            disponibles = conteos.get(EstadoLocalidad.DISPONIBLE, 0)
            reservadas = conteos.get(EstadoLocalidad.RESERVADA, 0)
            vendidas = conteos.get(EstadoLocalidad.VENDIDA, 0)
            bloqueadas = conteos.get(EstadoLocalidad.BLOQUEADA, 0)
            mantenimiento = conteos.get(EstadoLocalidad.MANTENIMIENTO, 0)
            
            # Calcular porcentaje de ocupación
            ocupadas = total - disponibles
            porcentaje_ocupacion = (ocupadas / total * 100) if total > 0 else 0
            
            # Obtener precios
            result = await self.db.execute(
                select(
                    func.avg(Localidad.precio).label("promedio"),
                    func.min(Localidad.precio).label("minimo"),
                    func.max(Localidad.precio).label("maximo")
                )
                .where(Localidad.evento_id == evento_id)
            )
            
            precios = result.one()
            
            return {
                "evento_id": evento_id,
                "total_localidades": total,
                "disponibles": disponibles,
                "reservadas": reservadas,
                "vendidas": vendidas,
                "bloqueadas": bloqueadas,
                "mantenimiento": mantenimiento,
                "porcentaje_ocupacion": round(porcentaje_ocupacion, 2),
                "precio_promedio": float(precios.promedio) if precios.promedio else 0,
                "precio_minimo": float(precios.minimo) if precios.minimo else 0,
                "precio_maximo": float(precios.maximo) if precios.maximo else 0
            }
            
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas del evento {evento_id}: {e}")
            raise
