"""Excepciones especificas del modulo de ordenes."""

from dominio.shared.excepciones import (
    ConflictoEstadoError,
    EntidadNoEncontradaError,
    ErrorDominio,
    ValidacionDominioError,
)


class ErrorDominioOrdenes(ErrorDominio):
    """Excepcion base para reglas del dominio de ordenes."""

    codigo_por_defecto = "ERROR_ORDENES"


class ClienteNoEncontradoError(EntidadNoEncontradaError):
    codigo_por_defecto = "CLIENTE_NO_ENCONTRADO"


class OrdenNoEncontradaError(EntidadNoEncontradaError):
    codigo_por_defecto = "ORDEN_NO_ENCONTRADA"


class OrdenDuplicadaError(ConflictoEstadoError):
    codigo_por_defecto = "ORDEN_DUPLICADA"


class ClienteDuplicadoError(ConflictoEstadoError):
    codigo_por_defecto = "CLIENTE_DUPLICADO"


class OrdenNoEditableError(ConflictoEstadoError):
    codigo_por_defecto = "ORDEN_NO_EDITABLE"


class ValidacionOrdenError(ValidacionDominioError):
    codigo_por_defecto = "VALIDACION_ORDEN"
