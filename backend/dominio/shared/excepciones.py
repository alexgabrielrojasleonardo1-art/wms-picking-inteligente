"""Jerarquia de excepciones propias del dominio."""

from __future__ import annotations

from typing import Any


class ErrorDominio(Exception):
    """Excepcion base de dominio independiente de HTTP o de infraestructura."""

    codigo_por_defecto = "ERROR_DOMINIO"

    def __init__(
        self,
        mensaje: str,
        codigo: str | None = None,
        detalles: dict[str, Any] | None = None,
    ) -> None:
        self.mensaje = mensaje
        self.codigo = codigo or self.codigo_por_defecto
        self.detalles = detalles or {}
        super().__init__(mensaje)


class ValidacionDominioError(ErrorDominio):
    """Se produce cuando un invariante o dato de entrada viola el dominio."""

    codigo_por_defecto = "VALIDACION_DOMINIO"


class EntidadNoEncontradaError(ErrorDominio):
    """Se produce cuando una entidad solicitada no existe o fue eliminada."""

    codigo_por_defecto = "ENTIDAD_NO_ENCONTRADA"


class ConflictoEstadoError(ErrorDominio):
    """Se produce ante transiciones invalidas o duplicidad de estado."""

    codigo_por_defecto = "CONFLICTO_ESTADO"


class ReglaNegocioError(ErrorDominio):
    """Se produce cuando una operacion incumple una regla operativa del negocio."""

    codigo_por_defecto = "REGLA_NEGOCIO"


class PermisoDenegadoError(ErrorDominio):
    """Se produce cuando un actor carece de autorizacion de dominio."""

    codigo_por_defecto = "PERMISO_DENEGADO"
