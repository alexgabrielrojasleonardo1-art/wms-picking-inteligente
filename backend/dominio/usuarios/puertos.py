"""Puertos (typing.Protocol) del modulo de usuarios, roles y autenticacion."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable
from uuid import UUID

from dominio.shared.value_objects import Paginacion, ResultadoPaginado

from .entidades import Rol, RolUsuario, Usuario


@dataclass(frozen=True)
class FiltrosUsuarios:
    """Criterios desacoplados para busqueda y filtrado de usuarios."""

    busqueda: str | None = None
    nombre: str | None = None
    correo: str | None = None
    rol_codigo: RolUsuario | None = None
    activo: bool | None = None
    incluir_eliminados: bool = False


@dataclass(frozen=True)
class ParTokens:
    """Par de tokens JWT emitido por el adaptador de autenticacion."""

    access: str
    refresh: str


@runtime_checkable
class ModuloUsuariosPort(Protocol):
    """Contrato base reservado para casos de uso de usuarios y autenticacion."""

    ...


@runtime_checkable
class RepositorioRolesPort(Protocol):
    """Puerto de lectura de roles del sistema."""

    def obtener_por_id(self, rol_id: UUID) -> Rol | None: ...

    def obtener_por_codigo(self, codigo: RolUsuario) -> Rol | None: ...

    def listar(self) -> tuple[Rol, ...]: ...


@runtime_checkable
class RepositorioUsuariosPort(Protocol):
    """Puerto de persistencia para el agregado Usuario."""

    def obtener_por_id(
        self, usuario_id: UUID, incluir_eliminados: bool = False
    ) -> Usuario | None: ...

    def obtener_por_username(
        self, username: str, incluir_eliminados: bool = False
    ) -> Usuario | None: ...

    def obtener_por_correo(
        self, correo: str, incluir_eliminados: bool = False
    ) -> Usuario | None: ...

    def obtener_por_identificador(
        self, identificador: str, incluir_eliminados: bool = False
    ) -> Usuario | None: ...

    def listar_paginado(
        self, filtros: FiltrosUsuarios, paginacion: Paginacion
    ) -> ResultadoPaginado[Usuario]: ...

    def existe_username(
        self, username: str, excluir_id: UUID | None = None
    ) -> bool: ...

    def existe_correo(
        self, correo: str, excluir_id: UUID | None = None
    ) -> bool: ...

    def contar_administradores_activos(self) -> int: ...

    def guardar(
        self, usuario: Usuario, password_plana: str | None = None
    ) -> Usuario: ...

    def actualizar_ultimo_acceso(self, usuario_id: UUID) -> None: ...


@runtime_checkable
class VerificadorCredencialesPort(Protocol):
    """Puerto para verificacion segura y validacion de complejidad de contrasenas."""

    def validar_fortaleza_password(
        self, password: str, usuario_contexto: Usuario | None = None
    ) -> None: ...

    def verificar_credenciales(
        self, identificador: str, password: str
    ) -> Usuario | None: ...


@runtime_checkable
class ProveedorTokensPort(Protocol):
    """Puerto de emision, renovacion, verificacion y revocacion de tokens JWT."""

    def emitir_tokens(self, usuario_id: UUID) -> ParTokens: ...

    def renovar_tokens(self, refresh_token: str) -> tuple[ParTokens, UUID]: ...

    def verificar_token(self, token: str) -> bool: ...

    def revocar_refresh_token(self, refresh_token: str) -> UUID | None: ...


@runtime_checkable
class RegistradorAuditoriaPort(Protocol):
    """Puerto para registrar bitacora inmutable de operaciones relevantes."""

    def registrar(
        self,
        *,
        entidad: str,
        entidad_id: UUID,
        accion: str,
        actor_id: UUID | None = None,
        datos_anteriores: dict[str, Any] | None = None,
        datos_nuevos: dict[str, Any] | None = None,
        ip_origen: str | None = None,
    ) -> None: ...
