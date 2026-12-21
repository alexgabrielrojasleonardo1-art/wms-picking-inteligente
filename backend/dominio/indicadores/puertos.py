"""Puertos (typing.Protocol) del modulo de indicadores."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class ModuloIndicadoresPort(Protocol):
    """Contrato base reservado para calculo de productividad y metricas de picking."""

    ...
