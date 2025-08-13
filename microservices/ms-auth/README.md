# Microservicio de Autenticación - Plataforma Encuentro

Servicio de autenticación y autorización para la Plataforma Encuentro.

## Descripción

Este microservicio maneja:

- Registro de usuarios
- Login y logout
- Validación de tokens JWT
- Gestión de perfiles de usuario
- Autorización de roles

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
docker-compose up ms-auth
```

## Endpoints

- `/health/` - Health check
- `/auth/*` - Endpoints de autenticación
- `/users/*` - Gestión de usuarios
