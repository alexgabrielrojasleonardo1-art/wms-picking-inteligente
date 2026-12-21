"""Manejador global de excepciones para traducir errores de dominio a respuestas REST."""

from __future__ import annotations

from typing import Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from dominio.shared.excepciones import (
    ConflictoEstadoError,
    EntidadNoEncontradaError,
    ErrorDominio,
    PermisoDenegadoError,
    ReglaNegocioError,
    ValidacionDominioError,
)
from dominio.usuarios.excepciones import (
    CredencialesInvalidasError,
    TokenInvalidoError,
)

_MAPA_ESTADOS_DOMINIO: tuple[tuple[type[ErrorDominio], int], ...] = (
    (CredencialesInvalidasError, status.HTTP_401_UNAUTHORIZED),
    (TokenInvalidoError, status.HTTP_401_UNAUTHORIZED),
    (EntidadNoEncontradaError, status.HTTP_404_NOT_FOUND),
    (PermisoDenegadoError, status.HTTP_403_FORBIDDEN),
    (ConflictoEstadoError, status.HTTP_409_CONFLICT),
    (ValidacionDominioError, status.HTTP_400_BAD_REQUEST),
    (ReglaNegocioError, status.HTTP_422_UNPROCESSABLE_ENTITY),
)


def manejador_excepciones_api(
    exc: Exception, contexto: dict[str, Any]
) -> Response | None:
    """Convierte excepciones de dominio y de DRF en un formato uniforme de error."""
    if isinstance(exc, ErrorDominio):
        codigo_http = status.HTTP_400_BAD_REQUEST
        for clase_error, estado_http in _MAPA_ESTADOS_DOMINIO:
            if isinstance(exc, clase_error):
                codigo_http = estado_http
                break
        return Response(
            {
                "error": {
                    "codigo": exc.codigo,
                    "mensaje": exc.mensaje,
                    "detalles": exc.detalles,
                }
            },
            status=codigo_http,
        )

    respuesta = exception_handler(exc, contexto)
    if respuesta is None:
        return None

    return Response(
        {
            "error": {
                "codigo": "ERROR_SOLICITUD",
                "mensaje": "No fue posible procesar la solicitud.",
                "detalles": respuesta.data,
            }
        },
        status=respuesta.status_code,
    )
