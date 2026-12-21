"""Rutas del submodulo de roles."""

from django.urls import path

from interfaces.api.v1.usuarios.views import RolDetalleView, RolesListaView

urlpatterns = [
    path("", RolesListaView.as_view(), name="roles-lista"),
    path("<uuid:rol_id>/", RolDetalleView.as_view(), name="roles-detalle"),
]
