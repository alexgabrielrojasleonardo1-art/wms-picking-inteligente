# Arquitectura Operativa de Órdenes, Picking (Individual, Batch y Zone Picking) y Despachos

## 1. Diseño hexagonal y límites de responsabilidad

- **Dominio (`backend/dominio/picking/entidades.py`):** Implementa la geometría física `ParadaPlan`, `distancia_almacen` y el motor `optimizar_ruta` sin dependencias de Django. Utiliza programación dinámica **Held-Karp exacta** hasta 12 paradas distintas y heurística de **vecino más cercano + mejora local 2-opt** para rutas mayores a 12 paradas.
- **Aplicación (`backend/apps/picking/servicios.py`, `apps/ordenes/servicios.py`):** Orquesta transacciones atómicas, validaciones de negocio, cálculo de reservas pendientes por línea de orden y publicación de eventos de dominio al confirmar el commit (`transaction.on_commit`).
- **Infraestructura (`backend/infraestructura/persistencia/`):** Bloquea filas afectadas mediante `SELECT ... FOR UPDATE` (`select_for_update(of=("self",))` sobre tablas no anulables para compatibilidad estricta con PostgreSQL 16) evitando race conditions y duplicidad de reservas.

## 2. Modalidades de picking implementadas

1. **Picking Individual (`POST /api/v1/picking/tareas/`):** Reserva stock disponible siguiendo criterio **FEFO** para productos con vencimiento y **FIFO** por fecha de ingreso para el resto, agrupando paradas únicas por ubicación.
2. **Batch Picking (`POST /api/v1/picking/lotes/`):** Combina 2 a 30 órdenes del mismo almacén en una única ruta compartida y un operario, manteniendo cada asignación vinculada a su `LineaOrdenORM` mediante `OrdenTareaPickingORM` (`M:N`).
3. **Zone Picking (`POST /api/v1/picking/lotes/zonas/`):** Divide una o varias órdenes compatibles del mismo almacén en tareas independientes por `ZonaOperativaORM`, asignando un operario distinto por zona y deduciendo las cantidades ya reservadas en otras tareas activas para impedir duplicidad de reservas.

## 3. Reglas de integridad, cancelación, reasignación y consolidación

- **Stock y reservas:** Al planificar se descuenta `cantidad_disponible` y se incrementa `cantidad_reservada`. Al confirmar recolección (`confirmar_linea`), se consume la reserva y, si hubo faltante con observación obligatoria, el remanente no recolectado regresa a `cantidad_disponible` mientras `cantidad_atendida` suma únicamente la cantidad real confirmada.
- **Trazabilidad en inventario:** Toda cantidad recolectada (`> 0`) registra un `MovimientoInventarioORM` de tipo `SALIDA` referenciando la tarea y el número de orden específico de cada línea (`Picking de orden <numero>`).
- **Cancelación selectiva:** Cancelar una tarea activa (`ASIGNADA` o `EN_CURSO`) libera exclusivamente las líneas `confirmada=False` de esa tarea, sin afectar otras zonas activas de la misma orden, dejando la orden en `EN_PREPARACION` si aún tiene otras tareas activas o `PENDIENTE` si quedó sin tareas abiertas, lista para replanificarse sobre las cantidades descubiertas.
- **Reasignación directa (`POST /api/v1/picking/tareas/<id>/reasignar/`):** Permite transferir una tarea `ASIGNADA` a otro operario disponible validando restricciones de unicidad (`uq_operario_tarea_picking_activa`) y conservando ruta y reservas.
- **Consolidación y despacho (`GET /api/v1/picking/consolidacion/` y `/api/v1/ordenes/despachos/`):** Cuando todas las líneas de una orden alcanzan `cantidad_atendida >= cantidad_solicitada` (tras completar la última tarea zonal o individual), la orden pasa a `COMPLETADA` y crea automáticamente su `DespachoORM` en estado `PREPARADO`. La confirmación física de salida (`ConfirmarDespachoView`) concilia por orden tanto las líneas confirmadas de picking como la suma de movimientos `SALIDA` por tarea y producto.

## 4. Procesamiento asíncrono idempotente (Celery + Redis)

Los eventos `TareaAsignada`, `TareaCompletada` y `ProductoAgotado` se despachan mediante Celery (`infraestructura.procesar_evento_dominio`) hacia `manejadores_picking.py`, garantizando procesamiento idempotente mediante tabla de recibos únicos en PostgreSQL.
