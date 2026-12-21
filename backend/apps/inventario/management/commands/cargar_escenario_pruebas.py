"""Comando reproducible para poblar el escenario de pruebas QA en una base aislada."""

from __future__ import annotations

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connections

from infraestructura.persistencia.escenario_pruebas import (
    CLAVE_QA_POR_DEFECTO,
    construir_escenario_qa,
)


class Command(BaseCommand):
    help = (
        "Carga el escenario reproducible de pruebas QA (usuarios QA, ALM001 60 ubicaciones, "
        "CAT001-CAT003, ELE001-EMB001, lotes y movimientos). Bloqueado en la base habitual "
        "salvo indicacion explicita."
    )

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--confirmar-base-pruebas",
            action="store_true",
            help="Confirmacion obligatoria para ejecutar la carga controlada.",
        )
        parser.add_argument(
            "--permitir-base-actual",
            action="store_true",
            help="Permite cargar en una base cuyo nombre no inicie con 'test_'. Usar con precaucion.",
        )
        parser.add_argument(
            "--password",
            default=CLAVE_QA_POR_DEFECTO,
            help="Contrasena para los usuarios QA temporales.",
        )

    def handle(self, *args, **options) -> None:
        if not options["confirmar_base_pruebas"]:
            raise CommandError(
                "Debes pasar --confirmar-base-pruebas para ejecutar este comando."
            )

        db_name = str(connections["default"].settings_dict.get("NAME", ""))
        if not db_name.startswith("test_") and not options["permitir_base_actual"]:
            raise CommandError(
                f"Bloqueado por seguridad: la base activa es '{db_name}' (Settings: "
                f"{settings.SETTINGS_MODULE}). Ejecuta contra una base aislada 'test_*'."
            )

        escenario = construir_escenario_qa(password=options["password"])
        self.stdout.write(
            self.style.SUCCESS(
                f"Escenario QA cargado en '{db_name}': almacen={escenario.almacen_codigo} "
                f"({len(escenario.ubicaciones)} ubicaciones), categorias={len(escenario.categorias)}, "
                f"productos={len(escenario.productos)}, lotes={len(escenario.lotes)}."
            )
        )
