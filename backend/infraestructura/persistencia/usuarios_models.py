"""Modelos ORM personalizados de usuarios y roles compatibles con Django Auth."""

from __future__ import annotations

from typing import Any

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

from dominio.usuarios.entidades import RolUsuario
from dominio.usuarios.permisos import MAPA_DEFINICIONES_ROLES

from .modelos_base import ManagerTodos, ModeloBaseHexagonal, QuerySetSoftDelete


class RolORM(ModeloBaseHexagonal):
    """Catalogo persistente de roles empresariales del sistema WMS."""

    class Codigo(models.TextChoices):
        ADMINISTRADOR = RolUsuario.ADMINISTRADOR.value, "Administrador"
        SUPERVISOR = RolUsuario.SUPERVISOR.value, "Supervisor"
        OPERARIO = RolUsuario.OPERARIO.value, "Operario"

    codigo = models.CharField(
        max_length=30,
        unique=True,
        choices=Codigo.choices,
        db_index=True,
    )
    nombre = models.CharField(max_length=80)
    descripcion = models.TextField(blank=True, default="")
    permisos = models.JSONField(default=list, blank=True)
    activo = models.BooleanField(default=True, db_index=True)

    class Meta:
        app_label = "usuarios"
        db_table = "usuarios_roles"
        verbose_name = "Rol"
        verbose_name_plural = "Roles"
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.nombre} ({self.codigo})"


class UsuarioORMManager(BaseUserManager.from_queryset(QuerySetSoftDelete)):
    """Manager compatible con Django Auth y filtrado por soft delete."""

    def get_queryset(self) -> QuerySetSoftDelete:
        return super().get_queryset().filter(eliminado=False)

    def _resolver_rol(self, rol: RolORM | RolUsuario | str) -> RolORM:
        if isinstance(rol, RolORM):
            return rol
        codigo = rol.value if isinstance(rol, RolUsuario) else str(rol).upper()
        rol_existente = RolORM.objects.filter(codigo=codigo).first()
        if rol_existente is not None:
            return rol_existente
        definicion = MAPA_DEFINICIONES_ROLES.get(codigo)
        if definicion is None:
            raise ValueError(f"Rol no reconocido: {codigo}")
        rol_creado, _ = RolORM.todos_los_registros.get_or_create(
            codigo=definicion.codigo,
            defaults={
                "nombre": definicion.nombre,
                "descripcion": definicion.descripcion,
                "permisos": list(definicion.permisos),
                "activo": True,
                "eliminado": False,
            },
        )
        return rol_creado

    def create_user(
        self,
        username: str,
        correo: str,
        nombres: str,
        apellidos: str,
        password: str | None = None,
        rol: RolORM | RolUsuario | str = RolUsuario.OPERARIO,
        **extra_fields: Any,
    ) -> UsuarioORM:
        if not username:
            raise ValueError("El nombre de usuario es obligatorio.")
        if not correo:
            raise ValueError("El correo electronico es obligatorio.")

        rol_instancia = self._resolver_rol(rol)
        extra_fields.setdefault("is_active", True)
        usuario = self.model(
            username=username.strip().lower(),
            correo=self.normalize_email(correo).strip().lower(),
            nombres=" ".join(nombres.strip().split()),
            apellidos=" ".join(apellidos.strip().split()),
            rol=rol_instancia,
            **extra_fields,
        )
        if password:
            usuario.set_password(password)
        else:
            usuario.set_unusable_password()
        usuario.save(using=self._db)
        return usuario

    def create_superuser(
        self,
        username: str,
        correo: str,
        nombres: str,
        apellidos: str,
        password: str | None = None,
        **extra_fields: Any,
    ) -> UsuarioORM:
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        if not extra_fields.get("is_staff"):
            raise ValueError("Un superusuario debe tener is_staff=True.")
        if not extra_fields.get("is_superuser"):
            raise ValueError("Un superusuario debe tener is_superuser=True.")
        return self.create_user(
            username=username,
            correo=correo,
            nombres=nombres,
            apellidos=apellidos,
            password=password,
            rol=RolUsuario.ADMINISTRADOR,
            **extra_fields,
        )


class UsuarioORM(AbstractBaseUser, PermissionsMixin, ModeloBaseHexagonal):
    """Modelo de usuario personalizado compatible con Django Admin, Auth y SimpleJWT."""

    username = models.CharField(max_length=50, unique=True, db_index=True)
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    correo = models.EmailField(max_length=180, unique=True, db_index=True)
    telefono = models.CharField(max_length=25, null=True, blank=True)
    rol = models.ForeignKey(
        RolORM,
        on_delete=models.PROTECT,
        related_name="usuarios",
    )
    is_active = models.BooleanField(default=True, db_column="activo", db_index=True)
    is_staff = models.BooleanField(default=False)

    USERNAME_FIELD = "username"
    EMAIL_FIELD = "correo"
    REQUIRED_FIELDS = ["correo", "nombres", "apellidos"]

    objects = UsuarioORMManager()
    todos_los_registros = ManagerTodos()

    class Meta:
        app_label = "usuarios"
        db_table = "usuarios_usuarios"
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"
        ordering = ["-creado_en"]
        indexes = [
            models.Index(fields=["rol", "is_active"], name="idx_usuario_rol_activo"),
        ]

    def __str__(self) -> str:
        return f"{self.nombre_completo} ({self.username})"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.username:
            self.username = self.username.strip().lower()
        if self.correo:
            self.correo = self.correo.strip().lower()
        super().save(*args, **kwargs)

    @property
    def activo(self) -> bool:
        return self.is_active

    @activo.setter
    def activo(self, valor: bool) -> None:
        self.is_active = valor

    @property
    def nombre_completo(self) -> str:
        return f"{self.nombres} {self.apellidos}".strip()
