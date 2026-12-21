"""Rutas de ubicaciones fisicas."""

from django.urls import path

from interfaces.api.v1.almacenes.views import (
    UbicacionActivarView,
    UbicacionBuscarView,
    UbicacionDesactivarView,
    UbicacionDetalleView,
    UbicacionesColeccionView,
)

urlpatterns = [
    path("", UbicacionesColeccionView.as_view(), name="ubicaciones-coleccion"),
    path("buscar/", UbicacionBuscarView.as_view(), name="ubicaciones-buscar"),
    path(
        "<uuid:ubicacion_id>/",
        UbicacionDetalleView.as_view(),
        name="ubicaciones-detalle",
    ),
    path(
        "<uuid:ubicacion_id>/activar/",
        UbicacionActivarView.as_view(),
        name="ubicaciones-activar",
    ),
    path(
        "<uuid:ubicacion_id>/desactivar/",
        UbicacionDesactivarView.as_view(),
        name="ubicaciones-desactivar",
    ),
]
