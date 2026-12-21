"""Modelos ORM para almacenes, pasillos y ubicaciones fisicas."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from .modelos_base import ModeloBaseHexagonal


class AlmacenORM(ModeloBaseHexagonal):
    """Representacion persistente de un almacen o sede logistica."""

    nombre = models.CharField(max_length=120)
    codigo = models.CharField(max_length=30, unique=True, db_index=True)
    descripcion = models.TextField(blank=True, default="")
    direccion = models.CharField(max_length=255, blank=True, default="")
    responsable = models.CharField(max_length=120, blank=True, default="")
    observaciones = models.TextField(blank=True, default="")
    num_pasillos = models.PositiveIntegerField()
    num_niveles = models.PositiveIntegerField()
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        app_label = "almacenes"
        db_table = "almacenes_almacenes"
        verbose_name = "Almacen"
        verbose_name_plural = "Almacenes"
        ordering = ["codigo"]
        constraints = [
            models.CheckConstraint(
                condition=Q(num_pasillos__gt=0),
                name="chk_almacen_num_pasillos_pos",
            ),
            models.CheckConstraint(
                condition=Q(num_niveles__gt=0),
                name="chk_almacen_num_niveles_pos",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.codigo} - {self.nombre}"

    def save(self, *args, **kwargs) -> None:
        if self.codigo:
            self.codigo = self.codigo.strip().upper()
        super().save(*args, **kwargs)


class PasilloORM(ModeloBaseHexagonal):
    """Representacion persistente de un pasillo perteneciente a un almacen."""

    almacen = models.ForeignKey(
        AlmacenORM,
        on_delete=models.PROTECT,
        related_name="pasillos",
    )
    codigo = models.CharField(max_length=20, db_index=True)
    nombre = models.CharField(max_length=120, blank=True, default="")
    orden_secuencia = models.PositiveIntegerField(default=1)
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        app_label = "almacenes"
        db_table = "almacenes_pasillos"
        verbose_name = "Pasillo"
        verbose_name_plural = "Pasillos"
        ordering = ["orden_secuencia", "codigo"]
        constraints = [
            models.UniqueConstraint(
                fields=["almacen", "codigo"],
                condition=Q(eliminado=False),
                name="uq_pasillo_almacen_codigo",
            ),
            models.CheckConstraint(
                condition=Q(orden_secuencia__gt=0),
                name="chk_pasillo_orden_pos",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.almacen.codigo}-{self.codigo}"

    def save(self, *args, **kwargs) -> None:
        if self.codigo:
            self.codigo = self.codigo.strip().upper()
        super().save(*args, **kwargs)


class UbicacionORM(ModeloBaseHexagonal):
    """Representacion persistente de una ubicacion fisica (ALM01-P01-E01-N01)."""

    almacen = models.ForeignKey(
        AlmacenORM,
        on_delete=models.PROTECT,
        related_name="ubicaciones",
    )
    pasillo = models.ForeignKey(
        PasilloORM,
        on_delete=models.PROTECT,
        related_name="ubicaciones",
    )
    zona_operativa = models.ForeignKey(
        "ZonaOperativaORM", on_delete=models.PROTECT, related_name="ubicaciones",
        null=True, blank=True,
    )
    estante = models.CharField(max_length=20, db_index=True)
    nivel = models.PositiveIntegerField(db_index=True)
    codigo_ubicacion = models.CharField(max_length=80, db_index=True)
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        app_label = "almacenes"
        db_table = "almacenes_ubicaciones"
        verbose_name = "Ubicacion"
        verbose_name_plural = "Ubicaciones"
        ordering = ["codigo_ubicacion"]
        constraints = [
            models.UniqueConstraint(
                fields=["almacen", "codigo_ubicacion"],
                condition=Q(eliminado=False),
                name="uq_ubicacion_almacen_codigo",
            ),
            models.CheckConstraint(
                condition=Q(nivel__gt=0),
                name="chk_ubicacion_nivel_pos",
            ),
        ]
        indexes = [
            models.Index(
                fields=["almacen", "pasillo", "estante", "nivel"],
                name="idx_ubicacion_topologia",
            ),
        ]

    def __str__(self) -> str:
        return self.codigo_ubicacion

    def clean(self) -> None:
        super().clean()
        if self.pasillo_id and self.almacen_id and self.pasillo.almacen_id != self.almacen_id:
            raise ValidationError(
                "El pasillo seleccionado no pertenece al almacen indicado."
            )

    def save(self, *args, **kwargs) -> None:
        if self.estante:
            self.estante = self.estante.strip().upper()
        if self.codigo_ubicacion:
            self.codigo_ubicacion = self.codigo_ubicacion.strip().upper()
        super().save(*args, **kwargs)


class ZonaOperativaORM(ModeloBaseHexagonal):
    """Zona configurada por operación; no se crean zonas físicas por defecto."""

    almacen = models.ForeignKey(AlmacenORM, on_delete=models.PROTECT, related_name="zonas_operativas")
    codigo = models.CharField(max_length=30)
    nombre = models.CharField(max_length=120)
    activa = models.BooleanField(default=True, db_index=True)

    class Meta:
        app_label = "almacenes"
        db_table = "almacenes_zonas_operativas"
        ordering = ["codigo"]
        constraints = [models.UniqueConstraint(fields=["almacen", "codigo"], condition=Q(eliminado=False), name="uq_zona_almacen_codigo")]

    def save(self, *args, **kwargs) -> None:
        self.codigo = self.codigo.strip().upper()
        super().save(*args, **kwargs)
