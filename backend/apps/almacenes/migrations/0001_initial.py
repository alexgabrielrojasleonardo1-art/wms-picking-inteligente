import uuid
import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="AlmacenORM",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                (
                    "creado_en",
                    models.DateTimeField(
                        db_index=True,
                        default=django.utils.timezone.now,
                        editable=False,
                    ),
                ),
                ("actualizado_en", models.DateTimeField(auto_now=True)),
                (
                    "creado_por_id",
                    models.UUIDField(blank=True, db_index=True, null=True),
                ),
                ("actualizado_por_id", models.UUIDField(blank=True, null=True)),
                ("eliminado", models.BooleanField(db_index=True, default=False)),
                ("eliminado_en", models.DateTimeField(blank=True, null=True)),
                ("eliminado_por_id", models.UUIDField(blank=True, null=True)),
                ("nombre", models.CharField(max_length=120)),
                (
                    "codigo",
                    models.CharField(db_index=True, max_length=30, unique=True),
                ),
                ("descripcion", models.TextField(blank=True, default="")),
                ("direccion", models.CharField(blank=True, default="", max_length=255)),
                ("responsable", models.CharField(blank=True, default="", max_length=120)),
                ("observaciones", models.TextField(blank=True, default="")),
                ("num_pasillos", models.PositiveIntegerField()),
                ("num_niveles", models.PositiveIntegerField()),
                ("activo", models.BooleanField(db_index=True, default=True)),
            ],
            options={
                "verbose_name": "Almacen",
                "verbose_name_plural": "Almacenes",
                "db_table": "almacenes_almacenes",
                "ordering": ["codigo"],
            },
        ),
        migrations.AddConstraint(
            model_name="almacenorm",
            constraint=models.CheckConstraint(
                condition=models.Q(("num_pasillos__gt", 0)),
                name="chk_almacen_num_pasillos_pos",
            ),
        ),
        migrations.AddConstraint(
            model_name="almacenorm",
            constraint=models.CheckConstraint(
                condition=models.Q(("num_niveles__gt", 0)),
                name="chk_almacen_num_niveles_pos",
            ),
        ),
        migrations.CreateModel(
            name="PasilloORM",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                (
                    "creado_en",
                    models.DateTimeField(
                        db_index=True,
                        default=django.utils.timezone.now,
                        editable=False,
                    ),
                ),
                ("actualizado_en", models.DateTimeField(auto_now=True)),
                (
                    "creado_por_id",
                    models.UUIDField(blank=True, db_index=True, null=True),
                ),
                ("actualizado_por_id", models.UUIDField(blank=True, null=True)),
                ("eliminado", models.BooleanField(db_index=True, default=False)),
                ("eliminado_en", models.DateTimeField(blank=True, null=True)),
                ("eliminado_por_id", models.UUIDField(blank=True, null=True)),
                ("codigo", models.CharField(db_index=True, max_length=20)),
                ("nombre", models.CharField(blank=True, default="", max_length=120)),
                ("orden_secuencia", models.PositiveIntegerField(default=1)),
                ("activo", models.BooleanField(db_index=True, default=True)),
                (
                    "almacen",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="pasillos",
                        to="almacenes.almacenorm",
                    ),
                ),
            ],
            options={
                "verbose_name": "Pasillo",
                "verbose_name_plural": "Pasillos",
                "db_table": "almacenes_pasillos",
                "ordering": ["orden_secuencia", "codigo"],
            },
        ),
        migrations.AddConstraint(
            model_name="pasilloorm",
            constraint=models.UniqueConstraint(
                condition=models.Q(("eliminado", False)),
                fields=("almacen", "codigo"),
                name="uq_pasillo_almacen_codigo",
            ),
        ),
        migrations.AddConstraint(
            model_name="pasilloorm",
            constraint=models.CheckConstraint(
                condition=models.Q(("orden_secuencia__gt", 0)),
                name="chk_pasillo_orden_pos",
            ),
        ),
        migrations.CreateModel(
            name="UbicacionORM",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                (
                    "creado_en",
                    models.DateTimeField(
                        db_index=True,
                        default=django.utils.timezone.now,
                        editable=False,
                    ),
                ),
                ("actualizado_en", models.DateTimeField(auto_now=True)),
                (
                    "creado_por_id",
                    models.UUIDField(blank=True, db_index=True, null=True),
                ),
                ("actualizado_por_id", models.UUIDField(blank=True, null=True)),
                ("eliminado", models.BooleanField(db_index=True, default=False)),
                ("eliminado_en", models.DateTimeField(blank=True, null=True)),
                ("eliminado_por_id", models.UUIDField(blank=True, null=True)),
                ("estante", models.CharField(db_index=True, max_length=20)),
                ("nivel", models.PositiveIntegerField(db_index=True)),
                ("codigo_ubicacion", models.CharField(db_index=True, max_length=80)),
                ("activo", models.BooleanField(db_index=True, default=True)),
                (
                    "almacen",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="ubicaciones",
                        to="almacenes.almacenorm",
                    ),
                ),
                (
                    "pasillo",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="ubicaciones",
                        to="almacenes.pasilloorm",
                    ),
                ),
            ],
            options={
                "verbose_name": "Ubicacion",
                "verbose_name_plural": "Ubicaciones",
                "db_table": "almacenes_ubicaciones",
                "ordering": ["codigo_ubicacion"],
            },
        ),
        migrations.AddConstraint(
            model_name="ubicacionorm",
            constraint=models.UniqueConstraint(
                condition=models.Q(("eliminado", False)),
                fields=("almacen", "codigo_ubicacion"),
                name="uq_ubicacion_almacen_codigo",
            ),
        ),
        migrations.AddConstraint(
            model_name="ubicacionorm",
            constraint=models.CheckConstraint(
                condition=models.Q(("nivel__gt", 0)),
                name="chk_ubicacion_nivel_pos",
            ),
        ),
        migrations.AddIndex(
            model_name="ubicacionorm",
            index=models.Index(
                fields=["almacen", "pasillo", "estante", "nivel"],
                name="idx_ubicacion_topologia",
            ),
        ),
    ]
