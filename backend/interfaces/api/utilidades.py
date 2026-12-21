"""Utilidades compartidas de extraccion de contexto HTTP en interfaces API."""

from __future__ import annotations

from uuid import UUID

from rest_framework.request import Request

from dominio.usuarios.entidades import Usuario
from dominio.usuarios.excepciones import UsuarioInactivoError, UsuarioNoEncontradoError
from infraestructura.persistencia.usuarios_repositorios import RepositorioUsuariosDjango


def obtener_ip_cliente(request: Request) -> str | None:
    reenviada = request.META.get("HTTP_X_FORWARDED_FOR")
    if reenviada:
        return reenviada.split(",")[0].strip()
    ip = request.META.get("REMOTE_ADDR")
    return str(ip).strip() if ip else None


def obtener_actor_dominio(request: Request) -> Usuario:
    """Convierte el usuario autenticado de Django en la entidad pura Usuario."""
    repo = RepositorioUsuariosDjango()
    usuario = repo.obtener_por_id(UUID(str(request.user.id)))
    if usuario is None:
        raise UsuarioNoEncontradoError("El usuario autenticado no existe.")
    if not usuario.activo or usuario.eliminado:
        raise UsuarioInactivoError("Tu cuenta se encuentra inactiva.")
    return usuario
