"""Rutas de autenticacion SimpleJWT y gestion de sesion."""

from django.urls import path

from .views import (
    LoginJWTView,
    LogoutJWTView,
    PerfilActualView,
    RefreshJWTView,
    VerifyJWTView,
)

urlpatterns = [
    path("token/", LoginJWTView.as_view(), name="jwt-token-obtain"),
    path("token/refresh/", RefreshJWTView.as_view(), name="jwt-token-refresh"),
    path("token/verify/", VerifyJWTView.as_view(), name="jwt-token-verify"),
    path("logout/", LogoutJWTView.as_view(), name="jwt-logout"),
    path("me/", PerfilActualView.as_view(), name="auth-me"),
]
