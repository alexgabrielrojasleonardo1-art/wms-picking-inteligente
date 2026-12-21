"""Adaptador de verificacion de salud para PostgreSQL."""

from __future__ import annotations

from django.db import DatabaseError, connections

from dominio.shared.salud import EstadoServicio


class VerificadorPostgresAdapter:
    """Verifica conectividad activa contra la base de datos relacional."""

    nombre = "postgresql"
    critico = True

    def verificar(self) -> tuple[EstadoServicio, str]:
        try:
            conexion = connections["default"]
            with conexion.cursor() as cursor:
                cursor.execute("SELECT 1;")
                cursor.fetchone()
            return EstadoServicio.OPERATIVO, f"Conectado ({conexion.vendor})"
        except DatabaseError as exc:
            return EstadoServicio.NO_DISPONIBLE, f"Error de conexion: {exc}"
        except Exception as exc:  # pragma: no cover - proteccion defensiva
            return EstadoServicio.NO_DISPONIBLE, f"Error inesperado: {exc}"
