"""Modulo de dominio: Operarios, turnos, disponibilidad y asignacion de tareas."""

from .excepciones import ErrorDominioOperarios
from .puertos import ModuloOperariosPort

__all__ = ["ErrorDominioOperarios", "ModuloOperariosPort"]
