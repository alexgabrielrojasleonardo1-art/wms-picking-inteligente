"""Modulo de dominio: Almacenes, pasillos y ubicaciones fisicas."""

from .entidades import (
    Almacen,
    Pasillo,
    Ubicacion,
    construir_codigo_ubicacion,
    normalizar_codigo_segmento,
    normalizar_codigo_ubicacion,
)
from .excepciones import (
    AlmacenDuplicadoError,
    AlmacenNoEncontradoError,
    ErrorDominioAlmacenes,
    InconsistenciaTopologiaError,
    PasilloDuplicadoError,
    PasilloNoEncontradoError,
    RestriccionDesactivacionError,
    UbicacionDuplicadaError,
    UbicacionNoEncontradaError,
    ValidacionAlmacenError,
)
from .puertos import (
    ConteoPorPasillo,
    FiltrosAlmacenes,
    FiltrosUbicaciones,
    ModuloAlmacenesPort,
    RepositorioAlmacenesPort,
    RepositorioPasillosPort,
    RepositorioUbicacionesPort,
    VerificadorOperacionesAlmacenPort,
)

__all__ = [
    "Almacen",
    "AlmacenDuplicadoError",
    "AlmacenNoEncontradoError",
    "ConteoPorPasillo",
    "ErrorDominioAlmacenes",
    "FiltrosAlmacenes",
    "FiltrosUbicaciones",
    "InconsistenciaTopologiaError",
    "ModuloAlmacenesPort",
    "Pasillo",
    "PasilloDuplicadoError",
    "PasilloNoEncontradoError",
    "RepositorioAlmacenesPort",
    "RepositorioPasillosPort",
    "RepositorioUbicacionesPort",
    "RestriccionDesactivacionError",
    "Ubicacion",
    "UbicacionDuplicadaError",
    "UbicacionNoEncontradaError",
    "ValidacionAlmacenError",
    "VerificadorOperacionesAlmacenPort",
    "construir_codigo_ubicacion",
    "normalizar_codigo_segmento",
    "normalizar_codigo_ubicacion",
]
