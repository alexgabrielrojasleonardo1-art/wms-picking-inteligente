"""Consultas REST sobre productividad real de picking."""

from datetime import date

from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.indicadores.servicios import ServicioIndicadores
from interfaces.api.utilidades import obtener_actor_dominio


class ProductividadView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(tags=["Indicadores"], summary="Consultar productividad diaria, semanal y por operario")
    def get(self, request: Request) -> Response:
        dias = self._int(request.query_params.get("dias", "30"), "dias")
        servicio = ServicioIndicadores()
        return Response(servicio.por_defecto(actor=obtener_actor_dominio(request), dias=dias))

    @staticmethod
    def _int(valor: str, nombre: str) -> int:
        try:
            return int(valor)
        except ValueError as exc:
            raise serializers.ValidationError({nombre: "Debe ser un entero."}) from exc


class ProductividadPeriodoView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(tags=["Indicadores"], summary="Consultar indicadores de un rango de fechas")
    def get(self, request: Request) -> Response:
        try:
            inicio = date.fromisoformat(request.query_params["fecha_inicio"])
            fin = date.fromisoformat(request.query_params["fecha_fin"])
        except (KeyError, ValueError) as exc:
            raise serializers.ValidationError(
                {"fechas": "Indica fecha_inicio y fecha_fin con formato AAAA-MM-DD."}
            ) from exc
        return Response(
            ServicioIndicadores().resumen(
                actor=obtener_actor_dominio(request), inicio=inicio, fin=fin
            )
        )
