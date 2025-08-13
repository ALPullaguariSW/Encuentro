"""
Configuración y gestión de base de datos para el microservicio de eventos.
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import (
    AsyncSession, AsyncEngine, create_async_engine, async_sessionmaker
)
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from .config import settings

# Configurar logging
logger = logging.getLogger(__name__)

# Variables globales para las conexiones
async_engine: Optional[AsyncEngine] = None
AsyncSessionLocal: Optional[async_sessionmaker[AsyncSession]] = None
sync_engine = None
SessionLocal = None


def get_database_url() -> str:
    """Obtiene la URL de la base de datos."""
    return settings.database_url


def get_async_database_url() -> str:
    """Obtiene la URL asíncrona de la base de datos."""
    db_url = get_database_url()
    if db_url.startswith("postgresql://"):
        return db_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return db_url


def create_sync_engine():
    """Crea el motor síncrono de SQLAlchemy."""
    global sync_engine, SessionLocal
    
    if sync_engine is None:
        sync_engine = create_engine(
            get_database_url(),
            poolclass=NullPool,
            echo=settings.debug,
            pool_pre_ping=True,
            pool_recycle=3600,
        )
        
        SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=sync_engine
        )
    
    return sync_engine


def create_async_engine():
    """Crea el motor asíncrono de SQLAlchemy."""
    global async_engine, AsyncSessionLocal
    
    if async_engine is None:
        async_engine = create_async_engine(
            get_async_database_url(),
            pool_size=settings.database_pool_size,
            max_overflow=settings.database_max_overflow,
            pool_pre_ping=True,
            pool_recycle=3600,
        )
        
        AsyncSessionLocal = async_sessionmaker(
            async_engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )
    
    return async_engine


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency para obtener sesión de base de datos.

    Yields:
        AsyncSession: Sesión de base de datos asíncrona
    """
    if AsyncSessionLocal is None:
        create_async_engine()
    
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def get_sync_db():
    """Obtiene una sesión síncrona de base de datos."""
    if SessionLocal is None:
        create_sync_engine()
    
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


async def check_database_connection() -> dict:
    """
    Verifica la conexión a la base de datos.

    Returns:
        dict: Estado de la conexión
    """
    try:
        if async_engine is None:
            create_async_engine()
        
        async with async_engine.begin() as conn:
            result = await conn.execute(text("SELECT 1"))
            await result.fetchone()
        
        return {
            "status": "connected",
            "message": "Conexión exitosa a la base de datos",
            "timestamp": asyncio.get_event_loop().time()
        }
    except Exception as e:
        logger.error(f"Error de conexión a la base de datos: {e}")
        return {
            "status": "error",
            "message": f"Error de conexión: {str(e)}",
            "timestamp": asyncio.get_event_loop().time()
        }


async def create_tables():
    """Crea todas las tablas de la base de datos."""
    try:
        from .models import Base
        
        if async_engine is None:
            create_async_engine()
        
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        logger.info("Tablas creadas exitosamente")
        return True
    except Exception as e:
        logger.error(f"Error creando tablas: {e}")
        return False


async def drop_tables():
    """Elimina todas las tablas de la base de datos."""
    try:
        from .models import Base
        
        if async_engine is None:
            create_async_engine()
        
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        
        logger.info("Tablas eliminadas exitosamente")
        return True
    except Exception as e:
        logger.error(f"Error eliminando tablas: {e}")
        return False


async def reset_database():
    """Reinicia la base de datos (elimina y recrea todas las tablas)."""
    try:
        logger.info("Reiniciando base de datos...")
        
        # Eliminar tablas
        await drop_tables()
        
        # Crear tablas
        await create_tables()
        
        logger.info("Base de datos reiniciada exitosamente")
        return True
    except Exception as e:
        logger.error(f"Error reiniciando base de datos: {e}")
        return False


async def get_database_info() -> dict:
    """
    Obtiene información de la base de datos.

    Returns:
        dict: Información de la base de datos
    """
    try:
        if async_engine is None:
            create_async_engine()
        
        async with async_engine.begin() as conn:
            # Información de la versión
            version_result = await conn.execute(text("SELECT version()"))
            version = await version_result.fetchone()
            
            # Información de esquemas
            schemas_result = await conn.execute(text("""
                SELECT schema_name 
                FROM information_schema.schemata 
                WHERE schema_name = 'eventos'
            """))
            schemas = await schemas_result.fetchall()
            
            # Información de tablas
            tables_result = await conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'eventos'
                ORDER BY table_name
            """))
            tables = await tables_result.fetchall()
        
        return {
            "version": version[0] if version else "Desconocida",
            "schemas": [schema[0] for schema in schemas],
            "tables": [table[0] for table in tables],
            "pool_size": settings.database_pool_size,
            "max_overflow": settings.database_max_overflow,
            "url": get_database_url().replace(
                get_database_url().split("@")[0].split(":")[-1], "***"
            ) if "@" in get_database_url() else get_database_url()
        }
    except Exception as e:
        logger.error(f"Error obteniendo información de la base de datos: {e}")
        return {
            "error": str(e),
            "status": "error"
        }


async def close_database_connections():
    """Cierra todas las conexiones de base de datos."""
    global async_engine, sync_engine
    
    try:
        if async_engine:
            await async_engine.dispose()
            async_engine = None
            logger.info("Conexiones asíncronas cerradas")
        
        if sync_engine:
            sync_engine.dispose()
            sync_engine = None
            logger.info("Conexiones síncronas cerradas")
            
    except Exception as e:
        logger.error(f"Error cerrando conexiones: {e}")


async def init_database():
    """Inicializa la base de datos."""
    try:
        logger.info("Inicializando base de datos...")
        
        # Crear motor asíncrono
        create_async_engine()
        
        # Verificar conexión
        connection_status = await check_database_connection()
        if connection_status["status"] != "connected":
            raise Exception(f"No se pudo conectar a la base de datos: {connection_status['message']}")
        
        # Crear tablas si no existen
        await create_tables()
        
        logger.info("Base de datos inicializada exitosamente")
        return True
        
    except Exception as e:
        logger.error(f"Error inicializando base de datos: {e}")
        return False


async def health_check_database() -> dict:
    """
    Health check de la base de datos.

    Returns:
        dict: Estado de salud de la base de datos
    """
    try:
        start_time = asyncio.get_event_loop().time()
        
        # Verificar conexión
        connection_status = await check_database_connection()
        
        # Calcular tiempo de respuesta
        response_time = (asyncio.get_event_loop().time() - start_time) * 1000
        
        if connection_status["status"] == "connected":
            return {
                "status": "healthy",
                "response_time_ms": response_time,
                "timestamp": asyncio.get_event_loop().time(),
                "details": connection_status
            }
        else:
            return {
                "status": "unhealthy",
                "response_time_ms": response_time,
                "timestamp": asyncio.get_event_loop().time(),
                "details": connection_status
            }
            
    except Exception as e:
        logger.error(f"Error en health check de base de datos: {e}")
        return {
            "status": "error",
            "response_time_ms": 0,
            "timestamp": asyncio.get_event_loop().time(),
            "error": str(e)
        }


async def get_database_stats() -> dict:
    """
    Obtiene estadísticas de la base de datos.

    Returns:
        dict: Estadísticas de la base de datos
    """
    try:
        if async_engine is None:
            create_async_engine()
        
        async with async_engine.begin() as conn:
            # Estadísticas de tablas
            stats_result = await conn.execute(text("""
                SELECT 
                    schemaname,
                    tablename,
                    n_tup_ins as inserts,
                    n_tup_upd as updates,
                    n_tup_del as deletes,
                    n_live_tup as live_rows,
                    n_dead_tup as dead_rows
                FROM pg_stat_user_tables 
                WHERE schemaname = 'eventos'
                ORDER BY tablename
            """))
            table_stats = await stats_result.fetchall()
            
            # Tamaño de la base de datos
            size_result = await conn.execute(text("""
                SELECT pg_size_pretty(pg_database_size(current_database())) as db_size
            """))
            db_size = await size_result.fetchone()
            
            # Conexiones activas
            connections_result = await conn.execute(text("""
                SELECT count(*) as active_connections
                FROM pg_stat_activity 
                WHERE state = 'active'
            """))
            active_connections = await connections_result.fetchone()
        
        return {
            "table_stats": [
                {
                    "schema": row[0],
                    "table": row[1],
                    "inserts": row[2],
                    "updates": row[3],
                    "deletes": row[4],
                    "live_rows": row[5],
                    "dead_rows": row[6]
                }
                for row in table_stats
            ],
            "database_size": db_size[0] if db_size else "Desconocido",
            "active_connections": active_connections[0] if active_connections else 0,
            "pool_size": settings.database_pool_size,
            "max_overflow": settings.database_max_overflow,
            "timestamp": asyncio.get_event_loop().time()
        }
        
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas de la base de datos: {e}")
        return {
            "error": str(e),
            "status": "error"
        }


# Función para limpiar recursos al cerrar la aplicación
async def cleanup_database():
    """Limpia recursos de la base de datos."""
    await close_database_connections()
    logger.info("Recursos de base de datos limpiados")


# Verificar conexión al importar el módulo
async def _verify_initial_connection():
    """Verifica la conexión inicial a la base de datos."""
    try:
        await check_database_connection()
        logger.info("Conexión inicial a la base de datos verificada")
    except Exception as e:
        logger.warning(f"No se pudo verificar la conexión inicial: {e}")


# Ejecutar verificación inicial si estamos en un entorno asíncrono
try:
    loop = asyncio.get_event_loop()
    if loop.is_running():
        # Si ya hay un loop corriendo, programar la verificación
        loop.create_task(_verify_initial_connection())
    else:
        # Si no hay loop corriendo, ejecutar directamente
        asyncio.run(_verify_initial_connection())
except RuntimeError:
    # No hay loop de eventos disponible
    pass
