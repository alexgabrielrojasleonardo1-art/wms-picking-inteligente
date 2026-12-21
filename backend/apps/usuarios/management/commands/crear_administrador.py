"""Comando para crear el primer administrador sin credenciales en codigo."""

from __future__ import annotations

import getpass
import os

from django.core.management.base import BaseCommand, CommandError

from dominio.usuarios.entidades import RolUsuario
from dominio.usuarios.excepciones import ErrorDominioUsuarios
from dominio.usuarios.permisos import DEFINICIONES_ROLES
from apps.usuarios.dtos import CrearUsuarioDTO
from apps.usuarios.factoria import construir_usuario_service
from infraestructura.persistencia.usuarios_models import RolORM


class Command(BaseCommand):
    help = "Crea un usuario ADMINISTRADOR inicial usando argumentos o variables de entorno."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--username", default=os.environ.get("ADMIN_USERNAME"))
        parser.add_argument("--correo", default=os.environ.get("ADMIN_EMAIL"))
        parser.add_argument("--nombres", default=os.environ.get("ADMIN_NOMBRES"))
        parser.add_argument("--apellidos", default=os.environ.get("ADMIN_APELLIDOS"))
        parser.add_argument("--telefono", default=os.environ.get("ADMIN_TELEFONO"))

    def handle(self, *args, **options) -> None:
        for definicion in DEFINICIONES_ROLES:
            RolORM.objects.update_or_create(
                codigo=definicion.codigo,
                defaults={
                    "nombre": definicion.nombre,
                    "descripcion": definicion.descripcion,
                    "permisos": list(definicion.permisos),
                    "activo": True,
                    "eliminado": False,
                },
            )

        username = options["username"] or input("Username del administrador: ").strip()
        correo = options["correo"] or input("Correo electronico: ").strip()
        nombres = options["nombres"] or input("Nombres: ").strip()
        apellidos = options["apellidos"] or input("Apellidos: ").strip()
        telefono = options["telefono"] or None
        password = os.environ.get("ADMIN_PASSWORD")
        if not password:
            password = getpass.getpass("Contrasena: ")
            confirmacion = getpass.getpass("Confirmar contrasena: ")
            if password != confirmacion:
                raise CommandError("Las contrasenas no coinciden.")

        servicio = construir_usuario_service()
        try:
            usuario = servicio.crear_usuario_bootstrap(
                CrearUsuarioDTO(
                    username=username,
                    nombres=nombres,
                    apellidos=apellidos,
                    correo=correo,
                    password=password,
                    telefono=telefono,
                    rol_codigo=RolUsuario.ADMINISTRADOR,
                )
            )
        except ErrorDominioUsuarios as exc:
            raise CommandError(f"{exc.codigo}: {exc.mensaje}") from exc

        self.stdout.write(
            self.style.SUCCESS(
                f"Administrador creado correctamente: {usuario.username} ({usuario.id})"
            )
        )
