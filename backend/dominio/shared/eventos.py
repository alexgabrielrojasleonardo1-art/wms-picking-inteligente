"""Contratos y estructura base de eventos de dominio."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol, runtime_checkable
from uuid import UUID, uuid4


@dataclass(frozen=True, kw_only=True)
class EventoDominio:
    """Representacion inmutable de un hecho relevante ocurrido en el dominio."""

    nombre: str
    agregado_id: UUID | None = None
    datos: dict[str, Any] = field(default_factory=dict)
    evento_id: UUID = field(default_factory=uuid4)
    ocurrido_en: datetime = field(default_factory=lambda: datetime.now(UTC))


@runtime_checkable
class ManejadorEventoPort(Protocol):
    """Contrato para suscriptores de eventos de dominio."""

    def __call__(self, evento: EventoDominio) -> None: ...


@runtime_checkable
class PublicadorEventosPort(Protocol):
    """Puerto de salida para publicar eventos de dominio."""

    def publicar(self, evento: EventoDominio) -> None: ...

    def publicar_lote(self, eventos: Sequence[EventoDominio]) -> None: ...
