"""Excepciones especificas del modulo de indicadores."""

from dominio.shared.excepciones import ErrorDominio


class ErrorDominioIndicadores(ErrorDominio):
    """Excepcion base para reglas del dominio de indicadores."""

    codigo_por_defecto = "ERROR_INDICADORES"
