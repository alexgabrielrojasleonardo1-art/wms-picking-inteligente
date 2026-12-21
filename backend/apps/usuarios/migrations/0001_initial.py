import uuid
import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [
        migrations.CreateModel(
            name="RolORM",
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
                (
                    "codigo",
                    models.CharField(
                        choices=[
                            ("ADMINISTRADOR", "Administrador"),
                            ("SUPERVISOR", "Supervisor"),
                            ("OPERARIO", "Operario"),
                        ],
                        db_index=True,
                        max_length=30,
                        unique=True,
                    ),
                ),
                ("nombre", models.CharField(max_length=80)),
                ("descripcion", models.TextField(blank=True, default="")),
                ("permisos", models.JSONField(blank=True, default=list)),
                ("activo", models.BooleanField(db_index=True, default=True)),
            ],
            options={
                "verbose_name": "Rol",
                "verbose_name_plural": "Roles",
                "db_table": "usuarios_roles",
                "ordering": ["codigo"],
            },
        ),
        migrations.CreateModel(
            name="UsuarioORM",
            fields=[
                (
                    "password",
                    models.CharField(max_length=128, verbose_name="password"),
                ),
                (
                    "last_login",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="last login"
                    ),
                ),
                (
                    "is_superuser",
                    models.BooleanField(
                        default=False,
                        help_text="Designates that this user has all permissions without explicitly assigning them.",
                        verbose_name="superuser status",
                    ),
                ),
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
                (
                    "username",
                    models.CharField(db_index=True, max_length=50, unique=True),
                ),
                ("nombres", models.CharField(max_length=100)),
                ("apellidos", models.CharField(max_length=100)),
                (
                    "correo",
                    models.EmailField(db_index=True, max_length=180, unique=True),
                ),
                ("telefono", models.CharField(blank=True, max_length=25, null=True)),
                (
                    "is_active",
                    models.BooleanField(
                        db_column="activo", db_index=True, default=True
                    ),
                ),
                ("is_staff", models.BooleanField(default=False)),
                (
                    "groups",
                    models.ManyToManyField(
                        blank=True,
                        help_text="The groups this user belongs to. A user will get all permissions granted to each of their groups.",
                        related_name="user_set",
                        related_query_name="user",
                        to="auth.group",
                        verbose_name="groups",
                    ),
                ),
                (
                    "rol",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="usuarios",
                        to="usuarios.rolorm",
                    ),
                ),
                (
                    "user_permissions",
                    models.ManyToManyField(
                        blank=True,
                        help_text="Specific permissions for this user.",
                        related_name="user_set",
                        related_query_name="user",
                        to="auth.permission",
                        verbose_name="user permissions",
                    ),
                ),
            ],
            options={
                "verbose_name": "Usuario",
                "verbose_name_plural": "Usuarios",
                "db_table": "usuarios_usuarios",
                "ordering": ["-creado_en"],
                "indexes": [
                    models.Index(
                        fields=["rol", "is_active"], name="idx_usuario_rol_activo"
                    ),
                ],
            },
        ),
    ]
