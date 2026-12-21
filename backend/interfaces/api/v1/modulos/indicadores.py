"""Rutas de productividad basadas en operaciones reales."""

from django.urls import path

from interfaces.api.v1.indicadores.views import ProductividadPeriodoView, ProductividadView

urlpatterns = [
    path("productividad/", ProductividadView.as_view(), name="indicadores-productividad"),
    path("periodo/", ProductividadPeriodoView.as_view(), name="indicadores-periodo"),
]
