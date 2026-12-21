from decimal import Decimal
import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("almacenes", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CategoriaORM",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("creado_en", models.DateTimeField(db_index=True, default=django.utils.timezone.now, editable=False)),
                ("actualizado_en", models.DateTimeField(auto_now=True)),
                ("creado_por_id", models.UUIDField(blank=True, db_index=True, null=True)),
                ("actualizado_por_id", models.UUIDField(blank=True, null=True)),
                ("eliminado", models.BooleanField(db_index=True, default=False)),
                ("eliminado_en", models.DateTimeField(blank=True, null=True)),
                ("eliminado_por_id", models.UUIDField(blank=True, null=True)),
                ("nombre", models.CharField(max_length=120)),
                ("codigo", models.CharField(db_index=True, max_length=30, unique=True)),
                ("descripcion", models.TextField(blank=True, default="")),
                ("activo", models.BooleanField(db_index=True, default=True)),
            ],
            options={
                "verbose_name": "Categoria",
                "verbose_name_plural": "Categorias",
                "db_table": "inventario_categorias",
                "ordering": ["nombre"],
            },
        ),
        migrations.CreateModel(
            name="ProductoORM",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("creado_en", models.DateTimeField(db_index=True, default=django.utils.timezone.now, editable=False)),
                ("actualizado_en", models.DateTimeField(auto_now=True)),
                ("creado_por_id", models.UUIDField(blank=True, db_index=True, null=True)),
                ("actualizado_por_id", models.UUIDField(blank=True, null=True)),
                ("eliminado", models.BooleanField(db_index=True, default=False)),
                ("eliminado_en", models.DateTimeField(blank=True, null=True)),
                ("eliminado_por_id", models.UUIDField(blank=True, null=True)),
                ("sku", models.CharField(db_index=True, max_length=50, unique=True)),
                ("nombre", models.CharField(db_index=True, max_length=180)),
                ("unidad_medida", models.CharField(default="UN", max_length=20)),
                ("peso_kg", models.DecimalField(decimal_places=3, default=Decimal("0.000"), max_digits=10)),
                ("codigo_barras", models.CharField(blank=True, db_index=True, max_length=80, null=True)),
                ("stock_minimo", models.DecimalField(decimal_places=3, default=Decimal("0.000"), max_digits=14)),
                ("requiere_vencimiento", models.BooleanField(default=False)),
                ("activo", models.BooleanField(db_index=True, default=True)),
                ("categoria", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="productos", to="inventario.categoriaorm")),
                ("ubicacion_principal", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="productos_principales", to="almacenes.ubicacionorm")),
            ],
            options={
                "verbose_name": "Producto",
                "verbose_name_plural": "Productos",
                "db_table": "inventario_productos",
                "ordering": ["sku"],
            },
        ),
        migrations.AddConstraint(
            model_name="productoorm",
            constraint=models.CheckConstraint(condition=models.Q(("peso_kg__gte", 0)), name="chk_producto_peso_no_neg"),
        ),
        migrations.AddConstraint(
            model_name="productoorm",
            constraint=models.CheckConstraint(condition=models.Q(("stock_minimo__gte", 0)), name="chk_producto_stock_min_no_neg"),
        ),
        migrations.CreateModel(
            name="LoteORM",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("creado_en", models.DateTimeField(db_index=True, default=django.utils.timezone.now, editable=False)),
                ("actualizado_en", models.DateTimeField(auto_now=True)),
                ("creado_por_id", models.UUIDField(blank=True, db_index=True, null=True)),
                ("actualizado_por_id", models.UUIDField(blank=True, null=True)),
                ("eliminado", models.BooleanField(db_index=True, default=False)),
                ("eliminado_en", models.DateTimeField(blank=True, null=True)),
                ("eliminado_por_id", models.UUIDField(blank=True, null=True)),
                ("codigo_lote", models.CharField(db_index=True, max_length=60)),
                ("fecha_ingreso", models.DateField(db_index=True)),
                ("fecha_vencimiento", models.DateField(blank=True, db_index=True, null=True)),
                ("estado", models.CharField(choices=[("DISPONIBLE", "Disponible"), ("BLOQUEADO", "Bloqueado"), ("VENCIDO", "Vencido"), ("AGOTADO", "Agotado")], db_index=True, default="DISPONIBLE", max_length=20)),
                ("producto", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="lotes", to="inventario.productoorm")),
            ],
            options={
                "verbose_name": "Lote",
                "verbose_name_plural": "Lotes",
                "db_table": "inventario_lotes",
                "ordering": ["fecha_vencimiento", "fecha_ingreso", "codigo_lote"],
            },
        ),
        migrations.AddConstraint(
            model_name="loteorm",
            constraint=models.UniqueConstraint(condition=models.Q(("eliminado", False)), fields=("producto", "codigo_lote"), name="uq_lote_producto_codigo"),
        ),
        migrations.AddIndex(
            model_name="loteorm",
            index=models.Index(fields=["estado", "fecha_vencimiento"], name="idx_lote_estado_venc"),
        ),
        migrations.CreateModel(
            name="StockUbicacionORM",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("creado_en", models.DateTimeField(db_index=True, default=django.utils.timezone.now, editable=False)),
                ("actualizado_en", models.DateTimeField(auto_now=True)),
                ("creado_por_id", models.UUIDField(blank=True, db_index=True, null=True)),
                ("actualizado_por_id", models.UUIDField(blank=True, null=True)),
                ("eliminado", models.BooleanField(db_index=True, default=False)),
                ("eliminado_en", models.DateTimeField(blank=True, null=True)),
                ("eliminado_por_id", models.UUIDField(blank=True, null=True)),
                ("cantidad_disponible", models.DecimalField(decimal_places=3, default=Decimal("0.000"), max_digits=14)),
                ("cantidad_reservada", models.DecimalField(decimal_places=3, default=Decimal("0.000"), max_digits=14)),
                ("cantidad_bloqueada", models.DecimalField(decimal_places=3, default=Decimal("0.000"), max_digits=14)),
                ("lote", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="existencias", to="inventario.loteorm")),
                ("producto", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="existencias", to="inventario.productoorm")),
                ("ubicacion", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="existencias", to="almacenes.ubicacionorm")),
            ],
            options={
                "verbose_name": "Existencia por ubicacion",
                "verbose_name_plural": "Existencias por ubicacion",
                "db_table": "inventario_stock_ubicaciones",
            },
        ),
        migrations.AddConstraint(
            model_name="stockubicacionorm",
            constraint=models.UniqueConstraint(condition=models.Q(("eliminado", False), ("lote__isnull", False)), fields=("producto", "ubicacion", "lote"), name="uq_stock_prod_ubi_lote"),
        ),
        migrations.AddConstraint(
            model_name="stockubicacionorm",
            constraint=models.UniqueConstraint(condition=models.Q(("eliminado", False), ("lote__isnull", True)), fields=("producto", "ubicacion"), name="uq_stock_prod_ubi_sin_lote"),
        ),
        migrations.AddConstraint(
            model_name="stockubicacionorm",
            constraint=models.CheckConstraint(condition=models.Q(("cantidad_disponible__gte", 0)), name="chk_stock_disp_no_neg"),
        ),
        migrations.AddConstraint(
            model_name="stockubicacionorm",
            constraint=models.CheckConstraint(condition=models.Q(("cantidad_reservada__gte", 0)), name="chk_stock_res_no_neg"),
        ),
        migrations.AddConstraint(
            model_name="stockubicacionorm",
            constraint=models.CheckConstraint(condition=models.Q(("cantidad_bloqueada__gte", 0)), name="chk_stock_bloq_no_neg"),
        ),
        migrations.AddIndex(
            model_name="stockubicacionorm",
            index=models.Index(fields=["producto", "ubicacion"], name="idx_stock_prod_ubi"),
        ),
        migrations.AddIndex(
            model_name="stockubicacionorm",
            index=models.Index(fields=["ubicacion"], name="idx_stock_ubicacion"),
        ),
        migrations.CreateModel(
            name="MovimientoInventarioORM",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("creado_en", models.DateTimeField(db_index=True, default=django.utils.timezone.now, editable=False)),
                ("actualizado_en", models.DateTimeField(auto_now=True)),
                ("creado_por_id", models.UUIDField(blank=True, db_index=True, null=True)),
                ("actualizado_por_id", models.UUIDField(blank=True, null=True)),
                ("eliminado", models.BooleanField(db_index=True, default=False)),
                ("eliminado_en", models.DateTimeField(blank=True, null=True)),
                ("eliminado_por_id", models.UUIDField(blank=True, null=True)),
                ("tipo", models.CharField(choices=[("ENTRADA", "Entrada"), ("SALIDA", "Salida"), ("AJUSTE_POSITIVO", "Ajuste positivo"), ("AJUSTE_NEGATIVO", "Ajuste negativo"), ("TRASLADO", "Traslado")], db_index=True, max_length=24)),
                ("cantidad", models.DecimalField(decimal_places=3, max_digits=14)),
                ("fecha", models.DateTimeField(db_index=True)),
                ("motivo", models.CharField(max_length=255)),
                ("referencia_documental", models.CharField(blank=True, default="", max_length=100)),
                ("lote", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="movimientos", to="inventario.loteorm")),
                ("producto", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="movimientos", to="inventario.productoorm")),
                ("ubicacion_destino", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="movimientos_entrada", to="almacenes.ubicacionorm")),
                ("ubicacion_origen", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="movimientos_salida", to="almacenes.ubicacionorm")),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="movimientos_inventario", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "Movimiento de inventario",
                "verbose_name_plural": "Movimientos de inventario",
                "db_table": "inventario_movimientos",
                "ordering": ["-fecha", "-creado_en"],
            },
        ),
        migrations.AddConstraint(
            model_name="movimientoinventarioorm",
            constraint=models.CheckConstraint(condition=models.Q(("cantidad__gt", 0)), name="chk_movimiento_cant_pos"),
        ),
        migrations.AddIndex(
            model_name="movimientoinventarioorm",
            index=models.Index(fields=["tipo", "fecha"], name="idx_mov_tipo_fecha"),
        ),
        migrations.AddIndex(
            model_name="movimientoinventarioorm",
            index=models.Index(fields=["producto", "fecha"], name="idx_mov_prod_fecha"),
        ),
        migrations.AddIndex(
            model_name="movimientoinventarioorm",
            index=models.Index(fields=["usuario", "fecha"], name="idx_mov_usr_fecha"),
        ),
    ]
