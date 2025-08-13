# Microservicio de Eventos - Plataforma Encuentro

Servicio de gestión de eventos para la Plataforma Encuentro.

## Descripción

Este microservicio maneja:

- Creación y gestión de eventos
- Categorías de eventos
- Organizadores
- Subida de archivos (imágenes, documentos)
- Gestión de eventos

## Tecnologías

- FastAPI
- SQLAlchemy
- PostgreSQL
- Redis
- Poetry
- Docker

## Instalación

```bash
# Instalar dependencias
poetry install

# Ejecutar en desarrollo
poetry run uvicorn src.main:app --reload

# Ejecutar con Docker
docker-compose up ms-eventos
```

## Endpoints

- `/health/` - Health check
- `/eventos/*` - Gestión de eventos
- `/categorias/*` - Gestión de categorías
- `/organizadores/*` - Gestión de organizadores
