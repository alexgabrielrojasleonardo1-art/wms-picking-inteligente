"""Bus de eventos en memoria para pruebas y ejecucion sincrona local."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from dominio.shared.eventos import EventoDominio, ManejadorEventoPort


class PublicadorEventosMemoria:
    """Implementacion ligera en memoria de PublicadorEventosPort."""

    def __init__(self) -> None:
        self._suscriptores: dict[str, list[ManejadorEventoPort]] = defaultdict(list)
        self.eventos_publicados: list[EventoDominio] = []

    def suscribir(self, nombre_evento: str, manejador: ManejadorEventoPort) -> None:
        self._suscriptores[nombre_evento].append(manejador)

    def publicar(self, evento: EventoDominio) -> None:
        self.eventos_publicados.append(evento)
        for manejador in self._suscriptores.get(evento.nombre, ()):
            manejador(evento)
        for manejador in self._suscriptores.get("*", ()):
            manejador(evento)

    def publicar_lote(self, eventos: Sequence[EventoDominio]) -> None:
        for evento in eventos:
            self.publicar(evento)
