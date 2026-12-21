"""Modelos ORM para categorias, productos, lotes, existencias y movimientos."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q

from dominio.inventario.excepciones import RestriccionInventarioError
from .almacenes_models import UbicacionORM
from .modelos_base import ModeloBaseHexagonal


class CategoriaORM(ModeloBaseHexagonal):
    nombre = models.CharField(max_length=120)
    codigo = models.CharField(max_length=30, unique=True, db_index=True)
    descripcion = models.TextField(blank=True, default="")
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        app_label = "inventario"
        db_table = "inventario_categorias"
        verbose_name = "Categoria"
        verbose_name_plural = "Categorias"
        ordering = ["nombre"]

    def __str__(self) -> str:
        return f"{self.codigo} - {self.nombre}"

    def save(self, *args, **kwargs) -> None:
        if self.codigo:
            self.codigo = self.codigo.strip().upper()
        super().save(*args, **kwargs)


class ProductoORM(ModeloBaseHexagonal):
    sku = models.CharField(max_length=50, unique=True, db_index=True)
    nombre = models.CharField(max_length=180, db_index=True)
    categoria = models.ForeignKey(
        CategoriaORM,
        on_delete=models.PROTECT,
        related_name="productos",
    )
    unidad_medida = models.CharField(max_length=20, default="UN")
    peso_kg = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal("0.000"))
    codigo_barras = models.CharField(max_length=80, null=True, blank=True, db_index=True)
    ubicacion_principal = models.ForeignKey(
        UbicacionORM,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="productos_principales",
    )
    stock_minimo = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal("0.000"))
    requiere_vencimiento = models.BooleanField(default=False)
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        app_label = "inventario"
        db_table = "inventario_productos"
        verbose_name = "Producto"
        verbose_name_plural = "Productos"
        ordering = ["sku"]
        constraints = [
            models.CheckConstraint(condition=Q(peso_kg__gte=0), name="chk_producto_peso_no_neg"),
            models.CheckConstraint(condition=Q(stock_minimo__gte=0), name="chk_producto_stock_min_no_neg"),
        ]

    def __str__(self) -> str:
        return f"{self.sku} - {self.nombre}"

    def save(self, *args, **kwargs) -> None:
        if self.sku:
            self.sku = self.sku.strip().upper()
        if self.unidad_medida:
            self.unidad_medida = self.unidad_medida.strip().upper()
        super().save(*args, **kwargs)


class LoteORM(ModeloBaseHexagonal):
    class Estado(models.TextChoices):
        DISPONIBLE = "DISPONIBLE", "Disponible"
        BLOQUEADO = "BLOQUEADO", "Bloqueado"
        VENCIDO = "VENCIDO", "Vencido"
        AGOTADO = "AGOTADO", "Agotado"

    producto = models.ForeignKey(
        ProductoORM,
        on_delete=models.PROTECT,
        related_name="lotes",
    )
    codigo_lote = models.CharField(max_length=60, db_index=True)
    fecha_ingreso = models.DateField(db_index=True)
    fecha_vencimiento = models.DateField(null=True, blank=True, db_index=True)
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.DISPONIBLE,
        db_index=True,
    )

    class Meta:
        app_label = "inventario"
        db_table = "inventario_lotes"
        verbose_name = "Lote"
        verbose_name_plural = "Lotes"
        ordering = ["fecha_vencimiento", "fecha_ingreso", "codigo_lote"]
        constraints = [
            models.UniqueConstraint(
                fields=["producto", "codigo_lote"],
                condition=Q(eliminado=False),
                name="uq_lote_producto_codigo",
            ),
        ]
        indexes = [
            models.Index(fields=["estado", "fecha_vencimiento"], name="idx_lote_estado_venc"),
        ]

    def __str__(self) -> str:
        return f"{self.producto.sku} | {self.codigo_lote}"

    def save(self, *args, **kwargs) -> None:
        if self.codigo_lote:
            self.codigo_lote = self.codigo_lote.strip().upper()
        super().save(*args, **kwargs)


class StockUbicacionORM(ModeloBaseHexagonal):
    producto = models.ForeignKey(
        ProductoORM,
        on_delete=models.PROTECT,
        related_name="existencias",
    )
    ubicacion = models.ForeignKey(
        UbicacionORM,
        on_delete=models.PROTECT,
        related_name="existencias",
    )
    lote = models.ForeignKey(
        LoteORM,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="existencias",
    )
    cantidad_disponible = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal("0.000"))
    cantidad_reservada = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal("0.000"))
    cantidad_bloqueada = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal("0.000"))

    class Meta:
        app_label = "inventario"
        db_table = "inventario_stock_ubicaciones"
        verbose_name = "Existencia por ubicacion"
        verbose_name_plural = "Existencias por ubicacion"
        constraints = [
            models.UniqueConstraint(
                fields=["producto", "ubicacion", "lote"],
                condition=Q(eliminado=False, lote__isnull=False),
                name="uq_stock_prod_ubi_lote",
            ),
            models.UniqueConstraint(
                fields=["producto", "ubicacion"],
                condition=Q(eliminado=False, lote__isnull=True),
                name="uq_stock_prod_ubi_sin_lote",
            ),
            models.CheckConstraint(condition=Q(cantidad_disponible__gte=0), name="chk_stock_disp_no_neg"),
            models.CheckConstraint(condition=Q(cantidad_reservada__gte=0), name="chk_stock_res_no_neg"),
            models.CheckConstraint(condition=Q(cantidad_bloqueada__gte=0), name="chk_stock_bloq_no_neg"),
        ]
        indexes = [
            models.Index(fields=["producto", "ubicacion"], name="idx_stock_prod_ubi"),
            models.Index(fields=["ubicacion"], name="idx_stock_ubicacion"),
        ]

    def __str__(self) -> str:
        return f"{self.producto.sku} @ {self.ubicacion.codigo_ubicacion}"


class MovimientoInventarioORM(ModeloBaseHexagonal):
    class Tipo(models.TextChoices):
        ENTRADA = "ENTRADA", "Entrada"
        SALIDA = "SALIDA", "Salida"
        AJUSTE_POSITIVO = "AJUSTE_POSITIVO", "Ajuste positivo"
        AJUSTE_NEGATIVO = "AJUSTE_NEGATIVO", "Ajuste negativo"
        TRASLADO = "TRASLADO", "Traslado"

    producto = models.ForeignKey(
        ProductoORM,
        on_delete=models.PROTECT,
        related_name="movimientos",
    )
    lote = models.ForeignKey(
        LoteORM,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movimientos",
    )
    ubicacion_origen = models.ForeignKey(
        UbicacionORM,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movimientos_salida",
    )
    ubicacion_destino = models.ForeignKey(
        UbicacionORM,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movimientos_entrada",
    )
    tipo = models.CharField(max_length=24, choices=Tipo.choices, db_index=True)
    cantidad = models.DecimalField(max_digits=14, decimal_places=3)
    fecha = models.DateTimeField(db_index=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="movimientos_inventario",
    )
    motivo = models.CharField(max_length=255)
    referencia_documental = models.CharField(max_length=100, blank=True, default="")
    clave_idempotencia = models.CharField(max_length=120, null=True, blank=True)

    class Meta:
        app_label = "inventario"
        db_table = "inventario_movimientos"
        verbose_name = "Movimiento de inventario"
        verbose_name_plural = "Movimientos de inventario"
        ordering = ["-fecha", "-creado_en"]
        constraints = [
            models.CheckConstraint(condition=Q(cantidad__gt=0), name="chk_movimiento_cant_pos"),
            models.UniqueConstraint(
                fields=["usuario", "clave_idempotencia"],
                condition=Q(eliminado=False, clave_idempotencia__isnull=False),
                name="uq_mov_usuario_idempotencia",
            ),
        ]
        indexes = [
            models.Index(fields=["tipo", "fecha"], name="idx_mov_tipo_fecha"),
            models.Index(fields=["producto", "fecha"], name="idx_mov_prod_fecha"),
            models.Index(fields=["usuario", "fecha"], name="idx_mov_usr_fecha"),
        ]

    def __str__(self) -> str:
        return f"{self.tipo} | {self.producto.sku} | {self.cantidad}"

    def save(self, *args, **kwargs) -> None:
        if not self._state.adding:
            raise RestriccionInventarioError(
                "Los movimientos confirmados son inmutables y no pueden modificarse."
            )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RestriccionInventarioError(
            "Los movimientos confirmados no pueden eliminarse; registra un ajuste compensatorio."
        )

    def marcar_eliminado(self, usuario_id=None) -> None:
        raise RestriccionInventarioError(
            "Los movimientos confirmados no pueden anularse mediante borrado logico; registra un ajuste compensatorio."
        )


class RecepcionMercanciaORM(ModeloBaseHexagonal):
    class Estado(models.TextChoices):
        BORRADOR = "BORRADOR", "Borrador"
        CONFIRMADA = "CONFIRMADA", "Confirmada"

    codigo = models.CharField(max_length=40, unique=True, db_index=True)
    proveedor = models.CharField(max_length=180, blank=True, default="")
    referencia_documental = models.CharField(max_length=100, blank=True, default="")
    estado = models.CharField(max_length=16, choices=Estado.choices, default=Estado.BORRADOR, db_index=True)
    confirmada_en = models.DateTimeField(null=True, blank=True)
    confirmada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="recepciones_confirmadas",
    )

    class Meta:
        app_label = "inventario"
        db_table = "inventario_recepciones"
        ordering = ["-creado_en"]


class LineaRecepcionORM(ModeloBaseHexagonal):
    recepcion = models.ForeignKey(RecepcionMercanciaORM, on_delete=models.PROTECT, related_name="lineas")
    producto = models.ForeignKey(ProductoORM, on_delete=models.PROTECT, related_name="lineas_recepcion")
    ubicacion_destino = models.ForeignKey(UbicacionORM, on_delete=models.PROTECT, related_name="lineas_recepcion")
    lote = models.ForeignKey(LoteORM, on_delete=models.PROTECT, null=True, blank=True, related_name="lineas_recepcion")
    codigo_lote_nuevo = models.CharField(max_length=60, blank=True, default="")
    vencimiento_lote_nuevo = models.DateField(null=True, blank=True)
    cantidad_esperada = models.DecimalField(max_digits=14, decimal_places=3)
    cantidad_recibida = models.DecimalField(max_digits=14, decimal_places=3)

    class Meta:
        app_label = "inventario"
        db_table = "inventario_lineas_recepcion"
        ordering = ["creado_en"]
        constraints = [
            models.CheckConstraint(condition=Q(cantidad_esperada__gt=0), name="chk_recepcion_esperada_pos"),
            models.CheckConstraint(condition=Q(cantidad_recibida__gte=0), name="chk_recepcion_recibida_no_neg"),
            models.CheckConstraint(
                condition=Q(lote__isnull=True) | Q(codigo_lote_nuevo=""),
                name="chk_recepcion_un_lote_origen",
            ),
        ]

    @property
    def diferencia(self):
        return self.cantidad_recibida - self.cantidad_esperada
