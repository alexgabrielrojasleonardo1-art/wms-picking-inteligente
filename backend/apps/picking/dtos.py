"""DTOs para planificación y ejecución de tareas de picking."""

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True, kw_only=True)
class PlanificarTareaDTO:
    orden_id: UUID
    operario_id: UUID


@dataclass(frozen=True, kw_only=True)
class PlanificarLoteDTO:
    orden_ids: tuple[UUID, ...]
    operario_id: UUID


@dataclass(frozen=True, kw_only=True)
class AsignacionZonaDTO:
    zona_id: UUID
    operario_id: UUID


@dataclass(frozen=True, kw_only=True)
class PlanificarLoteZonalDTO:
    orden_ids: tuple[UUID, ...]
    asignaciones: tuple[AsignacionZonaDTO, ...]


@dataclass(frozen=True, kw_only=True)
class ReasignarTareaDTO:
    tarea_id: UUID
    operario_id: UUID


@dataclass(frozen=True, kw_only=True)
class ConsolidacionZonaDTO:
    tarea_id: UUID
    zona_id: UUID | None
    zona_codigo: str | None
    operario_nombre: str
    estado: str
    unidades_asignadas: Decimal
    unidades_confirmadas: Decimal
    lineas_totales: int
    lineas_confirmadas: int


@dataclass(frozen=True, kw_only=True)
class ConsolidacionOrdenDTO:
    orden_id: UUID
    numero: str
    cliente_nombre: str
    estado: str
    unidades_solicitadas: Decimal
    unidades_atendidas: Decimal
    unidades_en_picking: Decimal
    unidades_faltantes_asignar: Decimal
    tareas_totales: int
    tareas_completadas: int
    tareas_activas: int
    listo_para_despacho: bool
    despacho_numero: str | None
    despacho_estado: str | None
    tareas_zonales: tuple[ConsolidacionZonaDTO, ...]


@dataclass(frozen=True, kw_only=True)
class ConfirmarLineaPickingDTO:
    linea_tarea_id: UUID
    cantidad_real: Decimal
    observacion: str = ""


@dataclass(frozen=True, kw_only=True)
class LineaTareaRespuestaDTO:
    id: UUID
    orden_id: UUID
    numero_orden: str
    linea_orden_id: UUID
    sku: str
    producto_nombre: str
    lote: str | None
    cantidad_solicitada: Decimal
    cantidad_asignada: Decimal
    cantidad_confirmada: Decimal
    confirmada: bool
    observacion: str


@dataclass(frozen=True, kw_only=True)
class ParadaRespuestaDTO:
    id: UUID
    secuencia: int
    ubicacion_id: UUID
    codigo_ubicacion: str
    distancia_desde_anterior_m: int
    lineas: tuple[LineaTareaRespuestaDTO, ...]


@dataclass(frozen=True, kw_only=True)
class OrdenIncluidaRespuestaDTO:
    id: UUID
    numero: str


@dataclass(frozen=True, kw_only=True)
class TareaRespuestaDTO:
    id: UUID
    orden_id: UUID
    numero_orden: str
    operario_id: UUID
    operario_nombre: str
    estado: str
    distancia_basica_m: int
    distancia_planificada_m: int
    algoritmo_ruta: str
    faltan_unidades: Decimal
    iniciada_en: str | None
    completada_en: str | None
    paradas: tuple[ParadaRespuestaDTO, ...]
    ordenes: tuple[OrdenIncluidaRespuestaDTO, ...] = ()
    zona_id: UUID | None = None
    zona_codigo: str | None = None
