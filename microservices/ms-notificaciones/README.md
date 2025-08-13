# Microservicio de Notificaciones - Plataforma Encuentro

Servicio de gestión de notificaciones para la Plataforma Encuentro.

## Descripción

Este microservicio maneja:

- Envío de notificaciones por email
- Notificaciones push
- Plantillas de notificaciones
- Preferencias de usuario
- Colas de notificaciones

## Tecnologías

- FastAPI
- SQLAlchemy
- PostgreSQL
- Redis
- Celery
- Poetry
- Docker

## Instalación

```bash
# Instalar dependencias
poetry install

# Ejecutar en desarrollo
uvicorn src.main:app --reload

# Ejecutar con Docker
docker-compose up ms-notificaciones
```

## Endpoints

- `/notifications/*` - Gestión de notificaciones
- `/templates/*` - Gestión de plantillas
- `/preferences/*` - Preferencias de usuario
- `/health` - Health check
