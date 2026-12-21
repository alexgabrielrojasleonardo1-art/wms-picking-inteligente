from django.apps import AppConfig


class PersistenciaConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "infraestructura.persistencia"
    label = "persistencia"
    verbose_name = "Infraestructura de Persistencia y Auditoria"
