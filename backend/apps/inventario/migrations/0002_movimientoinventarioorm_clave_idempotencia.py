from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):
    dependencies = [
        ("inventario", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="movimientoinventarioorm",
            name="clave_idempotencia",
            field=models.CharField(blank=True, max_length=120, null=True),
        ),
        migrations.AddConstraint(
            model_name="movimientoinventarioorm",
            constraint=models.UniqueConstraint(
                condition=models.Q(("clave_idempotencia__isnull", False), ("eliminado", False)),
                fields=("usuario", "clave_idempotencia"),
                name="uq_mov_usuario_idempotencia",
            ),
        ),
    ]
