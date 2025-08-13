"""
Configuración de base de datos para el microservicio de localidades.
"""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool
from sqlalchemy import text
from contextlib import asynccontextmanager
import logging

from .config import settings

logger = logging.getLogger(__name__)

# Crear engine asíncrono
engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_size=settings.database_pool_size,
    max_overflow=settings.database_max_overflow,
    pool_pre_ping=True,
    pool_recycle=3600,
)

# Crear sesión asíncrona
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncSession:
    """
    Dependency para obtener sesión de base de datos.
    
    Yields:
        AsyncSession: Sesión de base de datos asíncrona
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            logger.error(f"Error en sesión de base de datos: {e}")
            await session.rollback()
            raise
        finally:
            await session.close()


@asynccontextmanager
async def get_db_context():
    """
    Context manager para sesiones de base de datos.
    
    Yields:
        AsyncSession: Sesión de base de datos asíncrona
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            logger.error(f"Error en sesión de base de datos: {e}")
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """
    Inicializar la base de datos.
    
    Crea todas las tablas definidas en los modelos.
    """
    try:
        from .models import Base
        
        async with engine.begin() as conn:
            # Crear todas las tablas en el esquema por defecto
            await conn.run_sync(Base.metadata.create_all)
            
        logger.info("Base de datos inicializada correctamente")
        
    except Exception as e:
        logger.error(f"Error inicializando base de datos: {e}")
        raise


async def close_db():
    """
    Cerrar conexiones de base de datos.
    """
    try:
        await engine.dispose()
        logger.info("Conexiones de base de datos cerradas")
        
    except Exception as e:
        logger.error(f"Error cerrando conexiones de base de datos: {e}")
        raise


async def health_check_db() -> dict:
    """
    Verificar salud de la base de datos.
    
    Returns:
        dict: Estado de la base de datos
    """
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
            
        return {
            "status": "healthy",
            "message": "Base de datos accesible",
            "timestamp": "now"
        }
        
    except Exception as e:
        logger.error(f"Error en health check de base de datos: {e}")
        return {
            "status": "unhealthy",
            "message": f"Error: {str(e)}",
            "timestamp": "now"
        }


# Función para crear tablas de prueba (solo desarrollo)
async def create_test_tables():
    """
    Crear tablas de prueba para desarrollo.
    """
    if not settings.debug:
        logger.warning("create_test_tables solo disponible en modo debug")
        return
        
    try:
        from .models import Base
        
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
            
        logger.info("Tablas de prueba creadas correctamente")
        
    except Exception as e:
        logger.error(f"Error creando tablas de prueba: {e}")
        raise
