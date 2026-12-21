"""Configuracion de Celery para procesamiento asincrono y eventos de dominio."""

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

app = Celery("picking_inteligente")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
app.autodiscover_tasks(packages=["infraestructura.mensajeria"], related_name="tareas_sistema")
