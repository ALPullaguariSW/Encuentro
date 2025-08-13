# Microservicio de Localidades - Plataforma Encuentro

Servicio de gestión de localidades y asientos para la Plataforma Encuentro.

## Descripción

Este microservicio maneja:

- Gestión de venues (recintos)
- Salas y secciones
- Filas y asientos
- Reservas de localidades
- Configuraciones de asientos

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
python -m src.main

# Ejecutar con Docker
docker-compose up ms-localidades
```

## Endpoints

- `/venues/*` - Gestión de recintos
- `/salas/*` - Gestión de salas
- `/secciones/*` - Gestión de secciones
- `/filas/*` - Gestión de filas
- `/asientos/*` - Gestión de asientos
- `/reservas/*` - Gestión de reservas
