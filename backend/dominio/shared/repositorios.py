"""Puertos base de persistencia mediante typing.Protocol."""

from __future__ import annotations

from typing import Protocol, TypeVar, runtime_checkable
from uuid import UUID

from .entidades import EntidadBase

TEntidad = TypeVar("TEntidad", bound=EntidadBase)


@runtime_checkable
class RepositorioPort(Protocol[TEntidad]):
    """Contrato base para repositorios de agregados con soporte de soft delete."""

    def obtener_por_id(
        self, entidad_id: UUID, incluir_eliminados: bool = False
    ) -> TEntidad | None: ...

    def guardar(self, entidad: TEntidad) -> TEntidad: ...

    def eliminar_logico(
        self, entidad_id: UUID, usuario_id: UUID | None = None
    ) -> bool: ...
