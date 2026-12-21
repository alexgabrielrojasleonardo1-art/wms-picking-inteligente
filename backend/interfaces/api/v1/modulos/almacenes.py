"""Rutas del modulo de almacenes."""

from django.urls import path

from interfaces.api.v1.almacenes.views import (
    AlmacenActivarView,
    AlmacenDesactivarView,
    AlmacenDetalleView,
    AlmacenPasillosView,
    AlmacenResumenView,
    AlmacenUbicacionesView,
    AlmacenesColeccionView,
    ZonasOperativasView,
    AsignarZonaUbicacionView,
)

urlpatterns = [
    path("<uuid:almacen_id>/zonas/", ZonasOperativasView.as_view(), name="almacen-zonas-operativas"),
    path("ubicaciones/<uuid:ubicacion_id>/zona/", AsignarZonaUbicacionView.as_view(), name="ubicacion-asignar-zona"),
    path("", AlmacenesColeccionView.as_view(), name="almacenes-coleccion"),
    path("<uuid:almacen_id>/", AlmacenDetalleView.as_view(), name="almacenes-detalle"),
    path(
        "<uuid:almacen_id>/activar/",
        AlmacenActivarView.as_view(),
        name="almacenes-activar",
    ),
    path(
        "<uuid:almacen_id>/desactivar/",
        AlmacenDesactivarView.as_view(),
        name="almacenes-desactivar",
    ),
    path(
        "<uuid:almacen_id>/resumen/",
        AlmacenResumenView.as_view(),
        name="almacenes-resumen",
    ),
    path(
        "<uuid:almacen_id>/pasillos/",
        AlmacenPasillosView.as_view(),
        name="almacenes-pasillos",
    ),
    path(
        "<uuid:almacen_id>/ubicaciones/",
        AlmacenUbicacionesView.as_view(),
        name="almacenes-ubicaciones",
    ),
]
