import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from .config import settings

logger = logging.getLogger(__name__)

# Configuración de la base de datos asíncrona
engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_size=settings.database_pool_size,
    max_overflow=settings.database_max_overflow,
    pool_pre_ping=True,
    pool_recycle=3600,
)

# Sesión asíncrona
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependencia de FastAPI para obtener la sesión de base de datos."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error(f"Error en sesión de base de datos: {e}")
            raise
        finally:
            await session.close()


@asynccontextmanager
async def get_db_context() -> AsyncGenerator[AsyncSession, None]:
    """Context manager para operaciones de base de datos."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error(f"Error en contexto de base de datos: {e}")
            raise
        finally:
            await session.close()


async def init_db():
    """Inicializa la base de datos creando el esquema y las tablas."""
    try:
        from .models import Base
        
        async with engine.begin() as conn:
            # Crear esquema si no existe
            await conn.execute(text("CREATE SCHEMA IF NOT EXISTS compras"))
            
            # Crear todas las tablas
            await conn.run_sync(Base.metadata.create_all)
            
        logger.info("✅ Base de datos del microservicio de compras inicializada correctamente")
        
    except Exception as e:
        logger.error(f"❌ Error inicializando base de datos: {e}")
        raise


async def close_db():
    """Cierra las conexiones de la base de datos."""
    try:
        await engine.dispose()
        logger.info("✅ Conexiones de base de datos cerradas")
    except Exception as e:
        logger.error(f"❌ Error cerrando conexiones de base de datos: {e}")


async def health_check_db() -> dict:
    """Verifica el estado de salud de la base de datos."""
    try:
        async with engine.begin() as conn:
            # Verificar conexión
            result = await conn.execute(text("SELECT 1"))
            await result.fetchone()
            
            # Verificar esquema
            result = await conn.execute(text(
                "SELECT schema_name FROM information_schema.schemata WHERE schema_name = 'compras'"
            ))
            schema_exists = await result.fetchone()
            
            if not schema_exists:
                return {
                    "status": "warning",
                    "message": "Esquema 'compras' no encontrado",
                    "details": "El esquema de compras no está creado"
                }
            
            # Verificar tablas principales
            result = await conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'compras' 
                AND table_name IN ('carritos', 'transacciones', 'pagos', 'tickets')
            """))
            tables = await result.fetchall()
            expected_tables = {'carritos', 'transacciones', 'pagos', 'tickets'}
            found_tables = {row[0] for row in tables}
            missing_tables = expected_tables - found_tables
            
            if missing_tables:
                return {
                    "status": "warning",
                    "message": f"Tablas faltantes: {', '.join(missing_tables)}",
                    "details": f"Se encontraron {len(found_tables)} de {len(expected_tables)} tablas esperadas"
                }
            
            return {
                "status": "healthy",
                "message": "Base de datos funcionando correctamente",
                "details": f"Esquema 'compras' con {len(found_tables)} tablas principales"
            }
            
    except Exception as e:
        logger.error(f"Error en health check de base de datos: {e}")
        return {
            "status": "unhealthy",
            "message": "Error conectando a la base de datos",
            "details": str(e)
        }


async def reset_db():
    """Resetea la base de datos eliminando y recreando todas las tablas."""
    try:
        from .models import Base
        
        async with engine.begin() as conn:
            # Eliminar todas las tablas del esquema compras
            await conn.execute(text("DROP SCHEMA IF EXISTS compras CASCADE"))
            
            # Recrear esquema y tablas
            await conn.execute(text("CREATE SCHEMA compras"))
            await conn.run_sync(Base.metadata.create_all)
            
        logger.info("✅ Base de datos reseteada correctamente")
        
    except Exception as e:
        logger.error(f"❌ Error reseteando base de datos: {e}")
        raise


async def seed_db():
    """Pobla la base de datos con datos de ejemplo."""
    try:
        from .models import (
            Descuento, ConfiguracionPago, TipoDescuento, MetodoPago
        )
        from datetime import datetime, timedelta
        
        async with get_db_context() as db:
            # Crear descuentos de ejemplo
            descuentos_ejemplo = [
                Descuento(
                    codigo="WELCOME20",
                    descripcion="Descuento de bienvenida del 20%",
                    tipo=TipoDescuento.PORCENTAJE,
                    valor=Decimal("20.00"),
                    porcentaje_maximo=Decimal("100.00"),
                    fecha_inicio=datetime.utcnow(),
                    fecha_fin=datetime.utcnow() + timedelta(days=365),
                    uso_maximo=1000,
                    uso_actual=0
                ),
                Descuento(
                    codigo="EARLYBIRD",
                    descripcion="Descuento por compra anticipada del 15%",
                    tipo=TipoDescuento.PORCENTAJE,
                    valor=Decimal("15.00"),
                    porcentaje_maximo=Decimal("100.00"),
                    fecha_inicio=datetime.utcnow(),
                    fecha_fin=datetime.utcnow() + timedelta(days=30),
                    uso_maximo=500,
                    uso_actual=0
                )
            ]
            
            for descuento in descuentos_ejemplo:
                db.add(descuento)
            
            # Crear configuraciones de pago de ejemplo
            configuraciones_ejemplo = [
                ConfiguracionPago(
                    proveedor="stripe",
                    configuracion='{"api_key": "sk_test_...", "publishable_key": "pk_test_..."}',
                    habilitado=True,
                    modo_prueba=True
                ),
                ConfiguracionPago(
                    proveedor="paypal",
                    configuracion='{"client_id": "client_id_...", "client_secret": "client_secret_..."}',
                    habilitado=True,
                    modo_prueba=True
                )
            ]
            
            for config in configuraciones_ejemplo:
                db.add(config)
            
            await db.commit()
            logger.info("✅ Base de datos poblada con datos de ejemplo")
            
    except Exception as e:
        logger.error(f"❌ Error poblando base de datos: {e}")
        raise


# Función para verificar si la base de datos está lista
async def is_db_ready() -> bool:
    """Verifica si la base de datos está lista para recibir conexiones."""
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


# Función para obtener estadísticas de la base de datos
async def get_db_stats() -> dict:
    """Obtiene estadísticas de la base de datos."""
    try:
        async with get_db_context() as db:
            # Contar registros en tablas principales
            stats = {}
            
            for table in ['carritos', 'transacciones', 'pagos', 'tickets', 'descuentos']:
                result = await db.execute(text(f"SELECT COUNT(*) FROM compras.{table}"))
                count = await result.scalar()
                stats[f"{table}_count"] = count
            
            # Obtener tamaño del esquema
            result = await db.execute(text("""
                SELECT pg_size_pretty(pg_database_size(current_database())) as db_size
            """))
            db_size = await result.scalar()
            stats["database_size"] = db_size
            
            return stats
            
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas de BD: {e}")
        return {"error": str(e)}
