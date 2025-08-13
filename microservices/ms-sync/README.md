# Microservicio de Sincronización - Plataforma Encuentro

Servicio de sincronización y tareas programadas para la Plataforma Encuentro.

## Descripción

Este microservicio maneja:

- Sincronización entre microservicios
- Tareas programadas
- Monitoreo del sistema
- Configuraciones globales
- Estado de servicios

## Tecnologías

- FastAPI
- SQLAlchemy
- PostgreSQL
- Redis
- APScheduler
- Poetry
- Docker

## Instalación

```bash
# Instalar dependencias
poetry install

# Ejecutar en desarrollo
uvicorn src.main:app --reload

# Ejecutar con Docker
docker-compose up ms-sync
```

## Endpoints

- `/sync/*` - Operaciones de sincronización
- `/status/*` - Estado del sistema
- `/config/*` - Configuraciones
- `/health` - Health check
