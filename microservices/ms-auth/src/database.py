"""
Configuración de base de datos para el microservicio de autenticación.
"""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from sqlalchemy import MetaData, create_engine, text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from .config import get_database_config, settings
from .models import Base, get_all_models

# Configuración de metadatos
metadata = MetaData(
    naming_convention={
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    }
)

# Configuración de la base de datos
database_config = get_database_config()

# Engine síncrono para operaciones de migración
sync_engine = create_engine(
    database_config["url"].replace("+asyncpg", ""),
    poolclass=NullPool,
    echo=database_config["echo"],
    echo_pool=database_config["echo_pool"],
)

# Engine asíncrono para operaciones normales
async_engine = create_async_engine(
    database_config["url"],
    pool_size=database_config["pool_size"],
    max_overflow=database_config["max_overflow"],
    echo=database_config["echo"],
    echo_pool=database_config["echo_pool"],
    pool_pre_ping=True,
    pool_recycle=3600,
)

# Session factory asíncrono
AsyncSessionLocal = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)

# Session factory síncrono
SyncSessionLocal = sessionmaker(
    bind=sync_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency para obtener sesión de base de datos.
    
    Yields:
        AsyncSession: Sesión de base de datos asíncrona
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@asynccontextmanager
async def get_db_context() -> AsyncGenerator[AsyncSession, None]:
    """
    Context manager para sesiones de base de datos.
    
    Yields:
        AsyncSession: Sesión de base de datos asíncrona
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def check_database_connection() -> bool:
    """
    Verifica la conexión a la base de datos.
    
    Returns:
        bool: True si la conexión es exitosa, False en caso contrario
    """
    try:
        async with async_engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        print(f"Error de conexión a la base de datos: {e}")
        return False


async def create_tables() -> None:
    """
    Crea todas las tablas del microservicio.
    """
    try:
        async with async_engine.begin() as conn:
            # Crear esquemas si no existen
            await conn.execute(text("CREATE SCHEMA IF NOT EXISTS auth"))
            
            # Crear todas las tablas
            for model in get_all_models():
                await conn.run_sync(model.__table__.create, checkfirst=True)
            
            print("✅ Tablas creadas exitosamente")
    except Exception as e:
        print(f"❌ Error creando tablas: {e}")
        raise


async def drop_tables() -> None:
    """
    Elimina todas las tablas del microservicio.
    """
    try:
        async with async_engine.begin() as conn:
            for model in reversed(get_all_models()):
                await conn.run_sync(model.__table__.drop, checkfirst=True)
            
            print("✅ Tablas eliminadas exitosamente")
    except Exception as e:
        print(f"❌ Error eliminando tablas: {e}")
        raise


async def reset_database() -> None:
    """
    Resetea la base de datos eliminando y recreando todas las tablas.
    """
    try:
        print("🔄 Reseteando base de datos...")
        await drop_tables()
        await create_tables()
        print("✅ Base de datos reseteada exitosamente")
    except Exception as e:
        print(f"❌ Error reseteando base de datos: {e}")
        raise


async def get_database_info() -> dict:
    """
    Obtiene información de la base de datos.
    
    Returns:
        dict: Información de la base de datos
    """
    try:
        async with async_engine.begin() as conn:
            # Obtener versión de PostgreSQL
            result = await conn.execute(text("SELECT version()"))
            version = result.scalar()
            
            # Obtener información de la base de datos
            result = await conn.execute(text("SELECT current_database()"))
            database_name = result.scalar()
            
            # Obtener información del usuario
            result = await conn.execute(text("SELECT current_user"))
            current_user = result.scalar()
            
            return {
                "status": "connected",
                "version": version,
                "database": database_name,
                "user": current_user,
                "pool_size": database_config["pool_size"],
                "max_overflow": database_config["max_overflow"],
            }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
        }


async def close_database_connections() -> None:
    """
    Cierra todas las conexiones a la base de datos.
    """
    try:
        await async_engine.dispose()
        sync_engine.dispose()
        print("✅ Conexiones de base de datos cerradas")
    except Exception as e:
        print(f"❌ Error cerrando conexiones: {e}")


# Función para inicialización de la base de datos
async def init_database() -> None:
    """
    Inicializa la base de datos del microservicio.
    """
    try:
        print("🚀 Inicializando base de datos...")
        
        # Verificar conexión
        if not await check_database_connection():
            raise Exception("No se pudo conectar a la base de datos")
        
        # Crear tablas si no existen
        await create_tables()
        
        print("✅ Base de datos inicializada exitosamente")
        
    except Exception as e:
        print(f"❌ Error inicializando base de datos: {e}")
        raise


# Función para verificar el estado de la base de datos
async def health_check_database() -> dict:
    """
    Realiza un health check de la base de datos.
    
    Returns:
        dict: Estado de la base de datos
    """
    try:
        start_time = asyncio.get_event_loop().time()
        
        # Verificar conexión
        connection_ok = await check_database_connection()
        
        end_time = asyncio.get_event_loop().time()
        response_time = (end_time - start_time) * 1000  # en milisegundos
        
        if connection_ok:
            return {
                "status": "healthy",
                "response_time_ms": round(response_time, 2),
                "timestamp": asyncio.get_event_loop().time(),
            }
        else:
            return {
                "status": "unhealthy",
                "error": "No se pudo conectar a la base de datos",
                "response_time_ms": round(response_time, 2),
                "timestamp": asyncio.get_event_loop().time(),
            }
            
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "timestamp": asyncio.get_event_loop().time(),
        }


# Función para obtener estadísticas de la base de datos
async def get_database_stats() -> dict:
    """
    Obtiene estadísticas de la base de datos.
    
    Returns:
        dict: Estadísticas de la base de datos
    """
    try:
        async with async_engine.begin() as conn:
            # Contar usuarios
            result = await conn.execute(text("SELECT COUNT(*) FROM auth.usuarios"))
            total_usuarios = result.scalar()
            
            # Contar usuarios activos
            result = await conn.execute(
                text("SELECT COUNT(*) FROM auth.usuarios WHERE activo = true")
            )
            usuarios_activos = result.scalar()
            
            # Contar sesiones activas
            result = await conn.execute(
                text("SELECT COUNT(*) FROM auth.sesiones WHERE activa = true")
            )
            sesiones_activas = result.scalar()
            
            # Contar roles
            result = await conn.execute(text("SELECT COUNT(*) FROM auth.roles"))
            total_roles = result.scalar()
            
            return {
                "total_usuarios": total_usuarios,
                "usuarios_activos": usuarios_activos,
                "sesiones_activas": sesiones_activas,
                "total_roles": total_roles,
                "timestamp": asyncio.get_event_loop().time(),
            }
            
    except Exception as e:
        return {
            "error": str(e),
            "timestamp": asyncio.get_event_loop().time(),
        }
