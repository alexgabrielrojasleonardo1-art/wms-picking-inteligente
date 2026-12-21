"""Utilidades de resolucion de perfiles de usuario sobre Django Auth."""

from __future__ import annotations

from typing import Any

from dominio.usuarios.entidades import RolUsuario


def obtener_rol_usuario(usuario: Any) -> RolUsuario | None:
    """Determina el rol operativo principal a partir del modelo autenticado."""
    if usuario is None or not getattr(usuario, "is_authenticated", False):
        return None
    if not getattr(usuario, "is_active", True) or getattr(usuario, "eliminado", False):
        return None

    rol_directo = getattr(usuario, "rol", None)
    if isinstance(rol_directo, RolUsuario):
        return rol_directo
    if isinstance(rol_directo, str) and rol_directo in RolUsuario._value2member_map_:
        return RolUsuario(rol_directo)

    codigo_rol = getattr(rol_directo, "codigo", None)
    if isinstance(codigo_rol, str) and codigo_rol in RolUsuario._value2member_map_:
        return RolUsuario(codigo_rol)

    if getattr(usuario, "is_superuser", False):
        return RolUsuario.ADMINISTRADOR

    nombres_grupos = set(
        usuario.groups.values_list("name", flat=True)
        if hasattr(usuario, "groups")
        else ()
    )
    for rol in (RolUsuario.ADMINISTRADOR, RolUsuario.SUPERVISOR, RolUsuario.OPERARIO):
        if rol.value in nombres_grupos:
            return rol
    return None
