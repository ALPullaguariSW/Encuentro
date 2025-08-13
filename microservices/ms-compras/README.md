# Microservicio de Compras - Plataforma Encuentro

Servicio de gestión de compras y transacciones para la Plataforma Encuentro.

## Descripción

Este microservicio maneja:

- Creación de tickets
- Gestión de carritos de compra
- Procesamiento de pagos
- Descuentos y promociones
- Transacciones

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
docker-compose up ms-compras
```

## Endpoints

- `/tickets/*` - Gestión de tickets
- `/carritos/*` - Gestión de carritos
- `/pagos/*` - Procesamiento de pagos
