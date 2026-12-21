# ADR-004: Módulo de Inventario, Concurrencia y Rediseño Visual Comercial

## Estado
Aprobado e implementado.

## 1. Contexto
Tras consolidar la base hexagonal, la autenticación/RBAC (ADR-002) y la topología física de almacenes (`Almacen`, `Pasillo`, `Ubicacion` — ADR-003), el sistema requería:

1. Gestionar **categorías, productos (SKU), lotes, existencias distribuidas por ubicación y movimientos inmutables** con garantías ACID y protección contra stock negativo bajo concurrencia.
2. Integrar el estado real del inventario en el mapa físico de ubicaciones sin acoplar circularmente `almacenes` e `inventario`.
3. Preparar un puerto puro (`ConsultaInventarioPickingPort`) para el futuro motor inteligente de picking (FIFO / FEFO) sin acoplamiento al ORM de Django.
4. Evolucionar la interfaz web hacia una plataforma WMS comercial sobria, eliminando textos académicos, diagnósticos de infraestructura y referencias a fases de desarrollo de las pantallas operativas.

## 2. Decisiones arquitectónicas

### 2.1 Separación hexagonal y desacoplamiento `almacenes` ↔ `inventario`
- **Dominio (`backend/dominio/inventario/`):** Entidades puras `dataclass` (`Categoria`, `Producto`, `Lote`, `StockUbicacion`, `MovimientoInventario`), enumeraciones (`EstadoLote`, `TipoMovimiento`, `EstrategiaSeleccionLote`), función pura `seleccionar_estrategia_lote()`, excepciones específicas y puertos `typing.Protocol`.
- **Cero importaciones circulares:** `apps/almacenes/factoria.py` inyecta `VerificadorOperacionesConInventarioAdapter` implementando el puerto ya existente `VerificadorOperacionesAlmacenPort`, impidiendo desactivar almacenes, pasillos o ubicaciones con stock activo real.
- **Mapa físico:** El frontend consulta en paralelo `/api/v1/ubicaciones/` y `/api/v1/inventario/mapa-ubicaciones/` (agregado único en SQL, sin N+1).

### 2.2 Modelo relacional e invariantes en PostgreSQL 16

```mermaid
erDiagram
    ALMACENES_UBICACIONES ||--o{ INVENTARIO_PRODUCTOS : "ubicacion_principal (SET NULL)"
    INVENTARIO_CATEGORIAS ||--o{ INVENTARIO_PRODUCTOS : "clasifica (PROTECT)"
    INVENTARIO_PRODUCTOS ||--o{ INVENTARIO_LOTES : "controla (PROTECT)"
    INVENTARIO_PRODUCTOS ||--o{ INVENTARIO_STOCK_UBICACIONES : "mantiene (PROTECT)"
    ALMACENES_UBICACIONES ||--o{ INVENTARIO_STOCK_UBICACIONES : "aloja (PROTECT)"
    INVENTARIO_LOTES ||--o{ INVENTARIO_STOCK_UBICACIONES : "identifica (PROTECT, opt)"
    INVENTARIO_PRODUCTOS ||--o{ INVENTARIO_MOVIMIENTOS : "registra (PROTECT)"
    INVENTARIO_LOTES ||--o{ INVENTARIO_MOVIMIENTOS : "traza (PROTECT, opt)"
    ALMACENES_UBICACIONES ||--o{ INVENTARIO_MOVIMIENTOS : "origen / destino (PROTECT)"
    USUARIOS_USUARIOS ||--o{ INVENTARIO_MOVIMIENTOS : "responsable (PROTECT)"
```

Restricciones destacadas:
- **Unicidad parcial para stock con y sin lote:** `uq_stock_prod_ubi_lote` (`lote IS NOT NULL AND eliminado = FALSE`) y `uq_stock_prod_ubi_sin_lote` (`lote IS NULL AND eliminado = FALSE`).
- **No negatividad:** `chk_stock_disp_no_neg`, `chk_stock_res_no_neg`, `chk_stock_bloq_no_neg`, `chk_producto_peso_no_neg`, `chk_producto_stock_min_no_neg`, `chk_movimiento_cant_pos`.
- **Trazabilidad:** Todo cambio de saldo ocurre mediante `MovimientoInventarioService` dentro de `transaction.atomic()`. No existen endpoints para sobrescribir saldos directamente ni eliminar movimientos confirmados.

### 2.3 Concurrencia y prevención de deadlocks
- Las operaciones de salida, ajuste y traslado adquieren bloqueos pesimistas `select_for_update()` sobre `StockUbicacionORM`.
- `MovimientoInventarioService.registrar_traslado()` ordena los identificadores `(producto_id, ubicacion_id, lote_id)` antes de bloquear origen y destino, reduciendo riesgo de interbloqueo (deadlock) en traslados cruzados simultáneos.

### 2.4 Preparación para el motor de picking (FIFO / FEFO)
- `ConsultaInventarioPickingPort` (`ConsultaInventarioPickingDjango` en infraestructura) expone `CandidatoPicking` con coordenadas estructurales (`almacen_codigo`, `orden_pasillo`, `pasillo_codigo`, `estante`, `nivel`, `codigo_ubicacion`), `peso_kg`, cantidades disponibles y fechas de lote.
- `seleccionar_estrategia_lote(producto)` aplica `FEFO` cuando `requiere_vencimiento=True` y `FIFO` en caso contrario.

### 2.5 Rediseño visual comercial global
- Se eliminaron de las pantallas operativas referencias a fases académicas, arquitectura interna, diagnósticos de Redis/Celery/PostgreSQL y enlaces técnicos en el encabezado.
- El menú lateral se organizó en tres grupos operativos: **Operaciones**, **Productividad** y **Administración**, filtrados según el rol autenticado.
- La ruta raíz `/` ahora renderiza un tablero operativo real respaldado por `GET /api/v1/dashboard/resumen/` con datos exclusivos de PostgreSQL.
- El mapa de ubicaciones diferencia explícitamente: verde (`disponible`), amarillo (`stock_bajo`), rojo (`agotado` con saldo 0), gris neutro (`sin_inicializar` cuando nunca tuvo movimientos) y gris atenuado (`inactiva`).

## 3. Permisos reutilizados
No se creó un segundo sistema de permisos. `TienePermisoInventario` evalúa `usuario.rol.permisos`:
- `ADMINISTRADOR`: `inventario.ver` y `inventario.gestionar`.
- `SUPERVISOR`: `inventario.ver` (solo lectura).
- `OPERARIO`: sin acceso al módulo administrativo de inventario (`403 Forbidden`).

## 4. Consecuencias y evolución
- El módulo de órdenes y picking podrá consumir `ConsultaInventarioPickingPort` directamente para reservar líneas y calcular recorridos óptimos sin reescribir la capa de existencias ni acoplarse al ORM.
