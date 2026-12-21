"""Vistas delgadas de autenticacion JWT con soporte de cookie HttpOnly y CSRF."""

from __future__ import annotations

from dataclasses import asdict

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.authentication import CSRFCheck
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.usuarios.factoria import construir_autenticacion_service
from dominio.usuarios.excepciones import TokenInvalidoError
from infraestructura.seguridad.cookies_jwt import (
    asegurar_cookie_csrf,
    establecer_cookie_refresh,
    limpiar_cookie_refresh,
    obtener_refresh_desde_cookie,
)
from interfaces.api.utilidades import obtener_ip_cliente
from interfaces.api.v1.usuarios.serializers import (
    LoginRequestSerializer,
    LoginResponseSerializer,
    LogoutRequestSerializer,
    MensajeRespuestaSerializer,
    RefreshRequestSerializer,
    RefreshResponseSerializer,
    UsuarioRespuestaSerializer,
    VerifyTokenRequestSerializer,
    VerifyTokenResponseSerializer,
)


def _es_modo_cookie(request: Request) -> bool:
    return request.headers.get("X-Auth-Transport", "").lower() == "cookie"


def _validar_csrf_si_aplica(request: Request) -> None:
    """Exige token CSRF valido cuando la operacion depende de cookie HttpOnly."""
    if not obtener_refresh_desde_cookie(request):
        return
    check = CSRFCheck(lambda req: None)
    check.process_request(request._request)
    razon = check.process_view(request._request, None, (), {})
    if razon:
        raise PermissionDenied(f"Validacion CSRF fallida: {razon}")


class LoginJWTView(APIView):
    """Autentica por username o correo y emite access JWT + cookie HttpOnly refresh."""

    permission_classes = (AllowAny,)
    authentication_classes = ()

    @extend_schema(
        tags=["Autenticacion"],
        summary="Iniciar sesion y obtener tokens JWT",
        description=(
            "Valida credenciales contra PostgreSQL. Cuando el cliente envia el header "
            "`X-Auth-Transport: cookie`, el refresh token se entrega exclusivamente "
            "en cookie HttpOnly y no se expone en el cuerpo JSON."
        ),
        request=LoginRequestSerializer,
        responses={200: LoginResponseSerializer},
        auth=[],
    )
    def post(self, request: Request) -> Response:
        serializer = LoginRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        servicio = construir_autenticacion_service()
        resultado = servicio.iniciar_sesion(
            identificador=serializer.validated_data["identificador"],
            password=serializer.validated_data["password"],
            ip_origen=obtener_ip_cliente(request),
        )

        payload: dict[str, object] = {
            "access": resultado.access,
            "usuario": asdict(resultado.usuario),
        }
        if not _es_modo_cookie(request):
            payload["refresh"] = resultado.refresh

        respuesta = Response(payload, status=status.HTTP_200_OK)
        establecer_cookie_refresh(respuesta, resultado.refresh)
        asegurar_cookie_csrf(request)
        return respuesta


class RefreshJWTView(APIView):
    """Renueva el access token rotando e invalidando el refresh token previo."""

    permission_classes = (AllowAny,)
    authentication_classes = ()

    @extend_schema(
        tags=["Autenticacion"],
        summary="Renovar access token JWT",
        description=(
            "Lee el refresh token desde cookie HttpOnly (con verificacion CSRF) o desde "
            "el cuerpo JSON para clientes API. Aplica rotacion e invalidacion en blacklist."
        ),
        request=RefreshRequestSerializer,
        responses={200: RefreshResponseSerializer},
        auth=[],
    )
    def post(self, request: Request) -> Response:
        serializer = RefreshRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        refresh_body = (serializer.validated_data.get("refresh") or "").strip()
        usando_cookie = not refresh_body
        if usando_cookie:
            _validar_csrf_si_aplica(request)
            refresh_token = obtener_refresh_desde_cookie(request) or ""
        else:
            refresh_token = refresh_body

        if not refresh_token:
            raise TokenInvalidoError("No se recibio un token de renovacion valido.")

        servicio = construir_autenticacion_service()
        resultado = servicio.renovar_sesion(refresh_token=refresh_token)

        payload: dict[str, object] = {"access": resultado.access}
        if not _es_modo_cookie(request) and not usando_cookie:
            payload["refresh"] = resultado.refresh

        respuesta = Response(payload, status=status.HTTP_200_OK)
        establecer_cookie_refresh(respuesta, resultado.refresh)
        asegurar_cookie_csrf(request)
        return respuesta


class VerifyJWTView(APIView):
    """Verifica la firma y vigencia de un token JWT."""

    permission_classes = (AllowAny,)
    authentication_classes = ()

    @extend_schema(
        tags=["Autenticacion"],
        summary="Verificar validez de un token JWT",
        request=VerifyTokenRequestSerializer,
        responses={200: VerifyTokenResponseSerializer},
        auth=[],
    )
    def post(self, request: Request) -> Response:
        serializer = VerifyTokenRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        servicio = construir_autenticacion_service()
        valido = servicio.verificar_token(token=serializer.validated_data["token"])
        if not valido:
            raise TokenInvalidoError("El token proporcionado es invalido o expiro.")
        return Response({"valido": True}, status=status.HTTP_200_OK)


class LogoutJWTView(APIView):
    """Revoca el refresh token en blacklist y limpia la cookie HttpOnly."""

    permission_classes = (AllowAny,)
    authentication_classes = ()

    @extend_schema(
        tags=["Autenticacion"],
        summary="Cerrar sesion y revocar refresh token",
        request=LogoutRequestSerializer,
        responses={200: MensajeRespuestaSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = LogoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        refresh_body = (serializer.validated_data.get("refresh") or "").strip()
        if not refresh_body:
            _validar_csrf_si_aplica(request)
            refresh_token = obtener_refresh_desde_cookie(request)
        else:
            refresh_token = refresh_body

        actor_id = (
            request.user.id
            if request.user and getattr(request.user, "is_authenticated", False)
            else None
        )
        servicio = construir_autenticacion_service()
        servicio.cerrar_sesion(
            refresh_token=refresh_token,
            actor_id=actor_id,
            ip_origen=obtener_ip_cliente(request),
        )
        respuesta = Response(
            {"mensaje": "Sesion cerrada correctamente."},
            status=status.HTTP_200_OK,
        )
        limpiar_cookie_refresh(respuesta)
        return respuesta


class PerfilActualView(APIView):
    """Retorna la informacion y permisos del usuario autenticado actual."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        tags=["Autenticacion"],
        summary="Consultar perfil del usuario autenticado",
        responses={200: UsuarioRespuestaSerializer},
    )
    def get(self, request: Request) -> Response:
        servicio = construir_autenticacion_service()
        perfil = servicio.obtener_perfil_actual(usuario_id=request.user.id)
        return Response(asdict(perfil), status=status.HTTP_200_OK)
