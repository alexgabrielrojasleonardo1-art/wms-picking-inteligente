# ADR-001: Arquitectura Hexagonal Modular y Base Técnica Inicial

- **Estado:** Aceptado
- **Fase:** Fase 01 — Configuración inicial del proyecto
- **Proyecto:** Picking Inteligente para Almacenes

## 1. Contexto

El sistema gestionará procesos críticos de almacén (topología física, inventario, órdenes de pedido, asignación de operarios, optimización de recorridos de picking, indicadores y reportes asíncronos). Acoplar la lógica operativa al ORM de Django o a las vistas REST dificultaría pruebas unitarias rápidas, evolución algorítmica de rutas y separación clara entre los ocho módulos funcionales.

## 2. Decisión arquitectónica

Se adopta una **arquitectura hexagonal modular (Puertos y Adaptadores)** dividida en cuatro capas explícitas dentro de `backend/`:

1. **`dominio/` (Núcleo puro en Python):**
   - Prohibición estricta de importar `django`, `rest_framework`, `celery`, `redis`, `psycopg`, `apps`, `infraestructura` o `interfaces` (verificada mediante prueba automatizada con análisis AST).
   - Entidades y objetos de valor basados en `dataclass` e invariantes validados en construcción.
   - Puertos de salida definidos mediante `typing.Protocol` (`RepositorioPort`, `UnidadTrabajoPort`, `PublicadorEventosPort`, `VerificadorDependenciaPort` y contratos por módulo).
   - Jerarquía propia de excepciones de dominio (`ErrorDominio`, `ValidacionDominioError`, `EntidadNoEncontradaError`, `ConflictoEstadoError`, `ReglaNegocioError`, `PermisoDenegadoError`).
2. **`apps/` (Capa de aplicación / Service Layer):**
   - Coordina casos de uso, unidades de trabajo y despacho de eventos de dominio mediante `ServicioAplicacionBase`.
   - Agrupa los ocho módulos funcionales previstos (`usuarios`, `almacenes`, `inventario`, `ordenes`, `picking`, `operarios`, `indicadores`, `reportes`) junto con `apps.shared`.
3. **`infraestructura/` (Adaptadores secundarios):**
   - `persistencia/`: Modelos ORM abstractos (`ModeloBaseHexagonal` con PK UUID, auditoría y soft delete), `RegistroAuditoriaORM` (`auditoria_registros`), `RepositorioORMBase`, `UnidadTrabajoDjango` y verificador PostgreSQL.
   - `cache/`: Verificador y adaptadores sobre Redis.
   - `eventos/` y `mensajeria/`: Bus en memoria para pruebas unitarias, puente hacia Celery y tareas asíncronas base.
   - `seguridad/`: Resolución de perfiles (`ADMINISTRADOR`, `SUPERVISOR`, `OPERARIO`).
4. **`interfaces/` (Adaptadores primarios):**
   - Vistas REST delgadas en `interfaces/api/v1/`, serializadores OpenAPI (`drf-spectacular`), paginación estándar (`PaginacionEstandar`), permisos base por rol y mapeo centralizado de excepciones de dominio a códigos HTTP (`manejador_excepciones_api`).

## 3. Decisiones transversales adoptadas

- **Borrado lógico (Soft Delete):** Todo agregado que herede de `ModeloBaseHexagonal` utiliza `ManagerActivos` por defecto (`eliminado=False`) y conserva `todos_los_registros` para auditoría y restauración controlada.
- **Auditoría:** Trazabilidad a nivel de entidad (`creado_en`, `actualizado_en`, `creado_por_id`, `actualizado_por_id`, `eliminado_en`, `eliminado_por_id`) complementada por la tabla inmutable `auditoria_registros`.
- **Eventos de dominio:** Las entidades registran `EventoDominio` en memoria; la capa de aplicación los extrae y publica después de confirmar la transacción.
- **Frontend desacoplado:** React + TypeScript consume la API REST mediante Axios y TanStack Query, con estado global ligero en Zustand, validación de formularios en React Hook Form + Zod y tokens visuales corporativos WMS sobre Tailwind CSS.

## 4. Consecuencias

- Las pruebas unitarias de dominio y arquitectura se ejecutan sin levantar base de datos.
- Cada módulo funcional puede evolucionar incrementalmente en fases posteriores respetando sus límites de dominio, aplicación, persistencia y API.
- Requiere disciplina de equipo para mantener las vistas y componentes React libres de reglas de negocio.
