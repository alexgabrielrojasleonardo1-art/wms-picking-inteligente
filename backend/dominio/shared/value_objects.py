"""Objetos de valor compartidos en el dominio."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

from .excepciones import ValidacionDominioError

T = TypeVar("T")


@dataclass(frozen=True)
class Paginacion:
    """Parametros validados de paginacion para consultas de repositorio."""

    pagina: int = 1
    tamano_pagina: int = 20

    def __post_init__(self) -> None:
        if self.pagina < 1:
            raise ValidacionDominioError("El numero de pagina debe ser mayor o igual a 1.")
        if not 1 <= self.tamano_pagina <= 100:
            raise ValidacionDominioError(
                "El tamano de pagina debe estar comprendido entre 1 y 100."
            )

    @property
    def desplazamiento(self) -> int:
        return (self.pagina - 1) * self.tamano_pagina


@dataclass(frozen=True)
class ResultadoPaginado(Generic[T]):
    """Contenedor inmutable de resultados paginados independiente del framework."""

    items: tuple[T, ...]
    total: int
    pagina: int
    tamano_pagina: int

    @property
    def total_paginas(self) -> int:
        if self.total == 0:
            return 0
        return (self.total + self.tamano_pagina - 1) // self.tamano_pagina


@dataclass(frozen=True)
class CodigoOperativo:
    """Identificador operativo normalizado para codigos de almacen, SKU, ordenes o zonas."""

    valor: str

    def __post_init__(self) -> None:
        normalizado = self.valor.strip().upper()
        if not normalizado or len(normalizado) > 40:
            raise ValidacionDominioError(
                "El codigo operativo debe tener entre 1 y 40 caracteres."
            )
        if not all(ch.isalnum() or ch in ("-", "_") for ch in normalizado):
            raise ValidacionDominioError(
                "El codigo operativo solo admite caracteres alfanumericos, guiones y guion bajo."
            )
        object.__setattr__(self, "valor", normalizado)
