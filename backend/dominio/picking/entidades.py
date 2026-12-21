"""Heurística explicable de rutas de picking sobre coordenadas del almacén."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from dominio.shared.excepciones import ValidacionDominioError


@dataclass(frozen=True, kw_only=True)
class ParadaPlan:
    ubicacion_id: UUID
    codigo: str
    orden_pasillo: int
    estante: int
    nivel: int


@dataclass(frozen=True, kw_only=True)
class ResultadoRuta:
    paradas: tuple[ParadaPlan, ...]
    distancia_orden_basico: int
    distancia_optimizada: int
    metodo: str = "vecino_mas_cercano_2opt"


def distancia_almacen(origen: tuple[int, int, int], destino: tuple[int, int, int]) -> int:
    """Distancia ponderada en metros: pasillo 20 m, estante 2 m, nivel 1 m."""
    return (
        abs(origen[0] - destino[0]) * 20
        + abs(origen[1] - destino[1]) * 2
        + abs(origen[2] - destino[2])
    )


def _distancia_ruta(paradas: tuple[ParadaPlan, ...]) -> int:
    posicion = (1, 1, 1)
    total = 0
    for parada in paradas:
        siguiente = (parada.orden_pasillo, parada.estante, parada.nivel)
        total += distancia_almacen(posicion, siguiente)
        posicion = siguiente
    return total


def optimizar_ruta(paradas: tuple[ParadaPlan, ...]) -> ResultadoRuta:
    """Resuelve exactamente rutas pequeñas; en rutas grandes usa vecino+2-opt.

    La distancia representa un modelo ponderado de coordenadas, no una medición
    de pasillos transitables. Para <= 12 paradas Held–Karp prueba todas las
    permutaciones equivalentes y garantiza el mínimo bajo ese modelo.
    """
    if any(p.orden_pasillo < 1 or p.estante < 1 or p.nivel < 1 for p in paradas):
        raise ValidacionDominioError("Las coordenadas físicas de una parada deben ser positivas.")
    if len({p.ubicacion_id for p in paradas}) != len(paradas):
        raise ValidacionDominioError("La ruta no puede incluir ubicaciones repetidas.")

    basica = tuple(sorted(paradas, key=lambda p: (p.orden_pasillo, p.estante, p.nivel, p.codigo)))
    if len(paradas) <= 12:
        ruta = _ruta_exacta(basica)
        return ResultadoRuta(
            paradas=ruta,
            distancia_orden_basico=_distancia_ruta(basica),
            distancia_optimizada=_distancia_ruta(ruta),
            metodo="held_karp_exacta",
        )

    sin_visitar = list(paradas)
    posicion = (1, 1, 1)
    cercana: list[ParadaPlan] = []
    while sin_visitar:
        siguiente = min(
            sin_visitar,
            key=lambda p: (
                distancia_almacen(posicion, (p.orden_pasillo, p.estante, p.nivel)),
                p.codigo,
            ),
        )
        cercana.append(siguiente)
        sin_visitar.remove(siguiente)
        posicion = (siguiente.orden_pasillo, siguiente.estante, siguiente.nivel)

    ruta = cercana
    cambio = True
    while cambio and len(ruta) >= 4:
        cambio = False
        for inicio in range(len(ruta) - 2):
            for fin in range(inicio + 2, len(ruta)):
                candidata = ruta[:inicio] + list(reversed(ruta[inicio:fin + 1])) + ruta[fin + 1:]
                if _distancia_ruta(tuple(candidata)) < _distancia_ruta(tuple(ruta)):
                    ruta = candidata
                    cambio = True
                    break
            if cambio:
                break

    if _distancia_ruta(basica) < _distancia_ruta(tuple(ruta)):
        ruta = list(basica)

    return ResultadoRuta(
        paradas=tuple(ruta),
        distancia_orden_basico=_distancia_ruta(basica),
        distancia_optimizada=_distancia_ruta(tuple(ruta)),
    )


def _ruta_exacta(paradas: tuple[ParadaPlan, ...]) -> tuple[ParadaPlan, ...]:
    """Held–Karp: ruta abierta desde (1,1,1), sin coste de retorno."""
    n = len(paradas)
    if n < 2:
        return paradas
    coords = [(p.orden_pasillo, p.estante, p.nivel) for p in paradas]
    # (máscara, último) -> (coste, secuencia de índices para desempate estable)
    dp: dict[tuple[int, int], tuple[int, tuple[int, ...]]] = {}
    inicio = (1, 1, 1)
    for j, coord in enumerate(coords):
        dp[(1 << j, j)] = (distancia_almacen(inicio, coord), (j,))
    for mascara in range(1, 1 << n):
        for ultimo in range(n):
            estado = dp.get((mascara, ultimo))
            if estado is None:
                continue
            coste, secuencia = estado
            for siguiente in range(n):
                bit = 1 << siguiente
                if mascara & bit:
                    continue
                candidato = (coste + distancia_almacen(coords[ultimo], coords[siguiente]), secuencia + (siguiente,))
                clave = (mascara | bit, siguiente)
                if clave not in dp or candidato < dp[clave]:
                    dp[clave] = candidato
    mejor = min(dp[((1 << n) - 1, j)] for j in range(n))
    return tuple(paradas[i] for i in mejor[1])
