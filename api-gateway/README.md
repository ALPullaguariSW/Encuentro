# API Gateway - Plataforma Encuentro

API Gateway central para todos los microservicios de la Plataforma Encuentro.

## Descripción

Este servicio actúa como punto de entrada único para todas las operaciones de la plataforma, proporcionando:

- Enrutamiento de requests a microservicios
- Autenticación centralizada
- Rate limiting
- Logging centralizado
- Health checks

## Tecnologías

- FastAPI
- Uvicorn
- Poetry
- Docker

## Instalación

```bash
# Instalar dependencias
poetry install

# Ejecutar en desarrollo
poetry run uvicorn src.main:app --reload

# Ejecutar con Docker
docker-compose up api-gateway
```

## Endpoints

- `/` - Información del servicio
- `/health` - Health check
- `/docs` - Documentación Swagger
- `/auth/*` - Endpoints de autenticación
- `/eventos/*` - Endpoints de eventos
- `/localidades/*` - Endpoints de localidades
- `/compras/*` - Endpoints de compras
- `/notificaciones/*` - Endpoints de notificaciones
- `/sync/*` - Endpoints de sincronización
