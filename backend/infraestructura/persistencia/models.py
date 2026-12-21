"""Punto de descubrimiento de modelos ORM para Django."""

from .modelos_base import ModeloBaseHexagonal, RegistroAuditoriaORM
from django.db import models
from django.utils import timezone


class EventoPickingProcesadoORM(models.Model):
    """Inbox durable: cada evento de picking y su resultado se guardan una sola vez."""

    evento_id = models.UUIDField(unique=True)
    nombre = models.CharField(max_length=80, db_index=True)
    agregado_id = models.UUIDField(null=True, blank=True, db_index=True)
    carga = models.JSONField(default=dict)
    resultado = models.JSONField(default=dict)
    procesado_en = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = "persistencia_eventos_picking_procesados"
        ordering = ["-procesado_en"]

    def __str__(self) -> str:
        return f"{self.nombre}:{self.evento_id}"

__all__ = ["ModeloBaseHexagonal", "RegistroAuditoriaORM"]
