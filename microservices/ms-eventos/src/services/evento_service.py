"""
Servicio de gestión de eventos.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy import and_, or_, func, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload, joinedload

from ..models import (
    Evento, CategoriaEvento, SubcategoriaEvento, TipoEvento, Organizador,
    ImagenEvento, DocumentoEvento, LocalidadEvento, SesionEvento,
    PromocionEvento, EventoFavorito, EventoVista, EventoCompartido
)
from ..schemas import (
    EventoCreate, EventoUpdate, EventoFiltros, EventoBusquedaResponse,
    CategoriaCreate, CategoriaUpdate, SubcategoriaCreate, SubcategoriaUpdate,
    TipoEventoCreate, TipoEventoUpdate, OrganizadorCreate, OrganizadorUpdate
)

logger = logging.getLogger(__name__)


class EventoService:
    """Servicio para la gestión de eventos."""

    def __init__(self, db: AsyncSession):
        self.db = db

    # =====================================================
    # OPERACIONES CRUD DE EVENTOS
    # =====================================================

    async def create_evento(self, evento_data: EventoCreate, usuario_id: int) -> Evento:
        """
        Crea un nuevo evento.

        Args:
            evento_data: Datos del evento a crear
            usuario_id: ID del usuario que crea el evento

        Returns:
            Evento: Evento creado

        Raises:
            ValueError: Si hay errores de validación
        """
        try:
            # Verificar que el usuario sea organizador
            organizador = await self._get_organizador_by_usuario(usuario_id)
            if not organizador:
                raise ValueError("El usuario debe ser un organizador para crear eventos")

            # Verificar límite de eventos por organizador
            total_eventos = await self._count_eventos_by_organizador(organizador.id)
            if total_eventos >= 100:  # Límite configurable
                raise ValueError("Se ha alcanzado el límite máximo de eventos por organizador")

            # Generar slug único
            slug = await self._generate_unique_slug(evento_data.titulo)

            # Crear evento
            db_evento = Evento(
                **evento_data.dict(),
                organizador_id=organizador.id,
                slug=slug,
                capacidad_disponible=evento_data.capacidad_maxima
            )

            self.db.add(db_evento)
            await self.db.commit()
            await self.db.refresh(db_evento)

            logger.info(f"Evento creado exitosamente: {db_evento.id}")
            return db_evento

        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creando evento: {e}")
            raise

    async def get_evento_by_id(self, evento_id: int) -> Optional[Evento]:
        """
        Obtiene un evento por su ID.

        Args:
            evento_id: ID del evento

        Returns:
            Evento: Evento encontrado o None
        """
        try:
            query = (
                select(Evento)
                .options(
                    selectinload(Evento.categoria),
                    selectinload(Evento.subcategoria),
                    selectinload(Evento.tipo_evento),
                    selectinload(Evento.organizador),
                    selectinload(Evento.imagenes),
                    selectinload(Evento.localidades),
                    selectinload(Evento.sesiones)
                )
                .where(Evento.id == evento_id)
            )
            
            result = await self.db.execute(query)
            return result.scalar_one_or_none()

        except Exception as e:
            logger.error(f"Error obteniendo evento por ID: {e}")
            return None

    async def get_evento_by_slug(self, slug: str) -> Optional[Evento]:
        """
        Obtiene un evento por su slug.

        Args:
            slug: Slug del evento

        Returns:
            Evento: Evento encontrado o None
        """
        try:
            query = (
                select(Evento)
                .options(
                    selectinload(Evento.categoria),
                    selectinload(Evento.subcategoria),
                    selectinload(Evento.tipo_evento),
                    selectinload(Evento.organizador),
                    selectinload(Evento.imagenes),
                    selectinload(Evento.localidades),
                    selectinload(Evento.sesiones)
                )
                .where(Evento.slug == slug)
            )
            
            result = await self.db.execute(query)
            return result.scalar_one_or_none()

        except Exception as e:
            logger.error(f"Error obteniendo evento por slug: {e}")
            return None

    async def update_evento(
        self, evento_id: int, evento_data: EventoUpdate, usuario_id: int
    ) -> Optional[Evento]:
        """
        Actualiza un evento.

        Args:
            evento_id: ID del evento a actualizar
            evento_data: Datos a actualizar
            usuario_id: ID del usuario que actualiza

        Returns:
            Evento: Evento actualizado o None

        Raises:
            ValueError: Si no tiene permisos o hay errores de validación
        """
        try:
            # Verificar permisos
            evento = await self._get_evento_with_permissions(evento_id, usuario_id)
            if not evento:
                raise ValueError("No tiene permisos para actualizar este evento")

            # Actualizar campos
            update_data = evento_data.dict(exclude_unset=True)
            for field, value in update_data.items():
                setattr(evento, field, value)

            # Actualizar timestamp
            evento.updated_at = datetime.utcnow()

            await self.db.commit()
            await self.db.refresh(evento)

            logger.info(f"Evento actualizado exitosamente: {evento_id}")
            return evento

        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error actualizando evento: {e}")
            raise

    async def delete_evento(self, evento_id: int, usuario_id: int) -> bool:
        """
        Elimina un evento (soft delete).

        Args:
            evento_id: ID del evento a eliminar
            usuario_id: ID del usuario que elimina

        Returns:
            bool: True si se eliminó exitosamente

        Raises:
            ValueError: Si no tiene permisos
        """
        try:
            # Verificar permisos
            evento = await self._get_evento_with_permissions(evento_id, usuario_id)
            if not evento:
                raise ValueError("No tiene permisos para eliminar este evento")

            # Soft delete - cambiar estado a CANCELADO
            evento.estado = "CANCELADO"
            evento.updated_at = datetime.utcnow()

            await self.db.commit()

            logger.info(f"Evento eliminado exitosamente: {evento_id}")
            return True

        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error eliminando evento: {e}")
            raise

    # =====================================================
    # BÚSQUEDA Y FILTRADO
    # =====================================================

    async def search_eventos(self, filtros: EventoFiltros) -> EventoBusquedaResponse:
        """
        Busca eventos con filtros y paginación.

        Args:
            filtros: Filtros de búsqueda

        Returns:
            EventoBusquedaResponse: Resultados de la búsqueda
        """
        try:
            # Construir query base
            query = (
                select(Evento)
                .options(
                    selectinload(Evento.categoria),
                    selectinload(Evento.subcategoria),
                    selectinload(Evento.organizador)
                )
                .where(Evento.estado == "PUBLICADO")
                .where(Evento.aprobado == True)
            )

            # Aplicar filtros
            query = await self._apply_search_filters(query, filtros)

            # Contar total de resultados
            count_query = select(func.count()).select_from(query.subquery())
            total_result = await self.db.execute(count_query)
            total = total_result.scalar()

            # Aplicar ordenamiento
            if filtros.ordenar_por == "fecha_inicio":
                order_field = Evento.fecha_inicio
            elif filtros.ordenar_por == "precio_minimo":
                order_field = Evento.precio_minimo
            elif filtros.ordenar_por == "vistas_totales":
                order_field = Evento.vistas_totales
            elif filtros.ordenar_por == "me_gusta":
                order_field = Evento.me_gusta
            else:
                order_field = Evento.created_at

            if filtros.orden == "desc":
                query = query.order_by(desc(order_field))
            else:
                query = query.order_by(asc(order_field))

            # Aplicar paginación
            offset = (filtros.pagina - 1) * filtros.por_pagina
            query = query.offset(offset).limit(filtros.por_pagina)

            # Ejecutar query
            result = await self.db.execute(query)
            eventos = result.scalars().all()

            # Calcular total de páginas
            total_paginas = (total + filtros.por_pagina - 1) // filtros.por_pagina

            return EventoBusquedaResponse(
                eventos=eventos,
                total=total,
                pagina=filtros.pagina,
                por_pagina=filtros.por_pagina,
                total_paginas=total_paginas,
                filtros_aplicados=filtros
            )

        except Exception as e:
            logger.error(f"Error en búsqueda de eventos: {e}")
            raise

    async def get_eventos_destacados(self, limit: int = 10) -> List[Evento]:
        """
        Obtiene eventos destacados.

        Args:
            limit: Límite de eventos a retornar

        Returns:
            List[Evento]: Lista de eventos destacados
        """
        try:
            query = (
                select(Evento)
                .options(
                    selectinload(Evento.categoria),
                    selectinload(Evento.organizador)
                )
                .where(Evento.destacado == True)
                .where(Evento.estado == "PUBLICADO")
                .where(Evento.aprobado == True)
                .where(Evento.fecha_inicio > datetime.utcnow())
                .order_by(desc(Evento.vistas_totales))
                .limit(limit)
            )

            result = await self.db.execute(query)
            return result.scalars().all()

        except Exception as e:
            logger.error(f"Error obteniendo eventos destacados: {e}")
            return []

    async def get_eventos_proximos(self, limit: int = 10) -> List[Evento]:
        """
        Obtiene eventos próximos a realizarse.

        Args:
            limit: Límite de eventos a retornar

        Returns:
            List[Evento]: Lista de eventos próximos
        """
        try:
            query = (
                select(Evento)
                .options(
                    selectinload(Evento.categoria),
                    selectinload(Evento.organizador)
                )
                .where(Evento.estado == "PUBLICADO")
                .where(Evento.aprobado == True)
                .where(Evento.fecha_inicio > datetime.utcnow())
                .order_by(asc(Evento.fecha_inicio))
                .limit(limit)
            )

            result = await self.db.execute(query)
            return result.scalars().all()

        except Exception as e:
            logger.error(f"Error obteniendo eventos próximos: {e}")
            return []

    # =====================================================
    # GESTIÓN DE CATEGORÍAS
    # =====================================================

    async def create_categoria(self, categoria_data: CategoriaCreate) -> CategoriaEvento:
        """Crea una nueva categoría."""
        try:
            db_categoria = CategoriaEvento(**categoria_data.dict())
            self.db.add(db_categoria)
            await self.db.commit()
            await self.db.refresh(db_categoria)
            return db_categoria
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creando categoría: {e}")
            raise

    async def get_categorias(self, activas_only: bool = True) -> List[CategoriaEvento]:
        """Obtiene todas las categorías."""
        try:
            query = select(CategoriaEvento)
            if activas_only:
                query = query.where(CategoriaEvento.activo == True)
            query = query.order_by(CategoriaEvento.orden, CategoriaEvento.nombre)
            
            result = await self.db.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error obteniendo categorías: {e}")
            return []

    # =====================================================
    # GESTIÓN DE ORGANIZADORES
    # =====================================================

    async def create_organizador(
        self, organizador_data: OrganizadorCreate
    ) -> Organizador:
        """Crea un nuevo organizador."""
        try:
            db_organizador = Organizador(**organizador_data.dict())
            self.db.add(db_organizador)
            await self.db.commit()
            await self.db.refresh(db_organizador)
            return db_organizador
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error creando organizador: {e}")
            raise

    async def get_organizador_by_usuario(self, usuario_id: int) -> Optional[Organizador]:
        """Obtiene un organizador por ID de usuario."""
        try:
            query = select(Organizador).where(Organizador.usuario_id == usuario_id)
            result = await self.db.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error obteniendo organizador: {e}")
            return None

    # =====================================================
    # ESTADÍSTICAS Y MÉTRICAS
    # =====================================================

    async def incrementar_vista(self, evento_id: int, usuario_id: Optional[int] = None):
        """Incrementa el contador de vistas de un evento."""
        try:
            evento = await self.get_evento_by_id(evento_id)
            if evento:
                evento.vistas_totales += 1
                await self.db.commit()

                # Registrar vista
                vista = EventoVista(
                    evento_id=evento_id,
                    usuario_id=usuario_id
                )
                self.db.add(vista)
                await self.db.commit()

        except Exception as e:
            logger.error(f"Error incrementando vista: {e}")

    async def toggle_me_gusta(self, evento_id: int, usuario_id: int) -> bool:
        """Alterna el estado de 'me gusta' de un evento."""
        try:
            # Verificar si ya existe
            existing = await self.db.execute(
                select(EventoFavorito).where(
                    and_(
                        EventoFavorito.evento_id == evento_id,
                        EventoFavorito.usuario_id == usuario_id
                    )
                )
            )
            existing = existing.scalar_one_or_none()

            if existing:
                # Remover de favoritos
                await self.db.delete(existing)
                evento = await self.get_evento_by_id(evento_id)
                if evento:
                    evento.me_gusta = max(0, evento.me_gusta - 1)
                await self.db.commit()
                return False
            else:
                # Agregar a favoritos
                favorito = EventoFavorito(
                    evento_id=evento_id,
                    usuario_id=usuario_id
                )
                self.db.add(favorito)
                evento = await self.get_evento_by_id(evento_id)
                if evento:
                    evento.me_gusta += 1
                await self.db.commit()
                return True

        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error alternando me gusta: {e}")
            raise

    # =====================================================
    # MÉTODOS PRIVADOS
    # =====================================================

    async def _apply_search_filters(self, query, filtros: EventoFiltros):
        """Aplica filtros de búsqueda a la query."""
        if filtros.q:
            search_term = f"%{filtros.q}%"
            query = query.where(
                or_(
                    Evento.titulo.ilike(search_term),
                    Evento.descripcion.ilike(search_term),
                    Evento.lugar_nombre.ilike(search_term),
                    Evento.lugar_ciudad.ilike(search_term)
                )
            )

        if filtros.categoria_id:
            query = query.where(Evento.categoria_id == filtros.categoria_id)

        if filtros.subcategoria_id:
            query = query.where(Evento.subcategoria_id == filtros.subcategoria_id)

        if filtros.tipo_evento_id:
            query = query.where(Evento.tipo_evento_id == filtros.tipo_evento_id)

        if filtros.organizador_id:
            query = query.where(Evento.organizador_id == filtros.organizador_id)

        if filtros.fecha_desde:
            query = query.where(Evento.fecha_inicio >= filtros.fecha_desde)

        if filtros.fecha_hasta:
            query = query.where(Evento.fecha_inicio <= filtros.fecha_hasta)

        if filtros.precio_min is not None:
            query = query.where(Evento.precio_minimo >= filtros.precio_min)

        if filtros.precio_max is not None:
            query = query.where(Evento.precio_maximo <= filtros.precio_max)

        if filtros.ciudad:
            query = query.where(Evento.lugar_ciudad.ilike(f"%{filtros.ciudad}%"))

        if filtros.pais:
            query = query.where(Evento.lugar_pais.ilike(f"%{filtros.pais}%"))

        if filtros.destacado is not None:
            query = query.where(Evento.destacado == filtros.destacado)

        if filtros.tags:
            for tag in filtros.tags:
                query = query.where(Evento.tags.contains([tag]))

        if filtros.idioma:
            query = query.where(Evento.idioma_principal == filtros.idioma)

        return query

    async def _generate_unique_slug(self, titulo: str) -> str:
        """Genera un slug único basado en el título."""
        import re
        import unicodedata

        # Normalizar y limpiar título
        titulo = unicodedata.normalize('NFD', titulo)
        titulo = re.sub(r'[^\w\s-]', '', titulo)
        titulo = re.sub(r'[-\s]+', '-', titulo).strip('-').lower()

        # Verificar si ya existe
        counter = 1
        slug = titulo
        while await self._slug_exists(slug):
            slug = f"{titulo}-{counter}"
            counter += 1

        return slug

    async def _slug_exists(self, slug: str) -> bool:
        """Verifica si un slug ya existe."""
        try:
            result = await self.db.execute(
                select(Evento.id).where(Evento.slug == slug)
            )
            return result.scalar_one_or_none() is not None
        except Exception:
            return False

    async def _get_evento_with_permissions(
        self, evento_id: int, usuario_id: int
    ) -> Optional[Evento]:
        """Obtiene un evento verificando permisos del usuario."""
        try:
            evento = await self.get_evento_by_id(evento_id)
            if not evento:
                return None

            # Verificar si es el organizador
            if evento.organizador.usuario_id == usuario_id:
                return evento

            # Verificar permisos de organizador
            permiso = await self.db.execute(
                select(PermisoOrganizador).where(
                    and_(
                        PermisoOrganizador.organizador_id == evento.organizador_id,
                        PermisoOrganizador.usuario_id == usuario_id,
                        PermisoOrganizador.activo == True
                    )
                )
            )
            permiso = permiso.scalar_one_or_none()

            if permiso and permiso.tipo_permiso in ["ADMIN", "EDITOR"]:
                return evento

            return None

        except Exception as e:
            logger.error(f"Error verificando permisos: {e}")
            return None

    async def _count_eventos_by_organizador(self, organizador_id: int) -> int:
        """Cuenta eventos de un organizador."""
        try:
            result = await self.db.execute(
                select(func.count(Evento.id)).where(Evento.organizador_id == organizador_id)
            )
            return result.scalar()
        except Exception:
            return 0
