"""Puertos (typing.Protocol) del modulo de ordenes."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class ModuloOrdenesPort(Protocol):
    """Contrato base reservado para gestion de pedidos y priorizacion."""

    ...
