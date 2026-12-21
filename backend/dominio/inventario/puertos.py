"""Puertos (typing.Protocol) del modulo de inventario y consulta para picking."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Protocol, runtime_checkable
from uuid import UUID

from dominio.shared.value_objects import Paginacion, ResultadoPaginado

from .entidades import (
    Categoria,
    EstadoLote,
    Lote,
    MovimientoInventario,
    Producto,
    StockUbicacion,
    TipoMovimiento,
)


@dataclass(frozen=True)
class FiltrosCategorias:
    busqueda: str | None = None
    activo: bool | None = None


@dataclass(frozen=True)
class FiltrosProductos:
    busqueda: str | None = None
    categoria_id: UUID | None = None
    activo: bool | None = None


@dataclass(frozen=True)
class FiltrosLotes:
    producto_id: UUID | None = None
    estado: EstadoLote | None = None
    busqueda: str | None = None
    proximos_vencer_dias: int | None = None


@dataclass(frozen=True)
class FiltrosStock:
    producto_id: UUID | None = None
    ubicacion_id: UUID | None = None
    almacen_id: UUID | None = None
    pasillo_id: UUID | None = None
    estante: str | None = None
    nivel: int | None = None
    lote_id: UUID | None = None
    solo_con_stock: bool = False
    busqueda: str | None = None


@dataclass(frozen=True)
class FiltrosMovimientos:
    producto_id: UUID | None = None
    tipo: TipoMovimiento | None = None
    usuario_id: UUID | None = None
    ubicacion_id: UUID | None = None
    fecha_desde: datetime | None = None
    fecha_hasta: datetime | None = None
    busqueda: str | None = None


@dataclass(frozen=True)
class StockDetallado:
    stock_id: UUID
    producto_id: UUID
    sku: str
    producto_nombre: str
    unidad_medida: str
    peso_kg: Decimal
    stock_minimo: Decimal
    almacen_id: UUID
    almacen_codigo: str
    almacen_nombre: str
    pasillo_id: UUID
    pasillo_codigo: str
    orden_pasillo: int
    estante: str
    nivel: int
    ubicacion_id: UUID
    codigo_ubicacion: str
    ubicacion_activa: bool
    lote_id: UUID | None
    codigo_lote: str | None
    fecha_ingreso_lote: date | None
    fecha_vencimiento_lote: date | None
    estado_lote: str | None
    cantidad_disponible: Decimal
    cantidad_reservada: Decimal
    cantidad_bloqueada: Decimal
    actualizado_en: datetime


@dataclass(frozen=True)
class MovimientoDetallado:
    movimiento: MovimientoInventario
    producto_sku: str
    producto_nombre: str
    lote_codigo: str | None
    ubicacion_origen_codigo: str | None
    ubicacion_destino_codigo: str | None
    usuario_username: str
    usuario_nombre: str


@dataclass(frozen=True)
class CandidatoPicking:
    """Contrato puro preparado para el futuro motor de optimizacion de rutas."""

    producto_id: UUID
    sku: str
    nombre: str
    peso_kg: Decimal
    requiere_vencimiento: bool
    estrategia_sugerida: str
    almacen_id: UUID
    almacen_codigo: str
    pasillo_id: UUID
    pasillo_codigo: str
    orden_pasillo: int
    estante: str
    nivel: int
    ubicacion_id: UUID
    codigo_ubicacion: str
    lote_id: UUID | None
    codigo_lote: str | None
    fecha_ingreso: date | None
    fecha_vencimiento: date | None
    cantidad_disponible: Decimal
    cantidad_reservada: Decimal


@dataclass(frozen=True)
class AlertaStockProducto:
    producto_id: UUID
    sku: str
    nombre: str
    categoria_nombre: str
    stock_minimo: Decimal
    cantidad_disponible_total: Decimal
    cantidad_reservada_total: Decimal
    cantidad_bloqueada_total: Decimal
    tipo_alerta: str  # "AGOTADO" | "STOCK_BAJO"


@dataclass(frozen=True)
class ResumenInventarioMetricas:
    productos_activos: int
    existencias_disponibles: Decimal
    existencias_reservadas: Decimal
    existencias_bloqueadas: Decimal
    productos_stock_bajo: int
    productos_agotados: int
    lotes_proximos_vencer: int
    total_movimientos: int


@runtime_checkable
class ModuloInventarioPort(Protocol):
    ...


@runtime_checkable
class RepositorioCategoriasPort(Protocol):
    def obtener_por_id(self, categoria_id: UUID) -> Categoria | None: ...

    def existe_codigo(self, codigo: str, excluir_id: UUID | None = None) -> bool: ...

    def contar_productos_activos(self, categoria_id: UUID) -> int: ...

    def contar_productos_activos_por_categorias(
        self, categoria_ids: tuple[UUID, ...]
    ) -> dict[UUID, int]: ...

    def obtener_nombres_por_ids(
        self, categoria_ids: tuple[UUID, ...]
    ) -> dict[UUID, str]: ...

    def listar_paginado(
        self, filtros: FiltrosCategorias, paginacion: Paginacion
    ) -> ResultadoPaginado[Categoria]: ...

    def guardar(self, categoria: Categoria) -> Categoria: ...


@runtime_checkable
class RepositorioProductosPort(Protocol):
    def obtener_por_id(self, producto_id: UUID) -> Producto | None: ...

    def existe_sku(self, sku: str, excluir_id: UUID | None = None) -> bool: ...

    def listar_paginado(
        self, filtros: FiltrosProductos, paginacion: Paginacion
    ) -> ResultadoPaginado[Producto]: ...

    def guardar(self, producto: Producto) -> Producto: ...

    def obtener_totales_por_producto(
        self, producto_ids: tuple[UUID, ...]
    ) -> dict[UUID, tuple[Decimal, Decimal, Decimal]]: ...

    def obtener_resumen_basico_por_ids(
        self, producto_ids: tuple[UUID, ...]
    ) -> dict[UUID, tuple[str, str]]: ...


@runtime_checkable
class RepositorioLotesPort(Protocol):
    def obtener_por_id(self, lote_id: UUID) -> Lote | None: ...

    def existe_codigo_en_producto(
        self, producto_id: UUID, codigo_lote: str, excluir_id: UUID | None = None
    ) -> bool: ...

    def listar_paginado(
        self, filtros: FiltrosLotes, paginacion: Paginacion
    ) -> ResultadoPaginado[Lote]: ...

    def listar_proximos_vencer(self, dias: int = 30) -> tuple[Lote, ...]: ...

    def guardar(self, lote: Lote) -> Lote: ...


@runtime_checkable
class RepositorioStockPort(Protocol):
    def obtener_o_crear_para_actualizar(
        self, *, producto_id: UUID, ubicacion_id: UUID, lote_id: UUID | None
    ) -> StockUbicacion: ...

    def obtener_para_actualizar(
        self, *, producto_id: UUID, ubicacion_id: UUID, lote_id: UUID | None
    ) -> StockUbicacion | None: ...

    def listar_detallado_paginado(
        self, filtros: FiltrosStock, paginacion: Paginacion
    ) -> ResultadoPaginado[StockDetallado]: ...

    def listar_por_producto(self, producto_id: UUID) -> tuple[StockDetallado, ...]: ...

    def listar_por_ubicacion(self, ubicacion_id: UUID) -> tuple[StockDetallado, ...]: ...

    def guardar(self, stock: StockUbicacion) -> StockUbicacion: ...

    def obtener_alertas_stock(self) -> tuple[AlertaStockProducto, ...]: ...

    def obtener_metricas_resumen(self, dias_vencimiento: int = 30) -> ResumenInventarioMetricas: ...

    def obtener_metricas_y_alertas(
        self, dias_vencimiento: int = 30
    ) -> tuple[ResumenInventarioMetricas, tuple[AlertaStockProducto, ...]]: ...

    def obtener_resumen_estado_ubicaciones(
        self, almacen_id: UUID | None = None
    ) -> dict[UUID, dict[str, object]]: ...


@runtime_checkable
class RepositorioMovimientosPort(Protocol):
    def obtener_por_id(self, movimiento_id: UUID) -> MovimientoDetallado | None: ...

    def obtener_por_clave_idempotencia(
        self, *, usuario_id: UUID, clave_idempotencia: str
    ) -> MovimientoDetallado | None: ...

    def listar_paginado(
        self, filtros: FiltrosMovimientos, paginacion: Paginacion
    ) -> ResultadoPaginado[MovimientoDetallado]: ...

    def guardar(self, movimiento: MovimientoInventario) -> MovimientoInventario: ...


@runtime_checkable
class ConsultaInventarioPickingPort(Protocol):
    """Puerto de lectura pura para el futuro motor de optimizacion de rutas."""

    def obtener_candidatos_por_producto(
        self,
        *,
        producto_id: UUID,
        almacen_id: UUID | None = None,
    ) -> tuple[CandidatoPicking, ...]: ...
