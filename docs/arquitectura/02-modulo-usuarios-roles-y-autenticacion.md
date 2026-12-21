# ADR-002: Módulo de Usuarios, Roles, Permisos y Autenticación JWT

- **Estado:** Aceptado
- **Fase:** Fase 02 — Usuarios, roles y autenticación
- **Proyecto:** Picking Inteligente para Almacenes

## 1. Modelo de dominio y roles

Se implementó el modelo de usuario y rol en arquitectura hexagonal estricta:

- **Dominio puro (`backend/dominio/usuarios/`):**
  - `RolUsuario` (`ADMINISTRADOR`, `SUPERVISOR`, `OPERARIO`).
  - `Rol` y `Usuario` como `dataclass` heredando de `EntidadBase` (UUID, auditoría, soft delete y eventos de dominio).
  - Reglas de negocio en la entidad: normalización de `username`/`correo`/`nombres`/`apellidos`/`telefono`, bloqueo de inicio de sesión para usuarios inactivos/eliminados, prohibición de auto-desactivación, prohibición de auto-modificación de rol y bloqueo de escalamiento de privilegios.
  - Catálogo de permisos en `permisos.py` con helpers reutilizables (`actor_puede_gestionar_usuarios`, `actor_puede_consultar_usuario`, `actor_puede_acceder_recurso_operario`).
  - Excepciones específicas traducidas por `manejador_excepciones_api` a códigos HTTP (`401`, `403`, `404`, `409`, `400`, `422`).
  - Puertos `typing.Protocol`: `RepositorioRolesPort`, `RepositorioUsuariosPort`, `VerificadorCredencialesPort`, `ProveedorTokensPort`, `RegistradorAuditoriaPort`.

- **Capa de aplicación (`backend/apps/usuarios/`):**
  - `UsuarioService`: listado paginado con filtros, consulta controlada por rol, creación, actualización de datos básicos, activación y desactivación (impidiendo desactivar al último administrador activo).
  - `RolService`: consulta del catálogo de roles y asignación controlada de privilegios.
  - `AutenticacionService`: login por `username` o `correo`, renovación con rotación, verificación de token, cierre de sesión con revocación en blacklist y consulta del perfil actual.

- **Infraestructura (`backend/infraestructura/`):**
  - `RolORM` (`usuarios_roles`) y `UsuarioORM` (`usuarios_usuarios`, `AUTH_USER_MODEL = "usuarios.UsuarioORM"`) heredando de `AbstractBaseUser`, `PermissionsMixin` y `ModeloBaseHexagonal` con PK `UUID`.
  - Contraseñas gestionadas con hash seguro y validadores nativos de Django.
  - Auditoría persistente en `auditoria_registros` (sin almacenar contraseñas, hashes ni tokens) para `CREACION`, `ACTUALIZACION`, `DESACTIVACION`, `ACTIVACION`, `CAMBIO_ROL`, `INICIO_SESION`, `CIERRE_SESION` e `INTENTO_FALLIDO`.

## 2. Estrategia de autenticación segura (JWT + Cookie HttpOnly + CSRF)

Para evitar la exposición de tokens de larga duración en `localStorage`:

1. **Access Token (corta duración, 15 min por defecto):**
   - El frontend (`useAuthStore` en Zustand) lo conserva **exclusivamente en memoria**.
   - Se envía en el header `Authorization: Bearer <token>`.
2. **Refresh Token (7 días por defecto, con rotación y blacklist):**
   - Cuando el cliente envía `X-Auth-Transport: cookie` (configurado en Axios para el navegador web), el backend **no devuelve** `refresh` en el cuerpo JSON; lo emite únicamente en cookie **`HttpOnly`**, **`SameSite=Lax`**, **`Path=/api/v1/auth/`**, y **`Secure=True` en producción** (`JWT_REFRESH_COOKIE_SECURE`).
   - En cada renovación (`POST /api/v1/auth/token/refresh/`), SimpleJWT invalida el refresh anterior en `token_blacklist` y emite un nuevo par.
   - Al recargar la página (F5), `AuthBootstrap` solicita silenciosamente un nuevo access token usando la cookie `HttpOnly` y luego consulta `/api/v1/auth/me/`.
3. **Protección CSRF:**
   - Al emitir/renovar tokens, el backend asegura la cookie `csrftoken` (`CSRF_TRUSTED_ORIGINS` configurado por entorno).
   - Las operaciones `refresh` y `logout` basadas en cookie ejecutan validación CSRF (`CSRFCheck`) exigiendo `X-CSRFToken`.
4. **Compatibilidad para clientes API/Swagger:**
   - Clientes sin `X-Auth-Transport: cookie` pueden enviar/recibir `refresh` explícitamente en JSON manteniendo la misma rotación y blacklist.
5. **Riesgos residuales y mitigación en producción:**
   - En desarrollo local HTTP se utiliza `JWT_REFRESH_COOKIE_SECURE=False`; en despliegue productivo es obligatorio servir bajo HTTPS con `JWT_REFRESH_COOKIE_SECURE=True`, `SESSION_COOKIE_SECURE=True` y `CSRF_COOKIE_SECURE=True` (ya endurecidos en `config/settings/production.py`).
   - Si se despliega frontend y backend en dominios distintos (*cross-site*), deberá configurarse un proxy inverso bajo el mismo dominio o ajustar `SameSite=None; Secure`.

## 3. Matriz de autorización (backend)

| Capacidad | ADMINISTRADOR | SUPERVISOR | OPERARIO |
| :--- | :---: | :---: | :---: |
| `GET /api/v1/auth/me/` | Sí | Sí | Sí |
| `GET /api/v1/usuarios/` | Sí | 403 | 403 |
| `POST /api/v1/usuarios/` | Sí | 403 | 403 |
| `GET /api/v1/usuarios/{id}/` | Cualquiera | Solo propia cuenta (403 otras) | Solo propia cuenta (403 otras) |
| `PATCH /api/v1/usuarios/{id}/` | Sí (sin rol/estado/password) | 403 | 403 |
| `POST /api/v1/usuarios/{id}/desactivar/` | Sí (no propia ni último admin) | 403 | 403 |
| `POST /api/v1/usuarios/{id}/activar/` | Sí | 403 | 403 |
| `GET /api/v1/roles/` y `GET /api/v1/roles/{id}/` | Sí | 403 | 403 |
| `PATCH /api/v1/usuarios/{id}/rol/` | Sí (no propia ni último admin) | 403 | 403 |
| Helper `EsPropietarioOperarioOSupervisor` (Fases 3+) | Todos | Todos | Solo recursos propios |

## 4. Transición no destructiva de migraciones (Fase 01 → Fase 02)

En la Fase 01 la base de datos inicial ejecutó `admin` y `token_blacklist` referenciando `auth.User` (clave entera). Al introducir `AUTH_USER_MODEL = "usuarios.UsuarioORM"` (clave `UUID`), se aplicó el script verificado [database/02-transicion-usuario-uuid.sql](../../database/02-transicion-usuario-uuid.sql), el cual:

1. Aborta si `auth_user`, `django_admin_log` o `token_blacklist_outstandingtoken` contienen algún registro.
2. Re-vincula únicamente las tablas vacías de `admin` y `token_blacklist` sin borrar el volumen Docker ni afectar `auditoria_registros`.
3. Permite aplicar `usuarios.0001_initial`, `usuarios.0002_sembrar_roles`, `persistencia.0002_ampliar_acciones_auditoria`, `admin` y `token_blacklist` con claves foráneas `UUID`.
