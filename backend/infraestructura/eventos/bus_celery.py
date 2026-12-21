"""Adaptador para publicar eventos de dominio hacia colas Celery."""

from __future__ import annotations

from collections.abc import Sequence
import logging

from dominio.shared.eventos import EventoDominio
from infraestructura.mensajeria.tareas_sistema import procesar_evento_dominio

logger = logging.getLogger(__name__)


class PublicadorEventosCelery:
    """Despacha eventos de dominio a Celery sin acoplar el dominio al broker."""

    def publicar(self, evento: EventoDominio) -> None:
        carga = {
            "evento_id": str(evento.evento_id),
            "nombre": evento.nombre,
            "agregado_id": str(evento.agregado_id) if evento.agregado_id else None,
            "ocurrido_en": evento.ocurrido_en.isoformat(),
            "datos": evento.datos,
        }
        procesar_evento_dominio.delay(carga)
        logger.info("Evento de dominio despachado a Celery: %s", evento.nombre)

    def publicar_lote(self, eventos: Sequence[EventoDominio]) -> None:
        for evento in eventos:
            self.publicar(evento)
