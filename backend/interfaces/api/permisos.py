"""Clases base de permisos por perfil y aislamiento de recursos en la API REST."""

from __future__ import annotations

from uuid import UUID

from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from dominio.usuarios.entidades import RolUsuario
from dominio.usuarios.permisos import actor_puede_acceder_recurso_operario
from infraestructura.seguridad.roles import obtener_rol_usuario


class PermisoPorRolBase(BasePermission):
    """Permiso base reutilizable que valida cuenta activa y perfil permitido."""

    roles_permitidos: tuple[RolUsuario, ...] = ()

    def has_permission(self, request: Request, view: APIView) -> bool:
        usuario = request.user
        if not usuario or not getattr(usuario, "is_authenticated", False):
            return False
        if not getattr(usuario, "is_active", False) or getattr(usuario, "eliminado", False):
            return False
        rol = obtener_rol_usuario(usuario)
        return rol is not None and rol in self.roles_permitidos


class EsAdministrador(PermisoPorRolBase):
    roles_permitidos = (RolUsuario.ADMINISTRADOR,)


class EsSupervisorOAdministrador(PermisoPorRolBase):
    roles_permitidos = (RolUsuario.ADMINISTRADOR, RolUsuario.SUPERVISOR)


class EsOperarioAutorizado(PermisoPorRolBase):
    roles_permitidos = (
        RolUsuario.ADMINISTRADOR,
        RolUsuario.SUPERVISOR,
        RolUsuario.OPERARIO,
    )


class EsAdministradorOPropietario(BasePermission):
    """Permite acceso a ADMINISTRADOR o al propietario del recurso usuario."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        usuario = request.user
        if not usuario or not getattr(usuario, "is_authenticated", False):
            return False
        if not getattr(usuario, "is_active", False) or getattr(usuario, "eliminado", False):
            return False
        rol = obtener_rol_usuario(usuario)
        if rol == RolUsuario.ADMINISTRADOR:
            return True
        objetivo = view.kwargs.get("usuario_id")
        if objetivo is None:
            return False
        try:
            return UUID(str(objetivo)) == UUID(str(usuario.id))
        except ValueError:
            return False


class EsPropietarioOperarioOSupervisor(BasePermission):
    """Aisla tareas y metricas entre operarios; reutilizable en fases posteriores."""

    def has_object_permission(self, request: Request, view: APIView, obj) -> bool:
        rol = obtener_rol_usuario(request.user)
        if rol is None:
            return False
        propietario_id = getattr(obj, "operario_id", None) or getattr(obj, "usuario_id", None)
        if propietario_id is None:
            return rol in (RolUsuario.ADMINISTRADOR, RolUsuario.SUPERVISOR)
        return actor_puede_acceder_recurso_operario(
            rol, UUID(str(request.user.id)), UUID(str(propietario_id))
        )


class TienePermisoAlmacen(BasePermission):
    """Reutiliza los permisos persistidos del rol (Fase 02) para el modulo de almacenes.

    - Lectura (GET/HEAD/OPTIONS): requiere 'almacenes.ver'.
    - Escritura (POST/PATCH/PUT/DELETE): requiere 'almacenes.gestionar'.
    """

    def has_permission(self, request: Request, view: APIView) -> bool:
        usuario = request.user
        if not usuario or not getattr(usuario, "is_authenticated", False):
            return False
        if not getattr(usuario, "is_active", False) or getattr(usuario, "eliminado", False):
            return False

        rol_orm = getattr(usuario, "rol", None)
        if rol_orm is None or not getattr(rol_orm, "activo", True):
            return False

        permisos = set(getattr(rol_orm, "permisos", ()) or ())
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return "almacenes.ver" in permisos
        return "almacenes.gestionar" in permisos


class TienePermisoInventario(BasePermission):
    """Reutiliza los permisos persistidos del rol para el modulo de inventario.

    - Lectura (GET/HEAD/OPTIONS): requiere 'inventario.ver'.
    - Escritura (POST/PATCH/PUT/DELETE): requiere 'inventario.gestionar'.
    """

    def has_permission(self, request: Request, view: APIView) -> bool:
        usuario = request.user
        if not usuario or not getattr(usuario, "is_authenticated", False):
            return False
        if not getattr(usuario, "is_active", False) or getattr(usuario, "eliminado", False):
            return False

        rol_orm = getattr(usuario, "rol", None)
        if rol_orm is None or not getattr(rol_orm, "activo", True):
            return False

        permisos = set(getattr(rol_orm, "permisos", ()) or ())
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return "inventario.ver" in permisos
        return "inventario.gestionar" in permisos


class TienePermisoOrdenes(BasePermission):
    """Autoriza consulta y gestión de órdenes usando permisos persistidos por rol."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        usuario = request.user
        if not usuario or not getattr(usuario, "is_authenticated", False):
            return False
        if not getattr(usuario, "is_active", False) or getattr(usuario, "eliminado", False):
            return False
        rol = getattr(usuario, "rol", None)
        if rol is None or not getattr(rol, "activo", True):
            return False
        permisos = set(getattr(rol, "permisos", ()) or ())
        permiso = "ordenes.ver" if request.method in ("GET", "HEAD", "OPTIONS") else "ordenes.gestionar"
        return permiso in permisos
