"""Puertos (typing.Protocol) del modulo de picking y optimizacion de rutas."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class ModuloPickingPort(Protocol):
    """Contrato base reservado para planificacion y optimizacion de recorridos."""

    ...
