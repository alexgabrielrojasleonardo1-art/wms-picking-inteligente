"""Rutas de trazabilidad operativa."""

from django.urls import path

from interfaces.api.v1.reportes.views import DiscrepanciasView, HistorialTareasView, MovimientosView

urlpatterns = [
    path("tareas/", HistorialTareasView.as_view(), name="reportes-tareas"),
    path("discrepancias/", DiscrepanciasView.as_view(), name="reportes-discrepancias"),
    path("movimientos/", MovimientosView.as_view(), name="reportes-movimientos"),
]
