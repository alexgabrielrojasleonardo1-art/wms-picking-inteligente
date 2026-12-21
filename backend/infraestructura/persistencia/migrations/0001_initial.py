import uuid
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="RegistroAuditoriaORM",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("entidad", models.CharField(db_index=True, max_length=120)),
                ("entidad_id", models.UUIDField(db_index=True)),
                (
                    "accion",
                    models.CharField(
                        choices=[
                            ("CREACION", "Creacion"),
                            ("ACTUALIZACION", "Actualizacion"),
                            ("ELIMINACION_LOGICA", "Eliminacion logica"),
                            ("RESTAURACION", "Restauracion"),
                        ],
                        db_index=True,
                        max_length=32,
                    ),
                ),
                ("actor_id", models.UUIDField(blank=True, db_index=True, null=True)),
                ("datos_anteriores", models.JSONField(blank=True, default=dict)),
                ("datos_nuevos", models.JSONField(blank=True, default=dict)),
                ("ip_origen", models.GenericIPAddressField(blank=True, null=True)),
                (
                    "creado_en",
                    models.DateTimeField(
                        db_index=True, default=django.utils.timezone.now, editable=False
                    ),
                ),
            ],
            options={
                "verbose_name": "Registro de Auditoria",
                "verbose_name_plural": "Registros de Auditoria",
                "db_table": "auditoria_registros",
                "ordering": ["-creado_en"],
            },
        ),
        migrations.AddIndex(
            model_name="registroauditoriaorm",
            index=models.Index(fields=["entidad", "entidad_id"], name="idx_auditoria_entidad"),
        ),
    ]
