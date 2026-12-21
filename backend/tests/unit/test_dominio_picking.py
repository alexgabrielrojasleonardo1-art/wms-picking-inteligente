"""Reglas puras de cálculo de rutas."""

from uuid import uuid4
from itertools import permutations

from dominio.picking.entidades import ParadaPlan, optimizar_ruta


def test_ruta_pondera_topologia_y_no_empeora_orden_basico() -> None:
    paradas = (
        ParadaPlan(ubicacion_id=uuid4(), codigo="P01-E10-N01", orden_pasillo=1, estante=10, nivel=1),
        ParadaPlan(ubicacion_id=uuid4(), codigo="P02-E01-N03", orden_pasillo=2, estante=1, nivel=3),
        ParadaPlan(ubicacion_id=uuid4(), codigo="P01-E02-N01", orden_pasillo=1, estante=2, nivel=1),
        ParadaPlan(ubicacion_id=uuid4(), codigo="P03-E02-N02", orden_pasillo=3, estante=2, nivel=2),
    )
    resultado = optimizar_ruta(paradas)
    assert set(x.ubicacion_id for x in resultado.paradas) == set(x.ubicacion_id for x in paradas)
    assert resultado.distancia_optimizada <= resultado.distancia_orden_basico
    assert resultado.metodo == "held_karp_exacta"


def test_ruta_exacta_coincide_con_el_minimo_de_todas_las_secuencias() -> None:
    paradas = tuple(
        ParadaPlan(ubicacion_id=uuid4(), codigo=f"P{i}", orden_pasillo=p, estante=e, nivel=n)
        for i, (p, e, n) in enumerate(((4, 2, 1), (2, 9, 1), (3, 1, 3), (1, 7, 2), (2, 3, 1)))
    )
    resultado = optimizar_ruta(paradas)
    costos = []
    from dominio.picking.entidades import distancia_almacen

    for secuencia in permutations(paradas):
        actual = (1, 1, 1)
        costo = 0
        for parada in secuencia:
            siguiente = (parada.orden_pasillo, parada.estante, parada.nivel)
            costo += distancia_almacen(actual, siguiente)
            actual = siguiente
        costos.append(costo)
    assert resultado.distancia_optimizada == min(costos)
    assert resultado.metodo == "held_karp_exacta"


def test_comparacion_operativa_reduce_recorrido_frente_al_orden_fisico() -> None:
    paradas = tuple(
        ParadaPlan(ubicacion_id=uuid4(), codigo=f"P{i}", orden_pasillo=p, estante=e, nivel=1)
        for i, (p, e) in enumerate(((1, 1), (1, 2), (2, 1), (2, 2)))
    )
    resultado = optimizar_ruta(paradas)
    assert resultado.distancia_orden_basico == 26
    assert resultado.distancia_optimizada == 24


def test_ruta_grande_declara_heuristica_y_no_empeora_base() -> None:
    paradas = tuple(
        ParadaPlan(ubicacion_id=uuid4(), codigo=f"P{i:02}", orden_pasillo=(i % 4) + 1, estante=i + 1, nivel=1)
        for i in range(13)
    )
    resultado = optimizar_ruta(paradas)
    assert resultado.metodo == "vecino_mas_cercano_2opt"
    assert resultado.distancia_optimizada <= resultado.distancia_orden_basico
