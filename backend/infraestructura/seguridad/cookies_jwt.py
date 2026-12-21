"""Gestion de cookie HttpOnly para refresh token y proteccion CSRF."""

from __future__ import annotations

from django.conf import settings
from django.middleware.csrf import get_token
from rest_framework.request import Request
from rest_framework.response import Response


def establecer_cookie_refresh(response: Response, refresh_token: str) -> None:
    """Almacena el refresh token en cookie HttpOnly protegida contra acceso JS."""
    max_age = int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds())
    response.set_cookie(
        key=settings.JWT_REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=max_age,
        httponly=True,
        secure=settings.JWT_REFRESH_COOKIE_SECURE,
        samesite=settings.JWT_REFRESH_COOKIE_SAMESITE,
        path=settings.JWT_REFRESH_COOKIE_PATH,
    )


def limpiar_cookie_refresh(response: Response) -> None:
    """Elimina la cookie HttpOnly del refresh token al cerrar sesion."""
    response.delete_cookie(
        key=settings.JWT_REFRESH_COOKIE_NAME,
        path=settings.JWT_REFRESH_COOKIE_PATH,
        samesite=settings.JWT_REFRESH_COOKIE_SAMESITE,
    )


def obtener_refresh_desde_cookie(request: Request) -> str | None:
    return request.COOKIES.get(settings.JWT_REFRESH_COOKIE_NAME)


def asegurar_cookie_csrf(request: Request) -> str:
    """Garantiza que el navegador reciba la cookie csrftoken para operaciones mutativas."""
    return get_token(request._request)
