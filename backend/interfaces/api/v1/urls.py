"""Enrutador principal de la version 1 de la API REST."""

from django.urls import include, path

from interfaces.api.v1.dashboard import DashboardResumenView

urlpatterns = [
    path("sistema/", include("interfaces.api.v1.sistema.urls")),
    path("dashboard/resumen/", DashboardResumenView.as_view(), name="dashboard-resumen"),
    path("auth/", include("interfaces.api.v1.auth.urls")),
    path("usuarios/", include("interfaces.api.v1.modulos.usuarios")),
    path("roles/", include("interfaces.api.v1.modulos.roles")),
    path("almacenes/", include("interfaces.api.v1.modulos.almacenes")),
    path("pasillos/", include("interfaces.api.v1.modulos.pasillos")),
    path("ubicaciones/", include("interfaces.api.v1.modulos.ubicaciones")),
    path("inventario/", include("interfaces.api.v1.modulos.inventario")),
    path("ordenes/", include("interfaces.api.v1.modulos.ordenes")),
    path("picking/", include("interfaces.api.v1.modulos.picking")),
    path("operarios/", include("interfaces.api.v1.modulos.operarios")),
    path("indicadores/", include("interfaces.api.v1.modulos.indicadores")),
    path("reportes/", include("interfaces.api.v1.modulos.reportes")),
]
