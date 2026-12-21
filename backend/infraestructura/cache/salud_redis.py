"""Adaptador de verificacion de salud para Redis."""

from __future__ import annotations

from django.conf import settings
import redis

from dominio.shared.salud import EstadoServicio


class VerificadorRedisAdapter:
    """Verifica conectividad activa contra el servidor Redis configurado."""

    nombre = "redis"
    critico = True

    def __init__(self, redis_url: str | None = None) -> None:
        self._redis_url = redis_url or settings.REDIS_URL

    def verificar(self) -> tuple[EstadoServicio, str]:
        cliente = None
        try:
            cliente = redis.Redis.from_url(
                self._redis_url,
                socket_connect_timeout=1.5,
                socket_timeout=1.5,
            )
            if cliente.ping():
                return EstadoServicio.OPERATIVO, "PING PONG correcto"
            return EstadoServicio.DEGRADADO, "Redis respondio sin confirmacion PONG"
        except redis.RedisError as exc:
            return EstadoServicio.NO_DISPONIBLE, f"Error de conexion Redis: {exc}"
        except Exception as exc:  # pragma: no cover
            return EstadoServicio.NO_DISPONIBLE, f"Error inesperado Redis: {exc}"
        finally:
            if cliente is not None:
                cliente.close()
