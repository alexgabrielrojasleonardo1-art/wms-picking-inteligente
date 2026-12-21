# Base de Datos - Picking Inteligente para Almacenes

Esta carpeta contiene scripts de inicialización de nivel de motor para PostgreSQL.

## Convención

- `init/`: Scripts SQL ejecutados automáticamente por la imagen oficial de PostgreSQL (`/docker-entrypoint-initdb.d`) únicamente cuando el volumen de datos se crea por primera vez.
- **Migraciones de esquema**: Son gestionadas exclusivamente por Django (`backend/infraestructura/persistencia/migrations/` y apps de módulos en fases posteriores) mediante `python manage.py makemigrations` y `python manage.py migrate`.
- No se deben guardar respaldos con datos sensibles ni credenciales en este directorio.
