"""Rutas del módulo de órdenes de pedido."""

from django.urls import path

from interfaces.api.v1.ordenes.views import (
    ClientesView,
    ConfirmarDespachoView,
    DespachosView,
    OrdenDetalleView,
    OrdenesView,
)

urlpatterns = [
    path("clientes/", ClientesView.as_view(), name="ordenes-clientes"),
    path("despachos/", DespachosView.as_view(), name="ordenes-despachos"),
    path("despachos/<uuid:despacho_id>/confirmar/", ConfirmarDespachoView.as_view(), name="ordenes-despacho-confirmar"),
    path("", OrdenesView.as_view(), name="ordenes-lista-creacion"),
    path("<uuid:orden_id>/", OrdenDetalleView.as_view(), name="ordenes-detalle"),
]
