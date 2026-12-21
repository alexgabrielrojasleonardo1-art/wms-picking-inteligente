"""Endpoints de planificación y ejecución de tareas de picking."""

from dataclasses import asdict
from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.picking.dtos import (
    ConfirmarLineaPickingDTO,
    PlanificarLoteDTO,
    PlanificarLoteZonalDTO,
    PlanificarTareaDTO,
    ReasignarTareaDTO,
)
from apps.picking.factoria import construir_picking_service
from interfaces.api.utilidades import obtener_actor_dominio

from .serializers import (
    ConfirmarLineaPickingSerializer,
    PlanificarLoteSerializer,
    PlanificarLoteZonalSerializer,
    PlanificarTareaSerializer,
    ReasignarTareaSerializer,
)


class TareasPickingView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(tags=["Picking"], summary="Consultar tareas de picking permitidas por rol")
    def get(self, request: Request) -> Response:
        estado = request.query_params.get("estado", "").strip().upper()
        permitidos = {"", "ASIGNADA", "EN_CURSO", "COMPLETADA", "CANCELADA"}
        if estado not in permitidos:
            raise serializers.ValidationError({"estado": "Estado de tarea no válido."})
        tareas = construir_picking_service().listar(actor=obtener_actor_dominio(request), estado=estado)
        return Response({"total": len(tareas), "resultados": [asdict(tarea) for tarea in tareas]})

    @extend_schema(tags=["Picking"], request=PlanificarTareaSerializer)
    def post(self, request: Request) -> Response:
        entrada = PlanificarTareaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        tarea = construir_picking_service().planificar(
            dto=PlanificarTareaDTO(**entrada.validated_data), actor=obtener_actor_dominio(request)
        )
        return Response(asdict(tarea), status=status.HTTP_201_CREATED)


class LotesPickingView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(tags=["Picking"], summary="Planificar una ruta compartida para varias órdenes", request=PlanificarLoteSerializer)
    def post(self, request: Request) -> Response:
        entrada = PlanificarLoteSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        tarea = construir_picking_service().planificar_lote(
            dto=PlanificarLoteDTO(**entrada.validated_data), actor=obtener_actor_dominio(request)
        )
        return Response(asdict(tarea), status=status.HTTP_201_CREATED)


class LotesPickingZonalesView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(tags=["Picking"], summary="Dividir un batch en tareas paralelas por zona", request=PlanificarLoteZonalSerializer)
    def post(self, request: Request) -> Response:
        entrada = PlanificarLoteZonalSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        tareas = construir_picking_service().planificar_lote_por_zonas(
            dto=PlanificarLoteZonalDTO(**entrada.validated_data), actor=obtener_actor_dominio(request)
        )
        return Response({"total": len(tareas), "tareas": [asdict(tarea) for tarea in tareas]}, status=status.HTTP_201_CREATED)


class MiTareaPickingView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(tags=["Picking"], summary="Consultar tarea activa del operario autenticado")
    def get(self, request: Request) -> Response:
        tarea = construir_picking_service().actual(actor=obtener_actor_dominio(request))
        return Response({"tarea": asdict(tarea) if tarea else None})


class IniciarTareaPickingView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(tags=["Picking"], summary="Iniciar una tarea asignada")
    def post(self, request: Request, tarea_id: UUID) -> Response:
        tarea = construir_picking_service().iniciar(
            tarea_id=tarea_id, actor=obtener_actor_dominio(request)
        )
        return Response(asdict(tarea))


class CancelarTareaPickingView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(tags=["Picking"], summary="Cancelar tarea y liberar sus reservas abiertas")
    def post(self, request: Request, tarea_id: UUID) -> Response:
        tarea = construir_picking_service().cancelar(tarea_id=tarea_id, actor=obtener_actor_dominio(request))
        return Response(asdict(tarea))


class ReasignarTareaPickingView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(tags=["Picking"], request=ReasignarTareaSerializer, summary="Reasignar una tarea asignada a otro operario disponible")
    def post(self, request: Request, tarea_id: UUID) -> Response:
        entrada = ReasignarTareaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        tarea = construir_picking_service().reasignar(
            dto=ReasignarTareaDTO(tarea_id=tarea_id, operario_id=entrada.validated_data["operario_id"]),
            actor=obtener_actor_dominio(request),
        )
        return Response(asdict(tarea))


class ConsolidacionPickingView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(tags=["Picking"], summary="Consultar consolidación por orden y estado de despacho")
    def get(self, request: Request) -> Response:
        ordenes = construir_picking_service().consolidacion(actor=obtener_actor_dominio(request))
        return Response({"total": len(ordenes), "resultados": [asdict(item) for item in ordenes]})


class ConfirmarLineaPickingView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(tags=["Picking"], request=ConfirmarLineaPickingSerializer, summary="Confirmar cantidad real recogida")
    def post(self, request: Request, linea_id: UUID) -> Response:
        entrada = ConfirmarLineaPickingSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data
        tarea = construir_picking_service().confirmar_linea(
            dto=ConfirmarLineaPickingDTO(
                linea_tarea_id=linea_id,
                cantidad_real=datos["cantidad_real"],
                observacion=datos["observacion"],
            ),
            actor=obtener_actor_dominio(request),
        )
        return Response(asdict(tarea))
