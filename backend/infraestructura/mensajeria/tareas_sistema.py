"""Tareas base de infraestructura en Celery y verificacion del worker."""

from __future__ import annotations

import logging
from typing import Any

from celery import shared_task
from config.celery import app as celery_app

from dominio.shared.salud import EstadoServicio
from infraestructura.eventos.manejadores_picking import EventoPickingInvalido, procesar_evento_picking

logger = logging.getLogger(__name__)


@shared_task(name="infraestructura.verificar_latido_worker")
def verificar_latido_worker() -> dict[str, str]:
    """Tarea de verificacion basica para confirmar ejecucion del worker Celery."""
    return {"estado": "ok"}


@shared_task(
    name="infraestructura.procesar_evento_dominio",
    autoretry_for=(Exception,),
    dont_autoretry_for=(EventoPickingInvalido,),
    retry_backoff=True,
    retry_backoff_max=120,
    retry_jitter=True,
    max_retries=5,
    acks_late=True,
    reject_on_worker_lost=True,
)
def procesar_evento_dominio(evento_serializado: dict[str, Any]) -> str | dict[str, Any]:
    """Procesa eventos picking una vez; reintenta fallos transitorios."""
    nombre = evento_serializado.get("nombre", "desconocido")
    evento_id = evento_serializado.get("evento_id", "")
    if nombre in {"TareaAsignada", "TareaCompletada", "ProductoAgotado"}:
        return procesar_evento_picking(evento_serializado)
    logger.info("Evento de dominio procesado por worker: %s (%s)", nombre, evento_id)
    return str(evento_id)


class VerificadorCeleryAdapter:
    """Inspecciona si existe al menos un worker Celery activo respondiendo a ping."""

    nombre = "celery_worker"
    critico = False

    def verificar(self) -> tuple[EstadoServicio, str]:
        try:
            respuesta = celery_app.control.ping(timeout=0.8)
            if respuesta:
                cantidad = len(respuesta)
                return EstadoServicio.OPERATIVO, f"{cantidad} worker(s) activo(s)"
            return (
                EstadoServicio.DEGRADADO,
                "Sin respuesta inmediata de workers Celery (en arranque o detenido)",
            )
        except Exception as exc:
            return EstadoServicio.DEGRADADO, f"No se pudo consultar workers Celery: {exc}"
