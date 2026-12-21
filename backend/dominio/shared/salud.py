"""Contratos de dominio para verificacion de salud tecnica de dependencias."""

from __future__ import annotations

from enum import StrEnum
from typing import Protocol, runtime_checkable


class EstadoServicio(StrEnum):
    """Estado operativo normalizado de un componente o dependencia."""

    OPERATIVO = "operativo"
    DEGRADADO = "degradado"
    NO_DISPONIBLE = "no_disponible"


@runtime_checkable
class VerificadorDependenciaPort(Protocol):
    """Puerto para adaptadores que inspeccionan disponibilidad de infraestructura."""

    nombre: str
    critico: bool

    def verificar(self) -> tuple[EstadoServicio, str]: ...
