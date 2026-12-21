from django.db import migrations

from dominio.usuarios.permisos import DEFINICIONES_ROLES


def sembrar_roles_iniciales(apps, schema_editor) -> None:
    RolORM = apps.get_model("usuarios", "RolORM")
    for definicion in DEFINICIONES_ROLES:
        RolORM.objects.update_or_create(
            codigo=definicion.codigo,
            defaults={
                "nombre": definicion.nombre,
                "descripcion": definicion.descripcion,
                "permisos": list(definicion.permisos),
                "activo": True,
                "eliminado": False,
            },
        )


def revertir_roles_iniciales(apps, schema_editor) -> None:
    # No se eliminan roles referenciados para preservar integridad referencial.
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("usuarios", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(sembrar_roles_iniciales, revertir_roles_iniciales),
    ]
