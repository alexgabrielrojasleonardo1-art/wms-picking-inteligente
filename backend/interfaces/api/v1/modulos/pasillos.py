"""Rutas de pasillos."""

from django.urls import path

from interfaces.api.v1.almacenes.views import (
    PasilloActivarView,
    PasilloDesactivarView,
    PasilloDetalleView,
)

urlpatterns = [
    path("<uuid:pasillo_id>/", PasilloDetalleView.as_view(), name="pasillos-detalle"),
    path(
        "<uuid:pasillo_id>/activar/",
        PasilloActivarView.as_view(),
        name="pasillos-activar",
    ),
    path(
        "<uuid:pasillo_id>/desactivar/",
        PasilloDesactivarView.as_view(),
        name="pasillos-desactivar",
    ),
]
