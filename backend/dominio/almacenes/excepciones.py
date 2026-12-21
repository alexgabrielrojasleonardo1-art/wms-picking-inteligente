"""Excepciones especificas del modulo de almacenes y topologia fisica."""

from dominio.shared.excepciones import (
    ConflictoEstadoError,
    EntidadNoEncontradaError,
    ErrorDominio,
    ReglaNegocioError,
    ValidacionDominioError,
)


class ErrorDominioAlmacenes(ErrorDominio):
    """Excepcion base para reglas del dominio de almacenes."""

    codigo_por_defecto = "ERROR_ALMACENES"


class ValidacionAlmacenError(ValidacionDominioError):
    """Datos o dimensiones invalidas para almacen, pasillo o ubicacion."""

    codigo_por_defecto = "VALIDACION_ALMACEN"


class AlmacenNoEncontradoError(EntidadNoEncontradaError):
    """El almacen solicitado no existe o fue eliminado logicamente."""

    codigo_por_defecto = "ALMACEN_NO_ENCONTRADO"


class PasilloNoEncontradoError(EntidadNoEncontradaError):
    """El pasillo solicitado no existe o fue eliminado logicamente."""

    codigo_por_defecto = "PASILLO_NO_ENCONTRADO"


class UbicacionNoEncontradaError(EntidadNoEncontradaError):
    """La ubicacion solicitada no existe o fue eliminada logicamente."""

    codigo_por_defecto = "UBICACION_NO_ENCONTRADA"


class AlmacenDuplicadoError(ConflictoEstadoError):
    """Ya existe un almacen registrado con el mismo codigo."""

    codigo_por_defecto = "ALMACEN_DUPLICADO"


class PasilloDuplicadoError(ConflictoEstadoError):
    """Ya existe un pasillo con el mismo codigo dentro del almacen."""

    codigo_por_defecto = "PASILLO_DUPLICADO"


class UbicacionDuplicadaError(ConflictoEstadoError):
    """Ya existe una ubicacion con el mismo codigo dentro del almacen."""

    codigo_por_defecto = "UBICACION_DUPLICADA"


class InconsistenciaTopologiaError(ReglaNegocioError):
    """Referencia o dimension incompatible entre almacen, pasillo y ubicacion."""

    codigo_por_defecto = "INCONSISTENCIA_TOPOLOGIA"


class RestriccionDesactivacionError(ReglaNegocioError):
    """No es posible desactivar el registro por dependencias u operaciones activas."""

    codigo_por_defecto = "RESTRICCION_DESACTIVACION"
