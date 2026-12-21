# Picking Inteligente para Almacenes

Sistema empresarial de gestión operativa de almacenes (WMS) orientado a inventario, órdenes de pedido, asignación de operarios, optimización de recorridos de picking, indicadores de desempeño y generación asíncrona de reportes.

> **Estado actual:** Plataforma WMS operativa con arquitectura hexagonal modular sobre PostgreSQL 16, Redis y Celery: autenticación JWT y control por rol, topología física (almacenes, pasillos, zonas operativas y ubicaciones), inventario con lotes FIFO/FEFO y recepciones, órdenes de pedido, picking individual, batch picking, zone picking con consolidación/reasignación, despachos, indicadores y reportes.

---

## 1. Perfiles del sistema

- **Administrador:** Configuración global del sistema, gestión de usuarios, almacenes y parámetros operativos.
- **Supervisor:** Control de órdenes, liberación de oleadas de picking, asignación de operarios y seguimiento de indicadores.
- **Operario:** Ejecución de rutas de picking y confirmación operativa de líneas.

---

## 2. Stack tecnológico

### Frontend
- React 19 + TypeScript + Vite
- Tailwind CSS (tokens corporativos WMS)
- React Router
- TanStack Query
- Axios
- Zustand
- React Hook Form + Zod
- Recharts
- Lucide React

### Backend
- Python 3.12 (imagen Docker) / Django 5.2
- Django REST Framework + SimpleJWT
- `drf-spectacular` (OpenAPI 3 / Swagger UI / ReDoc)
- `django-cors-headers`
- PostgreSQL 16 (`psycopg[binary]`)
- Redis 7 + Celery 5

### Infraestructura
- Docker y Docker Compose
- Git / GitHub
- Configuración por variables de entorno (`.env.example`)

---

## 3. Arquitectura del software

El backend implementa **arquitectura hexagonal modular (Puertos y Adaptadores)** separando cuatro responsabilidades:

1. **`backend/dominio/`**: Entidades puras (`dataclass`), objetos de valor, excepciones de dominio, eventos de dominio y puertos definidos con `typing.Protocol`. No importa Django, ORM, DRF ni Celery.
2. **`backend/apps/`**: Capa de aplicación (*Service Layer*) que coordina casos de uso, unidades de trabajo y publicación de eventos. Contiene los ocho módulos funcionales previstos (`usuarios`, `almacenes`, `inventario`, `ordenes`, `picking`, `operarios`, `indicadores`, `reportes`) más `shared`.
3. **`backend/infraestructura/`**: Adaptadores de persistencia sobre Django ORM (`ModeloBaseHexagonal` con UUID, soft delete y auditoría; `RegistroAuditoriaORM`), verificadores de PostgreSQL/Redis/Celery, buses de eventos y utilidades de seguridad.
4. **`backend/interfaces/`**: Adaptadores de entrada REST (`interfaces/api/v1/`), serializadores OpenAPI, permisos base por perfil, paginación estándar y traductor global de excepciones de dominio a códigos HTTP.

Consulta las decisiones técnicas detalladas en:
- [docs/arquitectura/01-arquitectura-hexagonal-inicial.md](docs/arquitectura/01-arquitectura-hexagonal-inicial.md)
- [docs/arquitectura/02-modulo-usuarios-roles-y-autenticacion.md](docs/arquitectura/02-modulo-usuarios-roles-y-autenticacion.md)
- [docs/arquitectura/03-modulo-almacenes-y-topologia.md](docs/arquitectura/03-modulo-almacenes-y-topologia.md)
- [docs/arquitectura/04-modulo-inventario-y-rediseno.md](docs/arquitectura/04-modulo-inventario-y-rediseno.md)
- [docs/arquitectura/05-ordenes-picking-y-despachos.md](docs/arquitectura/05-ordenes-picking-y-despachos.md)
- [docs/api/README.md](docs/api/README.md)
- [docs/base-datos/README.md](docs/base-datos/README.md)
- [docs/manuales/README.md](docs/manuales/README.md)

---

## 4. Estructura de carpetas

```text
ALMACEN-INTELIGENTE/
├── backend/
│   ├── config/                 # Settings por entorno, URLs raiz, WSGI/ASGI y Celery
│   ├── dominio/                # Nucleo puro Python (shared + 8 modulos)
│   ├── apps/                   # Capa de aplicacion / Service Layer (shared + 8 modulos)
│   ├── infraestructura/        # Persistencia ORM, auditoria, soft delete, Redis, Celery
│   ├── interfaces/             # API REST v1, Swagger, permisos y manejador de errores
│   ├── tests/                  # Pruebas unitarias (dominio/arquitectura) e integracion
│   ├── manage.py
│   ├── pytest.ini
│   ├── requirements.txt
│   ├── docker-entrypoint.sh
│   └── Dockerfile
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── app/                # Providers, router, navegacion y stores Zustand
│   │   ├── modules/            # Vistas modulares (sistema + 8 modulos funcionales)
│   │   ├── shared/             # Cliente Axios, tipos, UI kit, graficas y AppShell
│   │   └── assets/             # Tokens visuales y estilos Tailwind
│   ├── package.json
│   └── Dockerfile
├── database/
│   └── init/                   # Scripts SQL iniciales de extensiones PostgreSQL
├── docs/
│   ├── arquitectura/
│   ├── api/
│   ├── base-datos/
│   └── manuales/
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## 5. Requisitos de instalación

- **Docker Engine / Docker Desktop** con soporte para `docker compose` (v2+ / v5+).
- **Git** para control de versiones.
- *(Opcional para desarrollo fuera de contenedores)* Python 3.12+ y Node.js 22+.

---

## 6. Configuración de variables de entorno

1. Copia la plantilla base hacia `.env` en la raíz del repositorio:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Ajusta las claves sensibles y credenciales locales en `.env` (`DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, etc.). Nunca subas el archivo `.env` al repositorio.

Variables principales:
- `DJANGO_SETTINGS_MODULE`, `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CORS_ALLOWED_ORIGINS`, `DJANGO_CSRF_TRUSTED_ORIGINS`
- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`
- `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`
- `JWT_ACCESS_TOKEN_MINUTES` (default `15`), `JWT_REFRESH_TOKEN_DAYS` (default `7`)
- `JWT_REFRESH_COOKIE_NAME`, `JWT_REFRESH_COOKIE_SECURE` (`True` en producción HTTPS), `JWT_REFRESH_COOKIE_SAMESITE` (`Lax`), `JWT_REFRESH_COOKIE_PATH` (`/api/v1/auth/`)
- `VITE_API_BASE_URL`

---

## 7. Servicios Docker y ejecución

El archivo `docker-compose.yml` orquesta cinco servicios en la red `picking_network`:

| Servicio | Contenedor | Puerto | Responsabilidad |
| :--- | :--- | :--- | :--- |
| `postgres` | `picking_postgres` | `5432` | Base de datos relacional PostgreSQL 16 |
| `redis` | `picking_redis` | `6379` | Cache y broker de mensajes Celery |
| `backend` | `picking_backend` | `8000` | API REST Django + DRF + SimpleJWT + Swagger |
| `celery-worker` | `picking_celery_worker` | — | Procesamiento asíncrono de tareas y eventos |
| `frontend` | `picking_frontend` | `5173` | Aplicación web React + TypeScript + Vite |

### Levantar el entorno completo

```powershell
docker compose up --build -d
```

### Verificar estado de servicios

```powershell
docker compose ps
```

### URLs principales

- **Frontend:** `http://localhost:5173`
- **API Salud:** `http://localhost:8000/api/v1/sistema/salud/`
- **API Módulos:** `http://localhost:8000/api/v1/sistema/modulos/`
- **Swagger UI:** `http://localhost:8000/api/docs/`
- **ReDoc:** `http://localhost:8000/api/redoc/`
- **Esquema OpenAPI:** `http://localhost:8000/api/schema/`

### Crear el primer usuario Administrador

No se incluyen usuarios ni contraseñas predeterminadas en el código fuente. Para crear el primer administrador de forma interactiva:

```powershell
docker compose exec backend python manage.py crear_administrador
```

Consulta detalles adicionales en [docs/manuales/README.md](docs/manuales/README.md).

### Ejecutar pruebas del backend

Con los contenedores activos:

```powershell
docker compose exec backend pytest --ds=config.settings.testing
```

*(Nota: sin `--ds=config.settings.testing`, `pytest` utiliza `DJANGO_SETTINGS_MODULE` del entorno `.env` y ejecuta igualmente contra PostgreSQL en el contenedor.)*

### Detener el entorno

```powershell
docker compose down
```
