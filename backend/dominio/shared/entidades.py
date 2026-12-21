"""Entidad base de dominio con soporte de auditoria, borrado logico y eventos."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from .excepciones import ConflictoEstadoError

if TYPE_CHECKING:
    from .eventos import EventoDominio


def ahora_utc() -> datetime:
    """Retorna la marca de tiempo actual en UTC."""
    return datetime.now(UTC)


@dataclass(kw_only=True)
class EntidadBase:
    """Base pura para entidades de dominio con identidad UUID, auditoria y soft delete."""

    id: UUID = field(default_factory=uuid4)
    creado_en: datetime = field(default_factory=ahora_utc)
    actualizado_en: datetime = field(default_factory=ahora_utc)
    creado_por_id: UUID | None = None
    actualizado_por_id: UUID | None = None
    eliminado: bool = False
    eliminado_en: datetime | None = None
    eliminado_por_id: UUID | None = None
    _eventos_pendientes: list[EventoDominio] = field(
        default_factory=list, init=False, repr=False, compare=False
    )

    def marcar_actualizacion(self, usuario_id: UUID | None = None) -> None:
        """Actualiza los metadatos de modificacion de la entidad."""
        self.actualizado_en = ahora_utc()
        if usuario_id is not None:
            self.actualizado_por_id = usuario_id

    def marcar_eliminado(self, usuario_id: UUID | None = None) -> None:
        """Aplica borrado logico preservando trazabilidad de auditoria."""
        if self.eliminado:
            raise ConflictoEstadoError(
                mensaje="La entidad ya se encuentra marcada como eliminada.",
                detalles={"entidad_id": str(self.id)},
            )
        instante = ahora_utc()
        self.eliminado = True
        self.eliminado_en = instante
        self.eliminado_por_id = usuario_id
        self.actualizado_en = instante
        if usuario_id is not None:
            self.actualizado_por_id = usuario_id

    def restaurar(self, usuario_id: UUID | None = None) -> None:
        """Revierte un borrado logico previo."""
        if not self.eliminado:
            raise ConflictoEstadoError(
                mensaje="La entidad no se encuentra eliminada.",
                detalles={"entidad_id": str(self.id)},
            )
        self.eliminado = False
        self.eliminado_en = None
        self.eliminado_por_id = None
        self.marcar_actualizacion(usuario_id=usuario_id)

    def registrar_evento(self, evento: EventoDominio) -> None:
        """Encola un evento de dominio para publicarlo al confirmar la transaccion."""
        self._eventos_pendientes.append(evento)

    def extraer_eventos(self) -> tuple[EventoDominio, ...]:
        """Retorna y limpia los eventos de dominio pendientes de la entidad."""
        eventos = tuple(self._eventos_pendientes)
        self._eventos_pendientes.clear()
        return eventos
