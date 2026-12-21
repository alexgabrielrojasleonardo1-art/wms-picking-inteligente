"""Puerto de unidad de trabajo para coordinar atomicidad transaccional."""

from __future__ import annotations

from types import TracebackType
from typing import Protocol, Self, runtime_checkable


@runtime_checkable
class UnidadTrabajoPort(Protocol):
    """Abstraccion transaccional independiente del mecanismo de persistencia."""

    def __enter__(self) -> Self: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None: ...

    def confirmar(self) -> None: ...

    def revertir(self) -> None: ...
