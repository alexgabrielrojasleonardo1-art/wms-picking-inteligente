"""Modelos base ORM para UUID, auditoria y borrado logico (Soft Delete)."""

from __future__ import annotations

import uuid
from typing import Any

from django.db import models
from django.utils import timezone


class QuerySetSoftDelete(models.QuerySet):
    """QuerySet con soporte nativo para filtrado y borrado logico."""

    def activos(self) -> QuerySetSoftDelete:
        return self.filter(eliminado=False)

    def eliminados(self) -> QuerySetSoftDelete:
        return self.filter(eliminado=True)

    def eliminar_logico(self, usuario_id: uuid.UUID | None = None) -> int:
        ahora = timezone.now()
        return self.filter(eliminado=False).update(
            eliminado=True,
            eliminado_en=ahora,
            eliminado_por_id=usuario_id,
            actualizado_en=ahora,
            actualizado_por_id=usuario_id,
        )

    def restaurar(self, usuario_id: uuid.UUID | None = None) -> int:
        ahora = timezone.now()
        return self.filter(eliminado=True).update(
            eliminado=False,
            eliminado_en=None,
            eliminado_por_id=None,
            actualizado_en=ahora,
            actualizado_por_id=usuario_id,
        )


class ManagerActivos(models.Manager.from_queryset(QuerySetSoftDelete)):
    """Manager por defecto que excluye registros con borrado logico."""

    def get_queryset(self) -> QuerySetSoftDelete:
        return super().get_queryset().filter(eliminado=False)


class ManagerTodos(models.Manager.from_queryset(QuerySetSoftDelete)):
    """Manager explicito para consultar registros activos y eliminados."""


class ModeloBaseHexagonal(models.Model):
    """Base ORM abstracta con UUID, trazabilidad de auditoria y soft delete."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    creado_en = models.DateTimeField(default=timezone.now, editable=False, db_index=True)
    actualizado_en = models.DateTimeField(auto_now=True)
    creado_por_id = models.UUIDField(null=True, blank=True, db_index=True)
    actualizado_por_id = models.UUIDField(null=True, blank=True)
    eliminado = models.BooleanField(default=False, db_index=True)
    eliminado_en = models.DateTimeField(null=True, blank=True)
    eliminado_por_id = models.UUIDField(null=True, blank=True)

    objects = ManagerActivos()
    todos_los_registros = ManagerTodos()

    class Meta:
        abstract = True

    def marcar_eliminado(self, usuario_id: uuid.UUID | None = None) -> None:
        ahora = timezone.now()
        self.eliminado = True
        self.eliminado_en = ahora
        self.eliminado_por_id = usuario_id
        self.actualizado_por_id = usuario_id
        self.save(
            update_fields=[
                "eliminado",
                "eliminado_en",
                "eliminado_por_id",
                "actualizado_por_id",
                "actualizado_en",
            ]
        )

    def restaurar(self, usuario_id: uuid.UUID | None = None) -> None:
        self.eliminado = False
        self.eliminado_en = None
        self.eliminado_por_id = None
        self.actualizado_por_id = usuario_id
        self.save(
            update_fields=[
                "eliminado",
                "eliminado_en",
                "eliminado_por_id",
                "actualizado_por_id",
                "actualizado_en",
            ]
        )


class RegistroAuditoriaORM(models.Model):
    """Bitacora inmutable de eventos de auditoria sobre entidades del sistema."""

    class Accion(models.TextChoices):
        CREACION = "CREACION", "Creacion"
        ACTUALIZACION = "ACTUALIZACION", "Actualizacion"
        ELIMINACION_LOGICA = "ELIMINACION_LOGICA", "Eliminacion logica"
        RESTAURACION = "RESTAURACION", "Restauracion"
        INICIO_SESION = "INICIO_SESION", "Inicio de sesion"
        CIERRE_SESION = "CIERRE_SESION", "Cierre de sesion"
        INTENTO_FALLIDO = "INTENTO_FALLIDO", "Intento fallido de autenticacion"
        CAMBIO_ROL = "CAMBIO_ROL", "Cambio de rol"
        ACTIVACION = "ACTIVACION", "Activacion de cuenta"
        DESACTIVACION = "DESACTIVACION", "Desactivacion de cuenta"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    entidad = models.CharField(max_length=120, db_index=True)
    entidad_id = models.UUIDField(db_index=True)
    accion = models.CharField(max_length=32, choices=Accion.choices, db_index=True)
    actor_id = models.UUIDField(null=True, blank=True, db_index=True)
    datos_anteriores = models.JSONField(default=dict, blank=True)
    datos_nuevos = models.JSONField(default=dict, blank=True)
    ip_origen = models.GenericIPAddressField(null=True, blank=True)
    creado_en = models.DateTimeField(default=timezone.now, editable=False, db_index=True)

    class Meta:
        db_table = "auditoria_registros"
        verbose_name = "Registro de Auditoria"
        verbose_name_plural = "Registros de Auditoria"
        ordering = ["-creado_en"]
        indexes = [
            models.Index(fields=["entidad", "entidad_id"], name="idx_auditoria_entidad"),
        ]

    def __str__(self) -> str:
        return f"{self.accion} | {self.entidad} ({self.entidad_id})"

    @classmethod
    def registrar(
        cls,
        *,
        entidad: str,
        entidad_id: uuid.UUID,
        accion: str,
        actor_id: uuid.UUID | None = None,
        datos_anteriores: dict[str, Any] | None = None,
        datos_nuevos: dict[str, Any] | None = None,
        ip_origen: str | None = None,
    ) -> RegistroAuditoriaORM:
        return cls.objects.create(
            entidad=entidad,
            entidad_id=entidad_id,
            accion=accion,
            actor_id=actor_id,
            datos_anteriores=datos_anteriores or {},
            datos_nuevos=datos_nuevos or {},
            ip_origen=ip_origen,
        )
