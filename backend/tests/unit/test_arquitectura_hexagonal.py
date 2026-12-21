"""Pruebas arquitectonicas para garantizar aislamiento estricto de la capa de dominio."""

import ast
from pathlib import Path

DEPENDENCIAS_PROHIBIDAS_EN_DOMINIO = {
    "django",
    "rest_framework",
    "rest_framework_simplejwt",
    "drf_spectacular",
    "corsheaders",
    "celery",
    "redis",
    "psycopg",
    "apps",
    "infraestructura",
    "interfaces",
    "config",
}


def _extraer_raices_importacion(archivo: Path) -> set[str]:
    arbol = ast.parse(archivo.read_text(encoding="utf-8"), filename=str(archivo))
    raices: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                raices.add(alias.name.split(".")[0])
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            raices.add(nodo.module.split(".")[0])
    return raices


def test_dominio_no_importa_django_ni_infraestructura() -> None:
    ruta_dominio = Path(__file__).resolve().parents[2] / "dominio"
    archivos_python = sorted(ruta_dominio.rglob("*.py"))
    assert archivos_python, "Debe existir codigo en la capa de dominio."

    violaciones: list[str] = []
    for archivo in archivos_python:
        raices = _extraer_raices_importacion(archivo)
        prohibidas = raices.intersection(DEPENDENCIAS_PROHIBIDAS_EN_DOMINIO)
        if prohibidas:
            violaciones.append(f"{archivo}: {sorted(prohibidas)}")

    assert not violaciones, (
        "La capa de dominio tiene importaciones acopladas prohibidas:\n"
        + "\n".join(violaciones)
    )
