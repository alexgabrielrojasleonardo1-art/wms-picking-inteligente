"""Pruebas unitarias puras de dominio para almacenes, pasillos y ubicaciones (sin BD)."""

from uuid import uuid4

import pytest

from dominio.almacenes.entidades import (
    Almacen,
    Pasillo,
    Ubicacion,
    construir_codigo_ubicacion,
)
from dominio.almacenes.excepciones import (
    InconsistenciaTopologiaError,
    ValidacionAlmacenError,
)


def test_almacen_normaliza_codigo_y_valida_dimensiones() -> None:
    almacen = Almacen(
        nombre="  Almacen Central Norte  ",
        codigo="  alm01 ",
        num_pasillos=6,
        num_niveles=4,
    )
    assert almacen.codigo == "ALM01"
    assert almacen.nombre == "Almacen Central Norte"

    with pytest.raises(ValidacionAlmacenError):
        Almacen(nombre="A", codigo="ALM02", num_pasillos=2, num_niveles=2)

    with pytest.raises(ValidacionAlmacenError):
        Almacen(nombre="Valido", codigo="ALM02", num_pasillos=0, num_niveles=2)

    with pytest.raises(ValidacionAlmacenError):
        Almacen(nombre="Valido", codigo="ALM02", num_pasillos=2, num_niveles=0)


def test_construir_codigo_ubicacion_estandarizado() -> None:
    assert construir_codigo_ubicacion("alm01", "p01", "e02", 3) == "ALM01-P01-E02-N03"
    assert construir_codigo_ubicacion("ALM02", "P10", "E05", 12) == "ALM02-P10-E05-N12"


def test_ubicacion_valida_pertenencia_almacen_pasillo_y_nivel() -> None:
    actor_id = uuid4()
    alm1 = Almacen(nombre="Almacen 1", codigo="ALM01", num_pasillos=4, num_niveles=3)
    alm2 = Almacen(nombre="Almacen 2", codigo="ALM02", num_pasillos=4, num_niveles=3)
    pas_alm2 = Pasillo(almacen_id=alm2.id, codigo="P01", orden_secuencia=1)

    ubic_inconsistente = Ubicacion(
        almacen_id=alm1.id,
        pasillo_id=pas_alm2.id,
        estante="E01",
        nivel=1,
        codigo_ubicacion="ALM01-P01-E01-N01",
    )
    with pytest.raises(InconsistenciaTopologiaError):
        ubic_inconsistente.validar_pertenencia(alm1, pas_alm2)

    pas_alm1 = Pasillo(almacen_id=alm1.id, codigo="P01", orden_secuencia=1)
    ubic_nivel_alto = Ubicacion(
        almacen_id=alm1.id,
        pasillo_id=pas_alm1.id,
        estante="E01",
        nivel=4,
        codigo_ubicacion="ALM01-P01-E01-N04",
    )
    with pytest.raises(InconsistenciaTopologiaError):
        ubic_nivel_alto.validar_pertenencia(alm1, pas_alm1)

    pas_alm1.desactivar(actor_id=actor_id)
    assert pas_alm1.activo is False
    pas_alm1.activar(actor_id=actor_id)
    assert pas_alm1.activo is True
