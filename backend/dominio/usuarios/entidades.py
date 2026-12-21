"""Entidades puras de dominio para usuarios, roles y reglas de negocio."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
import re
from uuid import UUID

from dominio.shared.entidades import EntidadBase
from dominio.shared.eventos import EventoDominio

from .excepciones import (
    AutoOperacionNoPermitidaError,
    EscalamientoPrivilegiosError,
    UsuarioInactivoError,
    ValidacionUsuarioError,
)
from .permisos import actor_puede_gestionar_usuarios

_REGEX_USERNAME = re.compile(r"^[a-zA-Z0-9._-]{3,50}$")
_REGEX_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_REGEX_TELEFONO = re.compile(r"^[0-9+\-\s()]{7,25}$")


class RolUsuario(StrEnum):
    """Perfiles principales previstos por el sistema empresarial."""

    ADMINISTRADOR = "ADMINISTRADOR"
    SUPERVISOR = "SUPERVISOR"
    OPERARIO = "OPERARIO"


def normalizar_username(username: str) -> str:
    limpio = (username or "").strip().lower()
    if not _REGEX_USERNAME.match(limpio):
        raise ValidacionUsuarioError(
            "El nombre de usuario debe tener entre 3 y 50 caracteres y contener "
            "unicamente letras, numeros, punto, guion o guion bajo."
        )
    return limpio


def normalizar_correo(correo: str) -> str:
    limpio = (correo or "").strip().lower()
    if not limpio or len(limpio) > 180 or not _REGEX_CORREO.match(limpio):
        raise ValidacionUsuarioError("El correo electronico no tiene un formato valido.")
    return limpio


def normalizar_nombre_propio(valor: str, campo: str) -> str:
    limpio = " ".join((valor or "").strip().split())
    if len(limpio) < 2 or len(limpio) > 100:
        raise ValidacionUsuarioError(
            f"El campo {campo} debe tener entre 2 y 100 caracteres."
        )
    return limpio


def normalizar_telefono(telefono: str | None) -> str | None:
    if telefono is None:
        return None
    limpio = telefono.strip()
    if not limpio:
        return None
    if not _REGEX_TELEFONO.match(limpio):
        raise ValidacionUsuarioError(
            "El telefono debe contener entre 7 y 25 caracteres numericos o signos validos."
        )
    return limpio


@dataclass(kw_only=True)
class Rol(EntidadBase):
    """Entidad de dominio que representa un rol y sus permisos asociados."""

    codigo: RolUsuario
    nombre: str
    descripcion: str = ""
    permisos: tuple[str, ...] = ()
    activo: bool = True

    def __post_init__(self) -> None:
        if isinstance(self.codigo, str) and not isinstance(self.codigo, RolUsuario):
            self.codigo = RolUsuario(self.codigo)
        self.nombre = self.nombre.strip()
        if not self.nombre:
            raise ValidacionUsuarioError("El nombre del rol es obligatorio.")
        self.permisos = tuple(dict.fromkeys(self.permisos))

    def tiene_permiso(self, permiso: str) -> bool:
        return self.activo and permiso in self.permisos


@dataclass(kw_only=True)
class Usuario(EntidadBase):
    """Entidad de dominio pura del usuario del sistema WMS."""

    username: str
    nombres: str
    apellidos: str
    correo: str
    rol: Rol
    telefono: str | None = None
    activo: bool = True
    es_superusuario: bool = False
    ultimo_acceso: datetime | None = None

    def __post_init__(self) -> None:
        self.username = normalizar_username(self.username)
        self.nombres = normalizar_nombre_propio(self.nombres, "nombres")
        self.apellidos = normalizar_nombre_propio(self.apellidos, "apellidos")
        self.correo = normalizar_correo(self.correo)
        self.telefono = normalizar_telefono(self.telefono)

    @property
    def nombre_completo(self) -> str:
        return f"{self.nombres} {self.apellidos}".strip()

    @property
    def rol_codigo(self) -> RolUsuario:
        return self.rol.codigo

    def tiene_permiso(self, permiso: str) -> bool:
        return self.activo and not self.eliminado and self.rol.tiene_permiso(permiso)

    def validar_inicio_sesion(self) -> None:
        """Verifica que la cuenta se encuentre habilitada para autenticarse."""
        if self.eliminado or not self.activo:
            raise UsuarioInactivoError(
                mensaje="La cuenta de usuario se encuentra inactiva o deshabilitada.",
                detalles={"usuario_id": str(self.id)},
            )

    def actualizar_datos(
        self,
        *,
        nombres: str | None = None,
        apellidos: str | None = None,
        correo: str | None = None,
        telefono: str | None = ...,  # type: ignore[assignment]
        actor_id: UUID | None = None,
    ) -> None:
        """Actualiza campos editables del perfil validando invariantes de dominio."""
        if nombres is not None:
            self.nombres = normalizar_nombre_propio(nombres, "nombres")
        if apellidos is not None:
            self.apellidos = normalizar_nombre_propio(apellidos, "apellidos")
        if correo is not None:
            self.correo = normalizar_correo(correo)
        if telefono is not ...:
            self.telefono = normalizar_telefono(telefono)
        self.marcar_actualizacion(usuario_id=actor_id)
        self.registrar_evento(
            EventoDominio(
                nombre="usuario.actualizado",
                agregado_id=self.id,
                datos={"username": self.username, "correo": self.correo},
            )
        )

    def desactivar(self, actor_id: UUID) -> None:
        """Desactiva logicamente la cuenta impidiendo auto-desactivacion."""
        if actor_id == self.id:
            raise AutoOperacionNoPermitidaError(
                "No puedes desactivar tu propia cuenta de usuario."
            )
        if not self.activo:
            raise ValidacionUsuarioError("El usuario ya se encuentra inactivo.")
        self.activo = False
        self.marcar_actualizacion(usuario_id=actor_id)
        self.registrar_evento(
            EventoDominio(
                nombre="usuario.desactivado",
                agregado_id=self.id,
                datos={"username": self.username, "actor_id": str(actor_id)},
            )
        )

    def activar(self, actor_id: UUID) -> None:
        """Reactiva una cuenta previamente desactivada."""
        if self.eliminado:
            raise ValidacionUsuarioError(
                "No es posible activar un usuario eliminado logicamente."
            )
        if self.activo:
            raise ValidacionUsuarioError("El usuario ya se encuentra activo.")
        self.activo = True
        self.marcar_actualizacion(usuario_id=actor_id)
        self.registrar_evento(
            EventoDominio(
                nombre="usuario.activado",
                agregado_id=self.id,
                datos={"username": self.username, "actor_id": str(actor_id)},
            )
        )

    def asignar_rol(
        self,
        *,
        nuevo_rol: Rol,
        rol_actor: RolUsuario,
        actor_id: UUID,
    ) -> RolUsuario:
        """Asigna un nuevo rol aplicando protecciones contra escalamiento de privilegios."""
        if not actor_puede_gestionar_usuarios(rol_actor):
            raise EscalamientoPrivilegiosError(
                "Solo un administrador puede asignar o modificar roles de usuario."
            )
        if actor_id == self.id and nuevo_rol.codigo != self.rol.codigo:
            raise AutoOperacionNoPermitidaError(
                "No puedes modificar tu propio rol de usuario."
            )
        if not nuevo_rol.activo:
            raise ValidacionUsuarioError("No se puede asignar un rol inactivo.")
        rol_anterior = self.rol.codigo
        self.rol = nuevo_rol
        self.marcar_actualizacion(usuario_id=actor_id)
        self.registrar_evento(
            EventoDominio(
                nombre="usuario.rol_asignado",
                agregado_id=self.id,
                datos={
                    "username": self.username,
                    "rol_anterior": rol_anterior.value,
                    "rol_nuevo": nuevo_rol.codigo.value,
                    "actor_id": str(actor_id),
                },
            )
        )
        return rol_anterior
