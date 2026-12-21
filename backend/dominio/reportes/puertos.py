"""Puertos (typing.Protocol) del modulo de reportes."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class ModuloReportesPort(Protocol):
    """Contrato base reservado para generacion asincrona y consulta de reportes."""

    ...
