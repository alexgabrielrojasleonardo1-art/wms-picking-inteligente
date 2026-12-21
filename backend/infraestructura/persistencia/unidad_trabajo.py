"""Adaptador Django de Unidad de Trabajo transaccional."""

from __future__ import annotations

from collections.abc import Callable
from types import TracebackType
from typing import Self

from django.db import transaction


class UnidadTrabajoDjango:
    """Implementacion de UnidadTrabajoPort respaldada por django.db.transaction.atomic."""

    def __init__(self) -> None:
        self._bloque_atomico: transaction.Atomic | None = None
        self._acciones_post_commit: list[Callable[[], None]] = []

    def __enter__(self) -> Self:
        self._bloque_atomico = transaction.atomic()
        self._bloque_atomico.__enter__()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._bloque_atomico is None:
            return
        try:
            self._bloque_atomico.__exit__(exc_type, exc_val, exc_tb)
            if exc_type is None and self._acciones_post_commit:
                for accion in self._acciones_post_commit:
                    transaction.on_commit(accion)
        finally:
            self._acciones_post_commit.clear()
            self._bloque_atomico = None

    def confirmar(self) -> None:
        """La confirmacion ocurre al salir sin excepciones del bloque atomico."""

    def revertir(self) -> None:
        transaction.set_rollback(True)
        self._acciones_post_commit.clear()

    def al_confirmar(self, accion: Callable[[], None]) -> None:
        """Registra una accion (ej. publicacion de eventos) para ejecutarse tras el commit."""
        self._acciones_post_commit.append(accion)
