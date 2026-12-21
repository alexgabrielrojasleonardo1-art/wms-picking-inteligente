from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("persistencia", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="registroauditoriaorm",
            name="accion",
            field=models.CharField(
                choices=[
                    ("CREACION", "Creacion"),
                    ("ACTUALIZACION", "Actualizacion"),
                    ("ELIMINACION_LOGICA", "Eliminacion logica"),
                    ("RESTAURACION", "Restauracion"),
                    ("INICIO_SESION", "Inicio de sesion"),
                    ("CIERRE_SESION", "Cierre de sesion"),
                    ("INTENTO_FALLIDO", "Intento fallido de autenticacion"),
                    ("CAMBIO_ROL", "Cambio de rol"),
                    ("ACTIVACION", "Activacion de cuenta"),
                    ("DESACTIVACION", "Desactivacion de cuenta"),
                ],
                db_index=True,
                max_length=32,
            ),
        ),
    ]
