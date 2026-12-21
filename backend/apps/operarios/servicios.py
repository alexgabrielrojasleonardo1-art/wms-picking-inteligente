"""Servicios de aplicacion reservados para el modulo de operarios."""

from apps.shared.servicios import ServicioAplicacionBase


class ServicioOperarios(ServicioAplicacionBase):
    """Coordinador base de casos de uso de operarios y turnos."""
