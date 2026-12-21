"""Vistas delgadas del sistema delegando la logica a la capa de aplicacion."""

from __future__ import annotations

from dataclasses import asdict

from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.shared.servicios import (
    ConsultarModulosSistemaService,
    VerificarSaludSistemaService,
)
from dominio.shared.salud import EstadoServicio
from infraestructura.cache.salud_redis import VerificadorRedisAdapter
from infraestructura.mensajeria.tareas_sistema import VerificadorCeleryAdapter
from infraestructura.persistencia.salud_db import VerificadorPostgresAdapter

from .serializers import CatalogoModulosResponseSerializer, SaludSistemaSerializer


class SaludSistemaView(APIView):
    """Informa el estado tecnico real de backend, PostgreSQL, Redis y Celery."""

    permission_classes = (AllowAny,)
    authentication_classes = ()

    @extend_schema(
        tags=["Sistema"],
        summary="Verificar salud tecnica de la plataforma",
        description=(
            "Consulta conectividad real con PostgreSQL, Redis y workers Celery. "
            "Permite validar comunicacion frontend-backend y monitoreo de contenedores."
        ),
        responses={200: SaludSistemaSerializer, 503: SaludSistemaSerializer},
        auth=[],
    )
    def get(self, request: Request) -> Response:
        servicio = VerificarSaludSistemaService(
            verificadores=(
                VerificadorPostgresAdapter(),
                VerificadorRedisAdapter(),
                VerificadorCeleryAdapter(),
            ),
            nombre_aplicacion=settings.APP_NAME,
            version=settings.APP_VERSION,
            entorno=settings.APP_ENV,
        )
        resultado = servicio.ejecutar()
        codigo_http = (
            status.HTTP_503_SERVICE_UNAVAILABLE
            if resultado.estado == EstadoServicio.NO_DISPONIBLE
            else status.HTTP_200_OK
        )
        return Response(asdict(resultado), status=codigo_http)


class CatalogoModulosView(APIView):
    """Expone el catalogo estructural de los modulos hexagonales configurados."""

    permission_classes = (AllowAny,)
    authentication_classes = ()

    @extend_schema(
        tags=["Sistema"],
        summary="Listar modulos funcionales configurados",
        description=(
            "Retorna el inventario de los ocho modulos previstos en la arquitectura "
            "y su estado actual de configuracion sin datos operativos simulados."
        ),
        responses={200: CatalogoModulosResponseSerializer},
        auth=[],
    )
    def get(self, request: Request) -> Response:
        modulos = ConsultarModulosSistemaService().ejecutar()
        return Response(
            {
                "total": len(modulos),
                "modulos": [asdict(modulo) for modulo in modulos],
            },
            status=status.HTTP_200_OK,
        )
