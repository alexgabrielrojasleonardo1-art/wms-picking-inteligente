"""Puertos (typing.Protocol) del modulo de operarios."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class ModuloOperariosPort(Protocol):
    """Contrato base reservado para asignacion de carga y turnos operativos."""

    ...
