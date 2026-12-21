"""DTOs de la capa de aplicacion del modulo de usuarios, roles y autenticacion."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from dominio.usuarios.entidades import Rol, RolUsuario, Usuario

_NO_SUMINISTRADO = object()


@dataclass(frozen=True)
class RolDTO:
    """Representacion serializable de un rol."""

    id: str
    codigo: str
    nombre: str
    descripcion: str
    permisos: tuple[str, ...]
    activo: bool

    @classmethod
    def desde_entidad(cls, rol: Rol) -> RolDTO:
        return cls(
            id=str(rol.id),
            codigo=rol.codigo.value,
            nombre=rol.nombre,
            descripcion=rol.descripcion,
            permisos=rol.permisos,
            activo=rol.activo,
        )


@dataclass(frozen=True)
class UsuarioDTO:
    """Representacion segura de usuario (sin hash, contrasena ni secretos)."""

    id: str
    username: str
    nombres: str
    apellidos: str
    nombre_completo: str
    correo: str
    telefono: str | None
    rol: RolDTO
    activo: bool
    ultimo_acceso: str | None
    creado_en: str
    actualizado_en: str

    @classmethod
    def desde_entidad(cls, usuario: Usuario) -> UsuarioDTO:
        return cls(
            id=str(usuario.id),
            username=usuario.username,
            nombres=usuario.nombres,
            apellidos=usuario.apellidos,
            nombre_completo=usuario.nombre_completo,
            correo=usuario.correo,
            telefono=usuario.telefono,
            rol=RolDTO.desde_entidad(usuario.rol),
            activo=usuario.activo,
            ultimo_acceso=(
                usuario.ultimo_acceso.isoformat() if usuario.ultimo_acceso else None
            ),
            creado_en=usuario.creado_en.isoformat(),
            actualizado_en=usuario.actualizado_en.isoformat(),
        )


@dataclass(frozen=True)
class CrearUsuarioDTO:
    """Datos requeridos para registrar una nueva cuenta."""

    username: str
    nombres: str
    apellidos: str
    correo: str
    password: str
    telefono: str | None = None
    rol_codigo: RolUsuario | None = None
    rol_id: UUID | None = None
    activo: bool = True


@dataclass(frozen=True)
class ActualizarUsuarioDTO:
    """Datos editables de un usuario (sin rol ni contrasena)."""

    nombres: str | None = None
    apellidos: str | None = None
    correo: str | None = None
    telefono: str | None | object = _NO_SUMINISTRADO


@dataclass(frozen=True)
class ResultadoLoginDTO:
    """Resultado consolidado de autenticacion."""

    access: str
    refresh: str
    usuario: UsuarioDTO


@dataclass(frozen=True)
class ResultadoRenovacionDTO:
    """Resultado de rotacion segura de tokens JWT."""

    access: str
    refresh: str
