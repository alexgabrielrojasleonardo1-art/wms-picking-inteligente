"""Configuracion principal del proyecto backend."""

from .celery import app as celery_app

__all__ = ("celery_app",)
