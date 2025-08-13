#!/usr/bin/env python3
"""
Script de ejecución para el microservicio de localidades.
"""

import uvicorn
import os
import sys
from pathlib import Path

# Agregar el directorio del proyecto al path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from ms_localidades.config import settings


def main():
    """Función principal para ejecutar el microservicio."""
    
    print("🚀 Iniciando Microservicio de Localidades - Plataforma Encuentro")
    print(f"📊 Versión: {settings.version}")
    print(f"🌍 Entorno: {settings.environment}")
    print(f"🔧 Debug: {settings.debug}")
    print(f"🌐 Host: {settings.host}")
    print(f"🔌 Puerto: {settings.port}")
    print(f"🗄️  Base de datos: {settings.database_url.split('@')[1] if '@' in settings.database_url else 'Configurada'}")
    print(f"📡 Redis: {settings.redis_url}")
    print(f"🐰 RabbitMQ: {settings.rabbitmq_url}")
    print(f"🔍 Consul: {settings.consul_host}:{settings.consul_port}")
    print("=" * 60)
    
    # Configurar uvicorn
    uvicorn.run(
        "ms_localidades.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info" if settings.debug else "warning",
        access_log=True,
        use_colors=True
    )


if __name__ == "__main__":
    main()
