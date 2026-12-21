# Documentación de Base de Datos

El motor relacional del sistema es **PostgreSQL 16**.

## Convenciones transversales

1. **Identificadores primarios:** `UUID v4` (`ModeloBaseHexagonal`).
2. **Soft Delete:** Campos `eliminado`, `eliminado_en` y `eliminado_por_id` con manager activo por defecto (`ManagerActivos`).
3. **Auditoría:** Tabla transversal `auditoria_registros` (`RegistroAuditoriaORM`) con acciones: `CREACION`, `ACTUALIZACION`, `ELIMINACION_LOGICA`, `RESTAURACION`, `INICIO_SESION`, `CIERRE_SESION`, `INTENTO_FALLIDO`, `CAMBIO_ROL`, `ACTIVACION`, `DESACTIVACION`.
4. **Extensiones PostgreSQL:** `uuid-ossp`, `pg_trgm` y `unaccent` (`database/init/01-init-extensions.sql`).

## Tablas implementadas en Fase 02 (`usuarios`)

### `usuarios_roles` (`RolORM`)
- `id` (`UUID`, PK)
- `codigo` (`VARCHAR(30)`, UNIQUE): `ADMINISTRADOR`, `SUPERVISOR`, `OPERARIO`
- `nombre`, `descripcion`, `permisos` (`JSONB`), `activo`
- Campos de auditoría y soft delete heredados de `ModeloBaseHexagonal`
- Datos sembrados de forma idempotente mediante `apps/usuarios/migrations/0002_sembrar_roles.py`.

### `usuarios_usuarios` (`UsuarioORM` — `AUTH_USER_MODEL`)
- `id` (`UUID`, PK)
- `username` (`VARCHAR(50)`, UNIQUE, normalizado en minúsculas)
- `nombres`, `apellidos`
- `correo` (`VARCHAR(180)`, UNIQUE, normalizado en minúsculas)
- `telefono` (opcional)
- `rol_id` (`UUID`, FK → `usuarios_roles.id`, `ON DELETE PROTECT`)
- `activo` (`BOOLEAN`, mapeado a `is_active`)
- `password` (hash seguro Django PBKDF2)
- `is_staff`, `is_superuser`, `last_login`
- Campos de auditoría y soft delete heredados de `ModeloBaseHexagonal`

### Integridad referencial con Django y SimpleJWT
- `django_admin_log.user_id` y `token_blacklist_outstandingtoken.user_id` referencian `usuarios_usuarios.id` con tipo `uuid`.
- Para actualizar bases creadas en la Fase 01 sin borrar volúmenes, ver [database/02-transicion-usuario-uuid.sql](../database/02-transicion-usuario-uuid.sql).

## Tablas implementadas en Fase 03 (`almacenes`)

- **`almacenes_almacenes` (`AlmacenORM`):** `id` (`UUID`), `codigo` (`UNIQUE`), `nombre`, `descripcion`, `direccion`, `responsable`, `observaciones`, `num_pasillos` (`CHECK > 0`), `num_niveles` (`CHECK > 0`), `activo`, auditoría y soft delete.
- **`almacenes_pasillos` (`PasilloORM`):** `id` (`UUID`), `almacen_id` (`FK PROTECT`), `codigo`, `nombre`, `orden_secuencia` (`CHECK > 0`), `activo`, restricción única parcial `(almacen_id, codigo) WHERE eliminado = FALSE`, auditoría y soft delete.
- **`almacenes_zonas_operativas` (`ZonaOperativaORM`):** `id` (`UUID`), `almacen_id` (`FK PROTECT`), `codigo`, `nombre`, `activa`, unicidad `(almacen_id, codigo) WHERE eliminado = FALSE`, auditoría y soft delete.
- **`almacenes_ubicaciones` (`UbicacionORM`):** `id` (`UUID`), `almacen_id` (`FK PROTECT`), `pasillo_id` (`FK PROTECT`), `zona_operativa_id` (`FK PROTECT`, opcional), `estante`, `nivel` (`CHECK > 0`), `codigo_ubicacion`, `activo`, restricción única parcial `(almacen_id, codigo_ubicacion) WHERE eliminado = FALSE`, índice compuesto `idx_ubicacion_topologia`, auditoría y soft delete.

El diagrama de relaciones se encuentra en [docs/arquitectura/03-modulo-almacenes-y-topologia.md](../arquitectura/03-modulo-almacenes-y-topologia.md).

## Tablas implementadas en el módulo de Inventario (`inventario`)

- **`inventario_categorias` (`CategoriaORM`):** `id` (`UUID`), `codigo` (`UNIQUE`), `nombre`, `descripcion`, `activo`, auditoría y soft delete.
- **`inventario_productos` (`ProductoORM`):** `id` (`UUID`), `sku` (`UNIQUE`), `nombre`, `categoria_id` (`FK PROTECT`), `unidad_medida`, `peso_kg` (`CHECK >= 0`), `codigo_barras`, `ubicacion_principal_id` (`FK SET NULL`), `stock_minimo` (`CHECK >= 0`), `requiere_vencimiento`, `activo`, auditoría y soft delete.
- **`inventario_lotes` (`LoteORM`):** `id` (`UUID`), `producto_id` (`FK PROTECT`), `codigo_lote`, `fecha_ingreso`, `fecha_vencimiento`, `estado`, unicidad parcial `uq_lote_producto_codigo` (`eliminado = FALSE`), índice `idx_lote_estado_venc`, auditoría y soft delete.
- **`inventario_stock_ubicaciones` (`StockUbicacionORM`):** `id` (`UUID`), `producto_id` (`FK PROTECT`), `ubicacion_id` (`FK PROTECT`), `lote_id` (`FK PROTECT`, opcional), `cantidad_disponible`, `cantidad_reservada`, `cantidad_bloqueada` (todas `CHECK >= 0`), unicidad parcial `uq_stock_prod_ubi_lote` y `uq_stock_prod_ubi_sin_lote`, índices `idx_stock_prod_ubi` y `idx_stock_ubicacion`, auditoría y soft delete.
- **`inventario_movimientos` (`MovimientoInventarioORM`):** `id` (`UUID`), `producto_id` (`FK PROTECT`), `lote_id` (`FK PROTECT`, opcional), `ubicacion_origen_id` (`FK PROTECT`, opcional), `ubicacion_destino_id` (`FK PROTECT`, opcional), `tipo`, `cantidad` (`CHECK > 0`), `fecha`, `usuario_id` (`FK PROTECT`), `motivo`, `referencia_documental`, índices `idx_mov_tipo_fecha`, `idx_mov_prod_fecha` y `idx_mov_usr_fecha`.

El diagrama ER y las decisiones de bloqueo/concurrencia se documentan en [docs/arquitectura/04-modulo-inventario-y-rediseno.md](../arquitectura/04-modulo-inventario-y-rediseno.md).

## Tablas de Recepciones, Órdenes, Picking y Despachos

- **`inventario_recepciones` / `inventario_lineas_recepcion` (`RecepcionMercanciaORM`, `LineaRecepcionORM`):** recepciones en estado `PENDIENTE` / `CONFIRMADA` conectadas a ingresos atómicos de stock (`ENTRADA`) e historial con clave de idempotencia.
- **`ordenes_clientes` (`ClienteORM`):** clientes activos con código único.
- **`ordenes_pedidos` / `ordenes_lineas` (`OrdenPedidoORM`, `LineaOrdenORM`):** órdenes (`PENDIENTE`, `EN_PREPARACION`, `COMPLETADA`, `CANCELADA`) y líneas por producto con `CHECK (cantidad_atendida <= cantidad_solicitada)`.
- **`ordenes_despachos` (`DespachoORM`):** vínculo `1:1` con `OrdenPedidoORM` (`PREPARADO` → `DESPACHADO`), creado automáticamente al completarse el 100% de líneas atendidas de la orden.
- **`picking_tareas` (`TareaPickingORM`):** tareas individuales, compartidas (*Batch Picking*) o segmentadas por zona (`zona_id`), con restricción de una tarea activa (`ASIGNADA`/`EN_CURSO`) por operario (`uq_operario_tarea_picking_activa`).
- **`picking_tarea_ordenes` (`OrdenTareaPickingORM`):** relación `M:N` que preserva las órdenes incluidas en rutas compartidas y tareas zonales sin duplicar existencias.
- **`picking_paradas` / `picking_lineas_tarea` (`ParadaPickingORM`, `LineaTareaPickingORM`):** paradas ordenadas geométricamente por pasillo/estante/nivel y asignaciones ligadas explícitamente a cada `LineaOrdenORM` y `StockUbicacionORM`.
- **`inventario_eventos_procesados` / recibos idempotentes:** respaldo para deduplicación de eventos de dominio procesados por Celery (`ProductoAgotado`, `TareaAsignada`, `TareaCompletada`).
