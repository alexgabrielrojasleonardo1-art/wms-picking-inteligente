"""Rutas del módulo de picking."""

from django.urls import path

from interfaces.api.v1.picking.views import (
    CancelarTareaPickingView,
    ConfirmarLineaPickingView,
    ConsolidacionPickingView,
    IniciarTareaPickingView,
    LotesPickingView,
    LotesPickingZonalesView,
    MiTareaPickingView,
    ReasignarTareaPickingView,
    TareasPickingView,
)

urlpatterns = [
    path("lotes/", LotesPickingView.as_view(), name="picking-lotes"),
    path("lotes/zonas/", LotesPickingZonalesView.as_view(), name="picking-lotes-zonales"),
    path("consolidacion/", ConsolidacionPickingView.as_view(), name="picking-consolidacion"),
    path("tareas/", TareasPickingView.as_view(), name="picking-tareas"),
    path("mi-tarea/", MiTareaPickingView.as_view(), name="picking-mi-tarea"),
    path("tareas/<uuid:tarea_id>/iniciar/", IniciarTareaPickingView.as_view(), name="picking-iniciar"),
    path("tareas/<uuid:tarea_id>/cancelar/", CancelarTareaPickingView.as_view(), name="picking-cancelar"),
    path("tareas/<uuid:tarea_id>/reasignar/", ReasignarTareaPickingView.as_view(), name="picking-reasignar"),
    path("lineas/<uuid:linea_id>/confirmar/", ConfirmarLineaPickingView.as_view(), name="picking-confirmar-linea"),
]
