"""Rutas del submodulo de diagnostico de sistema."""

from django.urls import path

from .views import CatalogoModulosView, SaludSistemaView

urlpatterns = [
    path("salud/", SaludSistemaView.as_view(), name="sistema-salud"),
    path("modulos/", CatalogoModulosView.as_view(), name="sistema-modulos"),
]
