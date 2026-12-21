"""Adaptadores Django/SimpleJWT para credenciales y emision/revocacion de tokens."""

from __future__ import annotations

from uuid import UUID

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken, UntypedToken

from dominio.usuarios.entidades import Usuario
from dominio.usuarios.excepciones import TokenInvalidoError, ValidacionUsuarioError
from dominio.usuarios.puertos import ParTokens
from infraestructura.persistencia.usuarios_models import UsuarioORM
from infraestructura.persistencia.usuarios_repositorios import _mapear_usuario_a_dominio


class VerificadorCredencialesDjango:
    """Valida complejidad y credenciales utilizando los mecanismos nativos de Django."""

    def validar_fortaleza_password(
        self, password: str, usuario_contexto: Usuario | None = None
    ) -> None:
        if not password:
            raise ValidacionUsuarioError("La contrasena es obligatoria.")

        user_temp = None
        if usuario_contexto is not None:
            user_temp = UsuarioORM(
                username=usuario_contexto.username,
                correo=usuario_contexto.correo,
                nombres=usuario_contexto.nombres,
                apellidos=usuario_contexto.apellidos,
            )
        try:
            validate_password(password, user=user_temp)
        except DjangoValidationError as exc:
            raise ValidacionUsuarioError(
                mensaje="La contrasena no cumple las politicas de seguridad.",
                detalles={"errores": list(exc.messages)},
            ) from exc

    def verificar_credenciales(
        self, identificador: str, password: str
    ) -> Usuario | None:
        valor = (identificador or "").strip()
        if not valor or not password:
            return None

        modelo = (
            UsuarioORM.todos_los_registros.select_related("rol")
            .filter(username__iexact=valor)
            .first()
        )
        if modelo is None:
            modelo = (
                UsuarioORM.todos_los_registros.select_related("rol")
                .filter(correo__iexact=valor)
                .first()
            )
        if modelo is None:
            return None
        if not modelo.check_password(password):
            return None
        return _mapear_usuario_a_dominio(modelo)


class ProveedorTokensSimpleJWT:
    """Adaptador SimpleJWT con rotacion y revocacion via token_blacklist."""

    def emitir_tokens(self, usuario_id: UUID) -> ParTokens:
        usuario_orm = UsuarioORM.objects.select_related("rol").filter(id=usuario_id).first()
        if usuario_orm is None:
            raise TokenInvalidoError("No es posible emitir tokens para el usuario.")
        refresh = RefreshToken.for_user(usuario_orm)
        refresh["username"] = usuario_orm.username
        refresh["rol"] = usuario_orm.rol.codigo
        access = refresh.access_token
        access["username"] = usuario_orm.username
        access["rol"] = usuario_orm.rol.codigo
        return ParTokens(access=str(access), refresh=str(refresh))

    def renovar_tokens(self, refresh_token: str) -> tuple[ParTokens, UUID]:
        if not refresh_token:
            raise TokenInvalidoError("Token de renovacion ausente.")
        try:
            token_actual = RefreshToken(refresh_token)
            user_id_raw = token_actual.payload.get("user_id")
            if not user_id_raw:
                raise TokenInvalidoError("El token de renovacion no contiene identidad.")
            usuario_id = UUID(str(user_id_raw))
            usuario_orm = (
                UsuarioORM.objects.select_related("rol")
                .filter(id=usuario_id, is_active=True)
                .first()
            )
            if usuario_orm is None:
                try:
                    token_actual.blacklist()
                except TokenError:
                    pass
                raise TokenInvalidoError(
                    "La cuenta asociada al token no esta activa o no existe."
                )

            token_actual.blacklist()
            nuevos = self.emitir_tokens(usuario_id)
            return nuevos, usuario_id
        except TokenError as exc:
            raise TokenInvalidoError(
                "El token de renovacion es invalido, expiro o ya fue revocado."
            ) from exc
        except ValueError as exc:
            raise TokenInvalidoError("Formato de token invalido.") from exc

    def verificar_token(self, token: str) -> bool:
        if not token:
            return False
        try:
            UntypedToken(token)
            return True
        except TokenError:
            return False

    def revocar_refresh_token(self, refresh_token: str) -> UUID | None:
        if not refresh_token:
            return None
        try:
            token = RefreshToken(refresh_token)
            user_id_raw = token.payload.get("user_id")
            token.blacklist()
            return UUID(str(user_id_raw)) if user_id_raw else None
        except (TokenError, ValueError):
            raise TokenInvalidoError(
                "El token de refresco es invalido o ya fue revocado."
            )
