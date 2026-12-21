"""Registro de modelos ORM del modulo de almacenes para Django."""

from infraestructura.persistencia.almacenes_models import (
    AlmacenORM,
    PasilloORM,
    UbicacionORM,
    ZonaOperativaORM,
)

__all__ = ["AlmacenORM", "PasilloORM", "UbicacionORM", "ZonaOperativaORM"]
