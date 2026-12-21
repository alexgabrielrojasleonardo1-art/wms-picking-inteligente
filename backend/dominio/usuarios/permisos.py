"""Catalogo puro de permisos y reglas de autorizacion por rol."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

if TYPE_CHECKING:
    from .entidades import RolUsuario


@dataclass(frozen=True)
class DefinicionRol:
    """Definicion canonica de un rol empresarial del sistema WMS."""

    codigo: str
    nombre: str
    descripcion: str
    permisos: tuple[str, ...]


PERMISOS_ADMINISTRADOR: tuple[str, ...] = (
    "usuarios.ver",
    "usuarios.crear",
    "usuarios.editar",
    "usuarios.activar_desactivar",
    "roles.ver",
    "roles.asignar",
    "almacenes.ver",
    "almacenes.gestionar",
    "inventario.ver",
    "inventario.gestionar",
    "ordenes.ver",
    "ordenes.gestionar",
    "picking.ver",
    "picking.gestionar",
    "operarios.ver",
    "operarios.gestionar",
    "indicadores.ver",
    "reportes.ver",
    "reportes.generar",
    "perfil.ver",
)

PERMISOS_SUPERVISOR: tuple[str, ...] = (
    "almacenes.ver",
    "inventario.ver",
    "ordenes.ver",
    "ordenes.gestionar",
    "picking.ver",
    "picking.gestionar",
    "operarios.ver",
    "indicadores.ver",
    "reportes.ver",
    "reportes.generar",
    "perfil.ver",
)

PERMISOS_OPERARIO: tuple[str, ...] = (
    "picking.propias",
    "indicadores.propios",
    "perfil.ver",
)

DEFINICIONES_ROLES: tuple[DefinicionRol, ...] = (
    DefinicionRol(
        codigo="ADMINISTRADOR",
        nombre="Administrador",
        descripcion=(
            "Acceso total al sistema. Gestiona usuarios, roles, almacenes "
            "y configuracion operativa."
        ),
        permisos=PERMISOS_ADMINISTRADOR,
    ),
    DefinicionRol(
        codigo="SUPERVISOR",
        nombre="Supervisor",
        descripcion=(
            "Supervisa operaciones de almacen, inventario, ordenes, asignacion "
            "de picking, operarios e indicadores. Sin administracion de usuarios."
        ),
        permisos=PERMISOS_SUPERVISOR,
    ),
    DefinicionRol(
        codigo="OPERARIO",
        nombre="Operario",
        descripcion=(
            "Ejecuta exclusivamente sus tareas asignadas de picking, confirma "
            "cantidades, reporta incidencias y consulta su propia productividad."
        ),
        permisos=PERMISOS_OPERARIO,
    ),
)

MAPA_DEFINICIONES_ROLES: dict[str, DefinicionRol] = {
    definicion.codigo: definicion for definicion in DEFINICIONES_ROLES
}


def actor_puede_gestionar_usuarios(rol_actor: RolUsuario | str) -> bool:
    """Solo el perfil ADMINISTRADOR puede administrar cuentas y roles."""
    return str(rol_actor) == "ADMINISTRADOR"


def actor_puede_consultar_usuario(
    rol_actor: RolUsuario | str,
    actor_id: UUID,
    objetivo_id: UUID,
) -> bool:
    """Administrador consulta cualquier cuenta; otros perfiles solo la propia."""
    if str(rol_actor) == "ADMINISTRADOR":
        return True
    return actor_id == objetivo_id


def actor_puede_acceder_recurso_operario(
    rol_actor: RolUsuario | str,
    actor_id: UUID,
    propietario_operario_id: UUID,
) -> bool:
    """Regla reutilizable para aislar tareas y metricas entre operarios."""
    if str(rol_actor) in ("ADMINISTRADOR", "SUPERVISOR"):
        return True
    return str(rol_actor) == "OPERARIO" and actor_id == propietario_operario_id
