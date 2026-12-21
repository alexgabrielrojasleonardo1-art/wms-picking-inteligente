"""Rutas del modulo de usuarios."""

from django.urls import path

from interfaces.api.v1.usuarios.views import (
    UsuarioActivarView,
    UsuarioAsignarRolView,
    UsuarioDesactivarView,
    UsuarioDetalleView,
    UsuariosColeccionView,
)

urlpatterns = [
    path("", UsuariosColeccionView.as_view(), name="usuarios-coleccion"),
    path("<uuid:usuario_id>/", UsuarioDetalleView.as_view(), name="usuarios-detalle"),
    path(
        "<uuid:usuario_id>/desactivar/",
        UsuarioDesactivarView.as_view(),
        name="usuarios-desactivar",
    ),
    path(
        "<uuid:usuario_id>/activar/",
        UsuarioActivarView.as_view(),
        name="usuarios-activar",
    ),
    path(
        "<uuid:usuario_id>/rol/",
        UsuarioAsignarRolView.as_view(),
        name="usuarios-asignar-rol",
    ),
]
