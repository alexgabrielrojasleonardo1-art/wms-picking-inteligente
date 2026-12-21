"""Excepciones especificas del modulo de reportes."""

from dominio.shared.excepciones import ErrorDominio


class ErrorDominioReportes(ErrorDominio):
    """Excepcion base para reglas del dominio de reportes."""

    codigo_por_defecto = "ERROR_REPORTES"
