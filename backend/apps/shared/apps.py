"""Configuracion de la aplicacion compartida en Django."""

from django.apps import AppConfig


class SharedConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.shared"
    verbose_name = "Nucleo Compartido de Aplicacion"
