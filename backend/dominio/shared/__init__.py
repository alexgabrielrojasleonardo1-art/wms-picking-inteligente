"""Primitivas compartidas de la capa de dominio."""

from .entidades import EntidadBase
from .eventos import EventoDominio, ManejadorEventoPort, PublicadorEventosPort
from .excepciones import (
    ConflictoEstadoError,
    EntidadNoEncontradaError,
    ErrorDominio,
    PermisoDenegadoError,
    ReglaNegocioError,
    ValidacionDominioError,
)
from .repositorios import RepositorioPort
from .salud import EstadoServicio, VerificadorDependenciaPort
from .unidad_trabajo import UnidadTrabajoPort
from .value_objects import CodigoOperativo, Paginacion, ResultadoPaginado

__all__ = [
    "CodigoOperativo",
    "ConflictoEstadoError",
    "EntidadBase",
    "EntidadNoEncontradaError",
    "ErrorDominio",
    "EstadoServicio",
    "EventoDominio",
    "ManejadorEventoPort",
    "Paginacion",
    "PermisoDenegadoError",
    "PublicadorEventosPort",
    "ReglaNegocioError",
    "RepositorioPort",
    "ResultadoPaginado",
    "UnidadTrabajoPort",
    "ValidacionDominioError",
    "VerificadorDependenciaPort",
]
