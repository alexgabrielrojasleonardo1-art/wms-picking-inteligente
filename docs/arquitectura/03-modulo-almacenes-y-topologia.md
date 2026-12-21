# ADR-003: Módulo de Almacenes y Topología Física

- **Estado:** Aceptado
- **Fase:** Fase 03 — Almacenes, pasillos y ubicaciones físicas
- **Proyecto:** Picking Inteligente para Almacenes

## 1. Diagrama de relaciones

```mermaid
erDiagram
    ALMACEN ||--o{ PASILLO : contiene
    ALMACEN ||--o{ UBICACION : agrupa
    PASILLO ||--o{ UBICACION : organiza

    ALMACEN {
        uuid id PK
        varchar codigo UK
        varchar nombre
        text descripcion
        varchar direccion
        varchar responsable
        text observaciones
        int num_pasillos
        int num_niveles
        bool activo
        bool eliminado
        timestamptz creado_en
        timestamptz actualizado_en
        uuid creado_por_id
    }

    PASILLO {
        uuid id PK
        uuid almacen_id FK
        varchar codigo
        varchar nombre
        int orden_secuencia
        bool activo
        bool eliminado
        timestamptz creado_en
        timestamptz actualizado_en
    }

    UBICACION {
        uuid id PK
        uuid almacen_id FK
        uuid pasillo_id FK
        varchar estante
        int nivel
        varchar codigo_ubicacion
        bool activo
        bool eliminado
        timestamptz creado_en
        timestamptz actualizado_en
        uuid creado_por_id
    }
```

## 2. Reglas de negocio y restricciones

1. **Unicidad:**
   - `Almacen.codigo` es único globalmente (normalizado en mayúsculas).
   - `Pasillo.codigo` es único dentro de su `Almacen` (índice único parcial `eliminado = False`).
   - `Ubicacion.codigo_ubicacion` es único dentro de su `Almacen` (índice único parcial `eliminado = False`). Formato estándar generado automáticamente: `ALM01-P01-E01-N01`.
2. **Coherencia referencial y dimensional:**
   - `num_pasillos > 0`, `num_niveles > 0`, `orden_secuencia > 0` y `nivel > 0` se validan en dominio, API y `CHECK` constraints de PostgreSQL.
   - Una ubicación debe pertenecer al mismo almacén que su pasillo (`InconsistenciaTopologiaError` 422 en servicio + `clean()` en ORM).
   - `nivel` no puede exceder `almacen.num_niveles`, y no se permite reducir `num_niveles` por debajo del nivel máximo ocupado por ubicaciones activas.
3. **Protección contra borrado físico y desactivación:**
   - Relaciones FK definidas con `on_delete=models.PROTECT`.
   - No existen endpoints de eliminación física; el sistema utiliza desactivación lógica (`activo=False`) y soft delete (`eliminado=True`).
   - `VerificadorOperacionesAlmacenPort` desacopla las validaciones de stock/operaciones activas (en Fase 03 devuelve `(False, "")` honestamente; en Fase 04 Inventario y Fase 06 Picking se conectará a consultas reales sin modificar dominio ni servicios).
   - No se puede desactivar un almacén con pasillos/ubicaciones activas ni un pasillo con ubicaciones activas.
4. **Auditoría:**
   - `CREACION`, `ACTUALIZACION`, `ACTIVACION` y `DESACTIVACION` se registran en `auditoria_registros` con instantánea antes/después, actor e IP.

## 3. Autorización reutilizada (Fase 02)

No se introdujo un segundo sistema de permisos. `TienePermisoAlmacen` evalúa directamente `usuario.rol.permisos` almacenado en PostgreSQL:
- Lectura (`GET`): requiere `almacenes.ver` (`ADMINISTRADOR` y `SUPERVISOR`).
- Mutación (`POST`, `PATCH`): requiere `almacenes.gestionar` (`ADMINISTRADOR` por defecto; `SUPERVISOR` solo si recibe ese permiso explícito).
- `OPERARIO`: recibe `403` en lectura y escritura.

## 4. Honestidad de estado de inventario

Mientras no exista el módulo de Inventario (Fase 04), todas las ubicaciones devuelven `estado_inventario: "no_determinado"` y la interfaz distingue claramente entre ubicación activa sin ocupación confirmada, ubicación desactivada y disponibilidad futura.
