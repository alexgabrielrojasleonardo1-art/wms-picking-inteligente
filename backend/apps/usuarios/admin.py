"""Registro de modelos de usuarios y roles en Django Admin."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from infraestructura.persistencia.usuarios_models import RolORM, UsuarioORM


@admin.register(RolORM)
class RolAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "activo", "creado_en")
    list_filter = ("activo",)
    search_fields = ("codigo", "nombre")
    readonly_fields = ("id", "creado_en", "actualizado_en")


@admin.register(UsuarioORM)
class UsuarioAdmin(UserAdmin):
    list_display = ("username", "nombre_completo", "correo", "rol", "is_active", "eliminado")
    list_filter = ("rol", "is_active", "is_staff", "eliminado")
    search_fields = ("username", "correo", "nombres", "apellidos")
    ordering = ("-creado_en",)
    readonly_fields = ("id", "last_login", "creado_en", "actualizado_en")

    fieldsets = (
        ("Credenciales", {"fields": ("id", "username", "password")}),
        ("Datos personales", {"fields": ("nombres", "apellidos", "correo", "telefono")}),
        ("Rol y estado", {"fields": ("rol", "is_active", "is_staff", "is_superuser")}),
        ("Auditoria y soft delete", {"fields": ("last_login", "creado_en", "actualizado_en", "eliminado", "eliminado_en")}),
        ("Permisos Django", {"fields": ("groups", "user_permissions")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "username",
                    "correo",
                    "nombres",
                    "apellidos",
                    "telefono",
                    "rol",
                    "password1",
                    "password2",
                    "is_active",
                ),
            },
        ),
    )

    def get_queryset(self, request):
        return UsuarioORM.todos_los_registros.select_related("rol").all()
