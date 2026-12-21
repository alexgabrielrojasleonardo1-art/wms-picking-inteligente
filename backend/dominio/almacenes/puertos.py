"""Puertos (typing.Protocol) del modulo de almacenes y topologia fisica."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable
from uuid import UUID

from dominio.shared.value_objects import Paginacion, ResultadoPaginado

from .entidades import Almacen, Pasillo, Ubicacion


@dataclass(frozen=True)
class FiltrosAlmacenes:
    busqueda: str | None = None
    activo: bool | None = None


@dataclass(frozen=True)
class FiltrosUbicaciones:
    almacen_id: UUID | None = None
    pasillo_id: UUID | None = None
    estante: str | None = None
    nivel: int | None = None
    activo: bool | None = None
    busqueda: str | None = None


@dataclass(frozen=True)
class ConteoPorPasillo:
    pasillo_id: UUID
    codigo: str
    nombre: str
    orden_secuencia: int
    activo: bool
    ubicaciones_total: int
    ubicaciones_activas: int
    estantes_distintos: int


@runtime_checkable
class ModuloAlmacenesPort(Protocol):
    """Contrato base reservado para repositorios y topologia de almacenes."""

    ...


@runtime_checkable
class RepositorioAlmacenesPort(Protocol):
    def obtener_por_id(
        self, almacen_id: UUID, incluir_eliminados: bool = False
    ) -> Almacen | None: ...

    def obtener_por_codigo(
        self, codigo: str, incluir_eliminados: bool = False
    ) -> Almacen | None: ...

    def listar_paginado(
        self, filtros: FiltrosAlmacenes, paginacion: Paginacion
    ) -> ResultadoPaginado[Almacen]: ...

    def existe_codigo(self, codigo: str, excluir_id: UUID | None = None) -> bool: ...

    def contar_pasillos(self, almacen_id: UUID, solo_activos: bool = False) -> int: ...

    def contar_ubicaciones(self, almacen_id: UUID, solo_activas: bool = False) -> int: ...

    def contar_pasillos_por_almacenes(
        self, almacen_ids: tuple[UUID, ...]
    ) -> dict[UUID, int]: ...

    def contar_ubicaciones_por_almacenes(
        self, almacen_ids: tuple[UUID, ...]
    ) -> dict[UUID, int]: ...

    def obtener_codigos_por_ids(
        self, almacen_ids: tuple[UUID, ...]
    ) -> dict[UUID, str]: ...

    def obtener_distribucion_pasillos(
        self, almacen_id: UUID
    ) -> tuple[ConteoPorPasillo, ...]: ...

    def obtener_estantes_distintos(self, almacen_id: UUID) -> tuple[str, ...]: ...

    def obtener_niveles_distintos(self, almacen_id: UUID) -> tuple[int, ...]: ...

    def guardar(self, almacen: Almacen) -> Almacen: ...

    def eliminar_logico(
        self, almacen_id: UUID, usuario_id: UUID | None = None
    ) -> bool: ...


@runtime_checkable
class RepositorioPasillosPort(Protocol):
    def obtener_por_id(
        self, pasillo_id: UUID, incluir_eliminados: bool = False
    ) -> Pasillo | None: ...

    def listar_por_almacen(
        self, almacen_id: UUID, solo_activos: bool | None = None
    ) -> tuple[Pasillo, ...]: ...

    def existe_codigo_en_almacen(
        self, almacen_id: UUID, codigo: str, excluir_id: UUID | None = None
    ) -> bool: ...

    def contar_ubicaciones(self, pasillo_id: UUID, solo_activas: bool = False) -> int: ...

    def contar_ubicaciones_por_pasillos(
        self, pasillo_ids: tuple[UUID, ...]
    ) -> dict[UUID, int]: ...

    def obtener_codigos_por_ids(
        self, pasillo_ids: tuple[UUID, ...]
    ) -> dict[UUID, str]: ...

    def guardar(self, pasillo: Pasillo) -> Pasillo: ...

    def eliminar_logico(
        self, pasillo_id: UUID, usuario_id: UUID | None = None
    ) -> bool: ...


@runtime_checkable
class RepositorioUbicacionesPort(Protocol):
    def obtener_por_id(
        self, ubicacion_id: UUID, incluir_eliminados: bool = False
    ) -> Ubicacion | None: ...

    def listar_paginado(
        self, filtros: FiltrosUbicaciones, paginacion: Paginacion
    ) -> ResultadoPaginado[Ubicacion]: ...

    def buscar_por_codigo(
        self, codigo: str, almacen_id: UUID | None = None
    ) -> tuple[Ubicacion, ...]: ...

    def obtener_codigos_por_ids(
        self, ubicacion_ids: tuple[UUID, ...]
    ) -> dict[UUID, str]: ...

    def existe_codigo_en_almacen(
        self, almacen_id: UUID, codigo_ubicacion: str, excluir_id: UUID | None = None
    ) -> bool: ...

    def obtener_max_nivel_activo(self, almacen_id: UUID) -> int: ...

    def guardar(self, ubicacion: Ubicacion) -> Ubicacion: ...

    def eliminar_logico(
        self, ubicacion_id: UUID, usuario_id: UUID | None = None
    ) -> bool: ...


@runtime_checkable
class VerificadorOperacionesAlmacenPort(Protocol):
    """Puerto para validar restricciones de inventario/picking antes de desactivar.

    En Fase 03 el adaptador por defecto informa ausencia de modulos posteriores;
    en Fase 04 (inventario) y Fase 06 (picking) se reemplazara por consultas reales.
    """

    def tiene_operaciones_activas_almacen(
        self, almacen_id: UUID
    ) -> tuple[bool, str]: ...

    def tiene_stock_activo_pasillo(
        self, pasillo_id: UUID
    ) -> tuple[bool, str]: ...

    def tiene_stock_activo_ubicacion(
        self, ubicacion_id: UUID
    ) -> tuple[bool, str]: ...
