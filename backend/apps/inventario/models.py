"""Registro de modelos ORM de inventario para Django."""

from infraestructura.persistencia.inventario_models import (
    CategoriaORM,
    LineaRecepcionORM,
    LoteORM,
    MovimientoInventarioORM,
    ProductoORM,
    RecepcionMercanciaORM,
    StockUbicacionORM,
)

__all__ = [
    "CategoriaORM",
    "RecepcionMercanciaORM",
    "LineaRecepcionORM",
    "LoteORM",
    "MovimientoInventarioORM",
    "ProductoORM",
    "StockUbicacionORM",
]
