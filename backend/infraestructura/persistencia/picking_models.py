"""Adaptadores ORM para tareas, paradas y asignaciones de picking."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q

from .almacenes_models import UbicacionORM, ZonaOperativaORM
from .inventario_models import StockUbicacionORM
from .modelos_base import ModeloBaseHexagonal
from .ordenes_models import LineaOrdenORM, OrdenPedidoORM


class TareaPickingORM(ModeloBaseHexagonal):
    class Estado(models.TextChoices):
        ASIGNADA = "ASIGNADA", "Asignada"
        EN_CURSO = "EN_CURSO", "En curso"
        COMPLETADA = "COMPLETADA", "Completada"
        CANCELADA = "CANCELADA", "Cancelada"

    orden = models.ForeignKey(OrdenPedidoORM, on_delete=models.PROTECT, related_name="tareas_picking")
    operario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="tareas_picking")
    estado = models.CharField(max_length=16, choices=Estado.choices, default=Estado.ASIGNADA, db_index=True)
    distancia_basica_m = models.PositiveIntegerField(default=0)
    distancia_planificada_m = models.PositiveIntegerField(default=0)
    algoritmo_ruta = models.CharField(max_length=40, default="vecino_mas_cercano_2opt")
    iniciada_en = models.DateTimeField(null=True, blank=True)
    completada_en = models.DateTimeField(null=True, blank=True)
    ordenes_lote = models.ManyToManyField(
        OrdenPedidoORM, through="OrdenTareaPickingORM", related_name="tareas_lote_picking", blank=True
    )
    zona = models.ForeignKey(ZonaOperativaORM, on_delete=models.PROTECT, related_name="tareas_picking", null=True, blank=True)

    class Meta:
        app_label = "picking"
        db_table = "picking_tareas"
        ordering = ["-creado_en"]
        constraints = [
            models.UniqueConstraint(
                fields=["operario"],
                condition=Q(eliminado=False, estado__in=["ASIGNADA", "EN_CURSO"]),
                name="uq_operario_tarea_picking_activa",
            ),
            models.CheckConstraint(condition=Q(distancia_planificada_m__gte=0), name="chk_tarea_distancia_no_neg"),
        ]
        indexes = [models.Index(fields=["estado", "operario"], name="idx_tarea_operario_estado")]


class OrdenTareaPickingORM(ModeloBaseHexagonal):
    """Órdenes incluidas en una ruta/tarea compartida de batch picking."""

    tarea = models.ForeignKey(TareaPickingORM, on_delete=models.PROTECT, related_name="ordenes_asociadas")
    orden = models.ForeignKey(OrdenPedidoORM, on_delete=models.PROTECT, related_name="tareas_asociadas_picking")

    class Meta:
        app_label = "picking"
        db_table = "picking_tarea_ordenes"
        constraints = [models.UniqueConstraint(fields=["tarea", "orden"], name="uq_picking_tarea_orden")]


class ParadaPickingORM(ModeloBaseHexagonal):
    tarea = models.ForeignKey(TareaPickingORM, on_delete=models.PROTECT, related_name="paradas")
    ubicacion = models.ForeignKey(UbicacionORM, on_delete=models.PROTECT, related_name="paradas_picking")
    secuencia = models.PositiveIntegerField()
    distancia_desde_anterior_m = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = "picking"
        db_table = "picking_paradas"
        ordering = ["secuencia"]
        constraints = [
            models.UniqueConstraint(fields=["tarea", "secuencia"], condition=Q(eliminado=False), name="uq_tarea_secuencia_parada"),
            models.UniqueConstraint(fields=["tarea", "ubicacion"], condition=Q(eliminado=False), name="uq_tarea_ubicacion_parada"),
            models.CheckConstraint(condition=Q(secuencia__gt=0), name="chk_parada_secuencia_pos"),
        ]


class LineaTareaPickingORM(ModeloBaseHexagonal):
    parada = models.ForeignKey(ParadaPickingORM, on_delete=models.PROTECT, related_name="lineas")
    linea_orden = models.ForeignKey(LineaOrdenORM, on_delete=models.PROTECT, related_name="asignaciones_picking")
    stock = models.ForeignKey(StockUbicacionORM, on_delete=models.PROTECT, related_name="asignaciones_picking")
    cantidad_asignada = models.DecimalField(max_digits=14, decimal_places=3)
    cantidad_confirmada = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal("0.000"))
    confirmada = models.BooleanField(default=False)
    observacion = models.CharField(max_length=500, blank=True, default="")
    confirmada_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        app_label = "picking"
        db_table = "picking_lineas_tarea"
        ordering = ["parada__secuencia", "creado_en"]
        constraints = [
            models.UniqueConstraint(fields=["parada", "linea_orden", "stock"], condition=Q(eliminado=False), name="uq_parada_linea_stock"),
            models.CheckConstraint(condition=Q(cantidad_asignada__gt=0), name="chk_picking_asignada_pos"),
            models.CheckConstraint(condition=Q(cantidad_confirmada__gte=0), name="chk_picking_confirmada_no_neg"),
            models.CheckConstraint(condition=Q(cantidad_confirmada__lte=models.F("cantidad_asignada")), name="chk_picking_confirmada_tope"),
        ]
