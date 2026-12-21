# Documentación de API REST

La especificación OpenAPI 3 se genera dinámicamente mediante `drf-spectacular` sobre los contratos de `backend/interfaces/api/`. Swagger UI (`/api/docs/`) incluye autenticación **Bearer JWT** (`jwtAuth`).

## Autenticación (`/api/v1/auth/`)

| Método | Ruta | Descripción | Autenticación |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/token/` | Inicia sesión por `identificador` (`username` o `correo`) y `password`. Emite `access` JWT y cookie `HttpOnly` refresh (si envía `X-Auth-Transport: cookie`, oculta `refresh` del JSON). | Pública |
| `POST` | `/api/v1/auth/token/refresh/` | Renueva `access` JWT rotando e invalidando el refresh previo en blacklist. Lee cookie `HttpOnly` (con validación CSRF) o `refresh` en JSON. | Pública (cookie/token) |
| `POST` | `/api/v1/auth/token/verify/` | Verifica firma y vigencia de un token JWT (`{"token": "..."}`). | Pública |
| `POST` | `/api/v1/auth/logout/` | Revoca el refresh token en blacklist y elimina la cookie `HttpOnly`. | Pública (cookie/token) |
| `GET` | `/api/v1/auth/me/` | Retorna perfil completo y permisos efectivos del usuario autenticado. | Bearer JWT |

## Usuarios (`/api/v1/usuarios/`)

| Método | Ruta | Descripción | Permiso |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/usuarios/` | Listado paginado con filtros `busqueda`, `nombre`, `correo`, `rol`, `estado`, `pagina`, `tamano_pagina`. | `ADMINISTRADOR` |
| `POST` | `/api/v1/usuarios/` | Registra un usuario validando complejidad de contraseña y unicidad de `username` y `correo`. | `ADMINISTRADOR` |
| `GET` | `/api/v1/usuarios/{id}/` | Consulta detalle de usuario (no administradores solo pueden consultar su propia cuenta). | `ADMINISTRADOR` o propietario |
| `PATCH` | `/api/v1/usuarios/{id}/` | Actualiza `nombres`, `apellidos`, `correo`, `telefono` (bloquea `rol`, `password`, `activo`). | `ADMINISTRADOR` |
| `POST` | `/api/v1/usuarios/{id}/desactivar/` | Desactiva cuenta (bloquea auto-desactivación y desactivación del último administrador). | `ADMINISTRADOR` |
| `POST` | `/api/v1/usuarios/{id}/activar/` | Reactiva una cuenta previamente desactivada. | `ADMINISTRADOR` |
| `PATCH` | `/api/v1/usuarios/{id}/rol/` | Asigna un nuevo rol con auditoría `CAMBIO_ROL` y prevención de auto-modificación/escalamiento. | `ADMINISTRADOR` |

## Roles (`/api/v1/roles/`)

| Método | Ruta | Descripción | Permiso |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/roles/` | Lista los roles del sistema y sus permisos. | `ADMINISTRADOR` |
| `GET` | `/api/v1/roles/{id}/` | Consulta detalle de un rol específico. | `ADMINISTRADOR` |

## Almacenes, Pasillos y Ubicaciones (`/api/v1/`)

Todos los endpoints requieren Bearer JWT y reutilizan `TienePermisoAlmacen` (`almacenes.ver` para lectura, `almacenes.gestionar` para escritura).

| Método | Ruta | Descripción | Permiso |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/almacenes/` | Listado paginado con filtros `busqueda`, `estado` | `almacenes.ver` |
| `POST` | `/api/v1/almacenes/` | Registra un almacén validando código único y dimensiones | `almacenes.gestionar` |
| `GET` | `/api/v1/almacenes/{id}/` | Consulta detalle del almacén | `almacenes.ver` |
| `PATCH` | `/api/v1/almacenes/{id}/` | Actualiza datos y dimensiones compatibles | `almacenes.gestionar` |
| `POST` | `/api/v1/almacenes/{id}/activar/` | Activa el almacén | `almacenes.gestionar` |
| `POST` | `/api/v1/almacenes/{id}/desactivar/` | Desactiva validando que no existan pasillos/ubicaciones/operaciones activas | `almacenes.gestionar` |
| `GET` | `/api/v1/almacenes/{id}/resumen/` | Estadísticas topológicas y distribución por pasillo | `almacenes.ver` |
| `GET` | `/api/v1/almacenes/{almacen_id}/pasillos/` | Lista pasillos ordenados por `orden_secuencia` | `almacenes.ver` |
| `POST` | `/api/v1/almacenes/{almacen_id}/pasillos/` | Registra un pasillo único dentro del almacén | `almacenes.gestionar` |
| `GET` | `/api/v1/pasillos/{id}/` | Detalle de pasillo | `almacenes.ver` |
| `PATCH` | `/api/v1/pasillos/{id}/` | Actualiza código, nombre u orden secuencial | `almacenes.gestionar` |
| `POST` | `/api/v1/pasillos/{id}/activar/` | Activa pasillo | `almacenes.gestionar` |
| `POST` | `/api/v1/pasillos/{id}/desactivar/` | Desactiva validando ausencia de ubicaciones activas y stock | `almacenes.gestionar` |
| `GET` | `/api/v1/ubicaciones/` | Lista ubicaciones paginadas (`almacen`, `pasillo`, `estante`, `nivel`, `estado`, `busqueda`) | `almacenes.ver` |
| `POST` | `/api/v1/ubicaciones/` | Crea ubicación validando pertenencia y nivel; genera `ALM-PAS-EST-NXX` si se omite código | `almacenes.gestionar` |
| `GET` | `/api/v1/ubicaciones/{id}/` | Detalle de ubicación | `almacenes.ver` |
| `PATCH` | `/api/v1/ubicaciones/{id}/` | Actualiza ubicación manteniendo coherencia con almacén/pasillo | `almacenes.gestionar` |
| `POST` | `/api/v1/ubicaciones/{id}/activar/` | Activa ubicación | `almacenes.gestionar` |
| `POST` | `/api/v1/ubicaciones/{id}/desactivar/` | Desactiva validando puerto `VerificadorOperacionesAlmacenPort` | `almacenes.gestionar` |
| `GET` | `/api/v1/ubicaciones/buscar/?codigo=` | Busca ubicaciones por código o prefijo (opcional `&almacen=<uuid>`) | `almacenes.ver` |
| `GET` | `/api/v1/almacenes/{almacen_id}/ubicaciones/` | Lista ubicaciones de un almacén específico | `almacenes.ver` |
| `GET` / `POST` | `/api/v1/almacenes/{almacen_id}/zonas/` | Lista o registra zonas operativas únicas dentro de un almacén | `almacenes.ver` / `almacenes.gestionar` |
| `PATCH` | `/api/v1/almacenes/ubicaciones/{ubicacion_id}/zona/` | Asigna o remueve una zona operativa a una ubicación física | `almacenes.gestionar` |

## Inventario y Movimientos (`/api/v1/inventario/`)

Todos los endpoints requieren Bearer JWT y validan `TienePermisoInventario` (`inventario.ver` para lectura, `inventario.gestionar` para escritura).

| Método | Ruta | Descripción | Permiso |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/inventario/resumen/` | Métricas consolidadas del inventario (`?dias=30`) | `inventario.ver` |
| `GET` | `/api/v1/inventario/alertas/` | Productos activos con stock bajo o agotados | `inventario.ver` |
| `GET` | `/api/v1/inventario/proximos-vencer/` | Lotes próximos a vencer o vencidos (`?dias=30`) | `inventario.ver` |
| `GET` | `/api/v1/inventario/mapa-ubicaciones/` | Estado agregado de stock por ubicación (`?almacen=<uuid>`) | `inventario.ver` |
| `GET` | `/api/v1/inventario/candidatos-picking/` | Candidatos FIFO/FEFO con coordenadas físicas (`?producto=<uuid>&almacen=<uuid>`) | `inventario.ver` |
| `GET` / `POST` | `/api/v1/inventario/categorias/` | Listar o crear categorías | `ver` / `gestionar` |
| `GET` / `PATCH` | `/api/v1/inventario/categorias/{id}/` | Consultar o editar categoría | `ver` / `gestionar` |
| `POST` | `/api/v1/inventario/categorias/{id}/activar/` | Activar categoría | `inventario.gestionar` |
| `POST` | `/api/v1/inventario/categorias/{id}/desactivar/` | Desactivar categoría | `inventario.gestionar` |
| `GET` / `POST` | `/api/v1/inventario/productos/` | Listar (filtros `busqueda`, `categoria`, `estado`) o crear SKU | `ver` / `gestionar` |
| `GET` / `PATCH` | `/api/v1/inventario/productos/{id}/` | Detalle o actualización de producto | `ver` / `gestionar` |
| `POST` | `/api/v1/inventario/productos/{id}/activar/` | Activar producto | `inventario.gestionar` |
| `POST` | `/api/v1/inventario/productos/{id}/desactivar/` | Desactivar producto | `inventario.gestionar` |
| `GET` | `/api/v1/inventario/productos/{id}/existencias/` | Existencias reales del producto por ubicación y lote | `inventario.ver` |
| `GET` / `POST` | `/api/v1/inventario/lotes/` | Listar (filtros `producto`, `estado`, `busqueda`, `proximos_dias`) o crear lote | `ver` / `gestionar` |
| `GET` / `PATCH` | `/api/v1/inventario/lotes/{id}/` | Consultar o actualizar vencimiento/estado de lote | `ver` / `gestionar` |
| `GET` | `/api/v1/inventario/existencias/` | Existencias paginadas (`busqueda`, `almacen`, `pasillo`, `estante`, `nivel`, `solo_con_stock`) | `inventario.ver` |
| `GET` | `/api/v1/inventario/ubicaciones/{id}/existencias/` | Existencias reales de una ubicación específica | `inventario.ver` |
| `GET` | `/api/v1/inventario/movimientos/` | Historial paginado (`busqueda`, `tipo`, `producto`, `usuario`, `fecha_desde`, `fecha_hasta`) | `inventario.ver` |
| `GET` | `/api/v1/inventario/movimientos/{id}/` | Detalle de un movimiento histórico | `inventario.ver` |
| `POST` | `/api/v1/inventario/movimientos/entrada/` | Registrar entrada atómica | `inventario.gestionar` |
| `POST` | `/api/v1/inventario/movimientos/salida/` | Registrar salida con `select_for_update()` | `inventario.gestionar` |
| `POST` | `/api/v1/inventario/movimientos/ajuste/` | Registrar `AJUSTE_POSITIVO` o `AJUSTE_NEGATIVO` | `inventario.gestionar` |
| `POST` | `/api/v1/inventario/movimientos/traslado/` | Traslado atómico origen → destino con bloqueo ordenado | `inventario.gestionar` |
| `GET` / `POST` | `/api/v1/inventario/recepciones/` | Listar o registrar recepciones de mercancía en estado `PENDIENTE` | `inventario.ver` / `inventario.gestionar` |
| `POST` | `/api/v1/inventario/recepciones/{recepcion_id}/confirmar/` | Confirmar recepción con ingresos atómicos de inventario e idempotencia | `inventario.gestionar` |

## Órdenes y Despachos (`/api/v1/ordenes/`)

Requieren Bearer JWT y `TienePermisoOrdenes` (`ordenes.ver` / `ordenes.gestionar`).

| Método | Ruta | Descripción | Permiso |
| :--- | :--- | :--- | :--- |
| `GET` / `POST` | `/api/v1/ordenes/clientes/` | Consultar o registrar clientes activos | `ordenes.ver` / `ordenes.gestionar` |
| `GET` / `POST` | `/api/v1/ordenes/` | Listar (filtros `estado`, `q`) o crear orden verificando disponibilidad real | `ordenes.ver` / `ordenes.gestionar` |
| `GET` | `/api/v1/ordenes/{orden_id}/` | Detalle de orden y cantidades atendidas por línea | `ordenes.ver` |
| `GET` | `/api/v1/ordenes/despachos/` | Consultar despachos preparados y despachados con trazabilidad de salida | `ordenes.ver` |
| `POST` | `/api/v1/ordenes/despachos/{despacho_id}/confirmar/` | Confirmar salida verificando líneas confirmadas y salidas de inventario por tarea | `ordenes.gestionar` |

## Picking Individual, Batch y Zone Picking (`/api/v1/picking/`)

| Método | Ruta | Descripción | Permiso |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/picking/tareas/` | Listar tareas (Admin/Supervisor ven todas; Operario solo las propias) | `picking.ver` / `picking.propias` |
| `POST` | `/api/v1/picking/tareas/` | Planificar tarea individual con reserva atómica FIFO/FEFO y ruta optimizada | `picking.gestionar` |
| `POST` | `/api/v1/picking/lotes/` | Planificar una ruta compartida (*Batch Picking*) para ≥ 2 órdenes compatibles | `picking.gestionar` |
| `POST` | `/api/v1/picking/lotes/zonas/` | Dividir una o varias órdenes en tareas paralelas por zona (*Zone Picking*) | `picking.gestionar` |
| `GET` | `/api/v1/picking/consolidacion/` | Consolidado de progreso por zona y estado de preparación de despacho | `picking.ver` |
| `GET` | `/api/v1/picking/mi-tarea/` | Consultar tarea activa (`ASIGNADA` / `EN_CURSO`) del operario autenticado | `picking.propias` |
| `POST` | `/api/v1/picking/tareas/{tarea_id}/iniciar/` | Iniciar ejecución de una tarea `ASIGNADA` | `picking.propias` / `picking.gestionar` |
| `POST` | `/api/v1/picking/tareas/{tarea_id}/cancelar/` | Cancelar tarea activa liberando únicamente sus reservas pendientes | `picking.gestionar` |
| `POST` | `/api/v1/picking/tareas/{tarea_id}/reasignar/` | Reasignar tarea `ASIGNADA` a otro operario disponible conservando reservas y ruta | `picking.gestionar` |
| `POST` | `/api/v1/picking/lineas/{linea_id}/confirmar/` | Confirmar recolección real, registrar discrepancia/salida y consolidar orden | `picking.propias` / `picking.gestionar` |

## Operarios, Indicadores y Reportes

| Método | Ruta | Descripción | Permiso |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/operarios/disponibles/` | Operarios activos para asignación/reasignación de picking | `picking.gestionar` |
| `GET` | `/api/v1/indicadores/productividad/` | KPIs reales por rol (global/operarios para Supervisor/Admin; propios para Operario) | `indicadores.ver` / `indicadores.propios` |
| `GET` | `/api/v1/indicadores/periodo/` | Productividad acumulada en rango de fechas (`?fecha_inicio=&fecha_fin=`) | `indicadores.ver` |
| `GET` | `/api/v1/reportes/tareas/` | Historial de tareas filtrable por fecha, estado y operario | `reportes.ver` |
| `GET` | `/api/v1/reportes/discrepancias/` | Líneas confirmadas con discrepancia entre asignado y real | `reportes.ver` |
| `GET` | `/api/v1/reportes/movimientos/` | Movimientos auditables filtrables por fecha, tipo y producto | `reportes.ver` |

## Dashboard Operativo (`/api/v1/dashboard/`)

| Método | Ruta | Descripción | Autenticación |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/dashboard/resumen/` | Resumen operativo filtrado según el rol autenticado | Bearer JWT |

## Sistema y Documentación

| Método | Ruta | Descripción | Autenticación |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/sistema/salud/` | Estado técnico de backend, PostgreSQL, Redis y Celery | Pública |
| `GET` | `/api/v1/sistema/modulos/` | Catálogo estructural de los 8 módulos registrados | Pública |
| `GET` | `/api/schema/` | Esquema OpenAPI 3 | Pública |
| `GET` | `/api/docs/` | Interfaz interactiva Swagger UI | Pública |
| `GET` | `/api/redoc/` | Interfaz ReDoc | Pública |
