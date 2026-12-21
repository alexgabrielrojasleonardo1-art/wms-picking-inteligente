"""Excepciones especificas del modulo de picking."""

from dominio.shared.excepciones import (
    ConflictoEstadoError,
    EntidadNoEncontradaError,
    ErrorDominio,
    ReglaNegocioError,
)


class ErrorDominioPicking(ErrorDominio):
    """Excepcion base para reglas del dominio de picking."""

    codigo_por_defecto = "ERROR_PICKING"


class TareaNoEncontradaError(EntidadNoEncontradaError):
    codigo_por_defecto = "TAREA_NO_ENCONTRADA"


class OperarioNoEncontradoError(EntidadNoEncontradaError):
    codigo_por_defecto = "OPERARIO_NO_ENCONTRADO"


class OperarioOcupadoError(ConflictoEstadoError):
    codigo_por_defecto = "OPERARIO_OCUPADO"


class TareaNoOperableError(ConflictoEstadoError):
    codigo_por_defecto = "TAREA_NO_OPERABLE"


class StockPickingInsuficienteError(ReglaNegocioError):
    codigo_por_defecto = "STOCK_PICKING_INSUFICIENTE"
