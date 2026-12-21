"""Adaptadores ORM de clientes, ordenes de pedido y sus lineas."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q

from .almacenes_models import AlmacenORM
from .inventario_models import ProductoORM
from .modelos_base import ModeloBaseHexagonal


class ClienteORM(ModeloBaseHexagonal):
    codigo = models.CharField(max_length=40, unique=True, db_index=True)
    nombre = models.CharField(max_length=180, db_index=True)
    correo = models.EmailField(max_length=180, blank=True, default="")
    telefono = models.CharField(max_length=30, blank=True, default="")
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        app_label = "ordenes"
        db_table = "ordenes_clientes"
        ordering = ["nombre", "codigo"]

    def save(self, *args, **kwargs) -> None:
        self.codigo = self.codigo.strip().upper()
        self.nombre = " ".join(self.nombre.strip().split())
        super().save(*args, **kwargs)


class OrdenPedidoORM(ModeloBaseHexagonal):
    class Estado(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        EN_PREPARACION = "EN_PREPARACION", "En preparación"
        COMPLETADA = "COMPLETADA", "Completada"
        CANCELADA = "CANCELADA", "Cancelada"

    class Prioridad(models.TextChoices):
        BAJA = "BAJA", "Baja"
        NORMAL = "NORMAL", "Normal"
        ALTA = "ALTA", "Alta"
        URGENTE = "URGENTE", "Urgente"

    numero = models.CharField(max_length=40, unique=True, db_index=True)
    cliente = models.ForeignKey(ClienteORM, on_delete=models.PROTECT, related_name="ordenes")
    almacen = models.ForeignKey(AlmacenORM, on_delete=models.PROTECT, related_name="ordenes")
    prioridad = models.CharField(max_length=12, choices=Prioridad.choices, default=Prioridad.NORMAL, db_index=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PENDIENTE, db_index=True)
    fecha_solicitud = models.DateField(db_index=True)
    fecha_requerida = models.DateField(db_index=True)
    observaciones = models.TextField(blank=True, default="")
    creada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="ordenes_creadas")

    class Meta:
        app_label = "ordenes"
        db_table = "ordenes_pedidos"
        ordering = ["-prioridad", "fecha_requerida", "creado_en"]
        constraints = [
            models.CheckConstraint(condition=Q(fecha_requerida__gte=models.F("fecha_solicitud")), name="chk_orden_fechas_validas"),
        ]
        indexes = [
            models.Index(fields=["estado", "prioridad", "fecha_requerida"], name="idx_orden_cola_operativa"),
        ]

    def save(self, *args, **kwargs) -> None:
        self.numero = self.numero.strip().upper()
        super().save(*args, **kwargs)


class LineaOrdenORM(ModeloBaseHexagonal):
    orden = models.ForeignKey(OrdenPedidoORM, on_delete=models.PROTECT, related_name="lineas")
    producto = models.ForeignKey(ProductoORM, on_delete=models.PROTECT, related_name="lineas_orden")
    cantidad_solicitada = models.DecimalField(max_digits=14, decimal_places=3)
    cantidad_atendida = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal("0.000"))

    class Meta:
        app_label = "ordenes"
        db_table = "ordenes_lineas"
        ordering = ["creado_en"]
        constraints = [
            models.UniqueConstraint(fields=["orden", "producto"], condition=Q(eliminado=False), name="uq_orden_producto"),
            models.CheckConstraint(condition=Q(cantidad_solicitada__gt=0), name="chk_orden_cantidad_pos"),
            models.CheckConstraint(condition=Q(cantidad_atendida__gte=0), name="chk_orden_atendida_no_neg"),
            models.CheckConstraint(condition=Q(cantidad_atendida__lte=models.F("cantidad_solicitada")), name="chk_orden_atendida_tope"),
        ]


class DespachoORM(ModeloBaseHexagonal):
    class Estado(models.TextChoices):
        PREPARADO = "PREPARADO", "Preparado para salida"
        DESPACHADO = "DESPACHADO", "Despachado"

    orden = models.OneToOneField(OrdenPedidoORM, on_delete=models.PROTECT, related_name="despacho")
    numero = models.CharField(max_length=50, unique=True, db_index=True)
    estado = models.CharField(max_length=16, choices=Estado.choices, default=Estado.PREPARADO, db_index=True)
    preparado_en = models.DateTimeField()
    preparado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="despachos_preparados")
    despachado_en = models.DateTimeField(null=True, blank=True)
    despachado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="despachos_confirmados",
    )

    class Meta:
        app_label = "ordenes"
        db_table = "ordenes_despachos"
        ordering = ["-preparado_en"]
