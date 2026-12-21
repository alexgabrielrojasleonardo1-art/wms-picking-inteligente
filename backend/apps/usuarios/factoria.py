"""Fabrica de composicion de dependencias para el modulo de usuarios."""

from __future__ import annotations

from apps.usuarios.servicios import AutenticacionService, RolService, UsuarioService
from infraestructura.eventos.bus_celery import PublicadorEventosCelery
from infraestructura.persistencia.unidad_trabajo import UnidadTrabajoDjango
from infraestructura.persistencia.usuarios_repositorios import (
    RegistradorAuditoriaDjango,
    RepositorioRolesDjango,
    RepositorioUsuariosDjango,
)
from infraestructura.seguridad.autenticacion_jwt import (
    ProveedorTokensSimpleJWT,
    VerificadorCredencialesDjango,
)


def _publicador_seguro():
    """Publica eventos via Celery si esta disponible sin romper peticiones ante broker caido."""
    return _PublicadorEventosResiliente(PublicadorEventosCelery())


class _PublicadorEventosResiliente:
    def __init__(self, delegado) -> None:
        self._delegado = delegado

    def publicar(self, evento) -> None:
        try:
            self._delegado.publicar(evento)
        except Exception:
            # La auditoria relacional ya persistio la traza; evitar fallos 500 por broker temporal.
            pass

    def publicar_lote(self, eventos) -> None:
        for evento in eventos:
            self.publicar(evento)


def construir_usuario_service() -> UsuarioService:
    return UsuarioService(
        repo_usuarios=RepositorioUsuariosDjango(),
        repo_roles=RepositorioRolesDjango(),
        verificador_credenciales=VerificadorCredencialesDjango(),
        registrador_auditoria=RegistradorAuditoriaDjango(),
        unidad_trabajo=UnidadTrabajoDjango(),
        publicador_eventos=_publicador_seguro(),
    )


def construir_rol_service() -> RolService:
    return RolService(
        repo_roles=RepositorioRolesDjango(),
        repo_usuarios=RepositorioUsuariosDjango(),
        registrador_auditoria=RegistradorAuditoriaDjango(),
        unidad_trabajo=UnidadTrabajoDjango(),
        publicador_eventos=_publicador_seguro(),
    )


def construir_autenticacion_service() -> AutenticacionService:
    return AutenticacionService(
        repo_usuarios=RepositorioUsuariosDjango(),
        verificador_credenciales=VerificadorCredencialesDjango(),
        proveedor_tokens=ProveedorTokensSimpleJWT(),
        registrador_auditoria=RegistradorAuditoriaDjango(),
        publicador_eventos=_publicador_seguro(),
    )
