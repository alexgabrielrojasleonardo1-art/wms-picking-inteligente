"""Excepciones especificas del modulo de operarios."""

from dominio.shared.excepciones import ErrorDominio


class ErrorDominioOperarios(ErrorDominio):
    """Excepcion base para reglas del dominio de operarios."""

    codigo_por_defecto = "ERROR_OPERARIOS"
