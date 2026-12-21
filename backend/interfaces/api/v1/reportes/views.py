"""API de trazabilidad y control operativo."""

from datetime import date
from uuid import UUID

from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.reportes.servicios import ServicioReportes
from interfaces.api.utilidades import obtener_actor_dominio


class _ReporteView(APIView):
    permission_classes = (IsAuthenticated,)

    def parametros(self, request: Request) -> dict:
        try:
            inicio = date.fromisoformat(request.query_params["fecha_inicio"]) if request.query_params.get("fecha_inicio") else None
            fin = date.fromisoformat(request.query_params["fecha_fin"]) if request.query_params.get("fecha_fin") else None
            operario = UUID(request.query_params["operario_id"]) if request.query_params.get("operario_id") else None
        except ValueError as exc:
            raise serializers.ValidationError({"filtros": "Fecha o UUID no válido."}) from exc
        return {"actor": obtener_actor_dominio(request), "inicio": inicio, "fin": fin, "operario_id": operario}


class HistorialTareasView(_ReporteView):
    def get(self, request: Request) -> Response:
        filtros = self.parametros(request)
        filtros["estado"] = request.query_params.get("estado", "")
        return Response(ServicioReportes().historial_tareas(**filtros))


class DiscrepanciasView(_ReporteView):
    def get(self, request: Request) -> Response:
        return Response(ServicioReportes().discrepancias(**self.parametros(request)))


class MovimientosView(_ReporteView):
    def get(self, request: Request) -> Response:
        filtros = self.parametros(request)
        filtros.pop("operario_id")
        filtros["tipo"] = request.query_params.get("tipo", "")
        return Response(ServicioReportes().movimientos(**filtros))
