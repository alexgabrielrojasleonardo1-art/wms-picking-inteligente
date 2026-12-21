"""Vistas delgadas para administracion de usuarios y roles."""

from __future__ import annotations

from dataclasses import asdict
from uuid import UUID

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.usuarios.dtos import ActualizarUsuarioDTO, CrearUsuarioDTO, _NO_SUMINISTRADO
from apps.usuarios.factoria import construir_rol_service, construir_usuario_service
from dominio.shared.value_objects import Paginacion
from dominio.usuarios.entidades import RolUsuario
from dominio.usuarios.excepciones import ValidacionUsuarioError
from dominio.usuarios.puertos import FiltrosUsuarios
from interfaces.api.permisos import EsAdministrador, EsAdministradorOPropietario
from interfaces.api.utilidades import obtener_actor_dominio, obtener_ip_cliente

from .serializers import (
    ActualizarUsuarioRequestSerializer,
    AsignarRolRequestSerializer,
    CrearUsuarioRequestSerializer,
    ListadoUsuariosPaginadoSerializer,
    RolRespuestaSerializer,
    UsuarioRespuestaSerializer,
)


def _parsear_bool_estado(valor: str | None) -> bool | None:
    if valor is None or not valor.strip():
        return None
    normalizado = valor.strip().lower()
    if normalizado in ("true", "1", "activo", "activos"):
        return True
    if normalizado in ("false", "0", "inactivo", "inactivos"):
        return False
    raise ValidacionUsuarioError(
        "El parametro de filtro estado/activo debe ser 'activo', 'inactivo', 'true' o 'false'."
    )


def _parsear_rol(valor: str | None) -> RolUsuario | None:
    if valor is None or not valor.strip():
        return None
    normalizado = valor.strip().upper()
    if normalizado not in RolUsuario._value2member_map_:
        raise ValidacionUsuarioError(
            "El rol indicado no es valido. Valores permitidos: ADMINISTRADOR, SUPERVISOR, OPERARIO."
        )
    return RolUsuario(normalizado)


def _parsear_entero(valor: str | None, defecto: int, nombre: str) -> int:
    if valor is None or not valor.strip():
        return defecto
    try:
        return int(valor)
    except ValueError as exc:
        raise ValidacionUsuarioError(
            f"El parametro {nombre} debe ser un numero entero."
        ) from exc


class UsuariosColeccionView(APIView):
    """Listado paginado y creacion de usuarios (exclusivo ADMINISTRADOR)."""

    permission_classes = (IsAuthenticated, EsAdministrador)

    @extend_schema(
        tags=["Usuarios"],
        summary="Listar usuarios con filtros y paginacion",
        parameters=[
            OpenApiParameter("busqueda", str, description="Busca por nombre, apellido, usuario o correo."),
            OpenApiParameter("nombre", str, description="Filtra por nombres, apellidos o username."),
            OpenApiParameter("correo", str, description="Filtra por correo electronico."),
            OpenApiParameter("rol", str, enum=[r.value for r in RolUsuario]),
            OpenApiParameter("estado", str, description="activo | inactivo | true | false"),
            OpenApiParameter("pagina", int, description="Numero de pagina (base 1)."),
            OpenApiParameter("tamano_pagina", int, description="Registros por pagina (1-100)."),
        ],
        responses={200: ListadoUsuariosPaginadoSerializer},
    )
    def get(self, request: Request) -> Response:
        actor = obtener_actor_dominio(request)
        params = request.query_params
        filtros = FiltrosUsuarios(
            busqueda=params.get("busqueda") or params.get("search"),
            nombre=params.get("nombre"),
            correo=params.get("correo"),
            rol_codigo=_parsear_rol(params.get("rol")),
            activo=_parsear_bool_estado(params.get("estado") or params.get("activo")),
        )
        paginacion = Paginacion(
            pagina=_parsear_entero(params.get("pagina"), 1, "pagina"),
            tamano_pagina=_parsear_entero(
                params.get("tamano_pagina"), 20, "tamano_pagina"
            ),
        )
        servicio = construir_usuario_service()
        resultado = servicio.listar_usuarios(
            filtros=filtros,
            paginacion=paginacion,
            actor=actor,
        )
        return Response(
            {
                "total": resultado.total,
                "pagina": resultado.pagina,
                "tamano_pagina": resultado.tamano_pagina,
                "total_paginas": resultado.total_paginas,
                "resultados": [asdict(item) for item in resultado.items],
            },
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Usuarios"],
        summary="Registrar un nuevo usuario",
        request=CrearUsuarioRequestSerializer,
        responses={201: UsuarioRespuestaSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = CrearUsuarioRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        datos = serializer.validated_data
        actor = obtener_actor_dominio(request)

        rol_codigo = (
            RolUsuario(datos["rol_codigo"]) if datos.get("rol_codigo") else None
        )
        servicio = construir_usuario_service()
        creado = servicio.crear_usuario(
            dto=CrearUsuarioDTO(
                username=datos["username"],
                nombres=datos["nombres"],
                apellidos=datos["apellidos"],
                correo=datos["correo"],
                password=datos["password"],
                telefono=datos.get("telefono"),
                rol_codigo=rol_codigo,
                rol_id=datos.get("rol_id"),
                activo=datos.get("activo", True),
            ),
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(creado), status=status.HTTP_201_CREATED)


class UsuarioDetalleView(APIView):
    """Consulta controlada de detalle y actualizacion administrativa de usuario."""

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated(), EsAdministradorOPropietario()]
        return [IsAuthenticated(), EsAdministrador()]

    @extend_schema(
        tags=["Usuarios"],
        summary="Consultar detalle de un usuario",
        description="ADMINISTRADOR puede consultar cualquier cuenta; SUPERVISOR y OPERARIO solo la propia.",
        responses={200: UsuarioRespuestaSerializer},
    )
    def get(self, request: Request, usuario_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        servicio = construir_usuario_service()
        usuario = servicio.obtener_usuario(usuario_id=usuario_id, actor=actor)
        return Response(asdict(usuario), status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Usuarios"],
        summary="Actualizar datos basicos de un usuario",
        request=ActualizarUsuarioRequestSerializer,
        responses={200: UsuarioRespuestaSerializer},
    )
    def patch(self, request: Request, usuario_id: UUID) -> Response:
        serializer = ActualizarUsuarioRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        datos = serializer.validated_data
        actor = obtener_actor_dominio(request)

        servicio = construir_usuario_service()
        actualizado = servicio.actualizar_usuario(
            usuario_id=usuario_id,
            dto=ActualizarUsuarioDTO(
                nombres=datos.get("nombres"),
                apellidos=datos.get("apellidos"),
                correo=datos.get("correo"),
                telefono=(
                    datos["telefono"]
                    if "telefono" in serializer.initial_data
                    else _NO_SUMINISTRADO
                ),
            ),
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(actualizado), status=status.HTTP_200_OK)


class UsuarioDesactivarView(APIView):
    """Desactiva logicamente una cuenta impidiendo inicio de sesion."""

    permission_classes = (IsAuthenticated, EsAdministrador)

    @extend_schema(
        tags=["Usuarios"],
        summary="Desactivar un usuario",
        request=None,
        responses={200: UsuarioRespuestaSerializer},
    )
    def post(self, request: Request, usuario_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        servicio = construir_usuario_service()
        actualizado = servicio.desactivar_usuario(
            usuario_id=usuario_id,
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(actualizado), status=status.HTTP_200_OK)


class UsuarioActivarView(APIView):
    """Reactiva una cuenta previamente desactivada."""

    permission_classes = (IsAuthenticated, EsAdministrador)

    @extend_schema(
        tags=["Usuarios"],
        summary="Activar un usuario",
        request=None,
        responses={200: UsuarioRespuestaSerializer},
    )
    def post(self, request: Request, usuario_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        servicio = construir_usuario_service()
        actualizado = servicio.activar_usuario(
            usuario_id=usuario_id,
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(actualizado), status=status.HTTP_200_OK)


class UsuarioAsignarRolView(APIView):
    """Asigna un rol especifico a un usuario con proteccion contra escalamiento."""

    permission_classes = (IsAuthenticated, EsAdministrador)

    @extend_schema(
        tags=["Roles"],
        summary="Asignar o cambiar rol de un usuario",
        request=AsignarRolRequestSerializer,
        responses={200: UsuarioRespuestaSerializer},
    )
    def patch(self, request: Request, usuario_id: UUID) -> Response:
        serializer = AsignarRolRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        datos = serializer.validated_data
        actor = obtener_actor_dominio(request)

        rol_codigo = (
            RolUsuario(datos["rol_codigo"]) if datos.get("rol_codigo") else None
        )
        servicio = construir_rol_service()
        actualizado = servicio.asignar_rol(
            usuario_id=usuario_id,
            actor=actor,
            rol_id=datos.get("rol_id"),
            rol_codigo=rol_codigo,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(actualizado), status=status.HTTP_200_OK)


class RolesListaView(APIView):
    """Consulta del catalogo de roles empresariales (exclusivo ADMINISTRADOR)."""

    permission_classes = (IsAuthenticated, EsAdministrador)

    @extend_schema(
        tags=["Roles"],
        summary="Listar roles disponibles del sistema",
        responses={200: RolRespuestaSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        actor = obtener_actor_dominio(request)
        roles = construir_rol_service().listar_roles(actor=actor)
        return Response([asdict(rol) for rol in roles], status=status.HTTP_200_OK)


class RolDetalleView(APIView):
    """Consulta de detalle y permisos de un rol especifico."""

    permission_classes = (IsAuthenticated, EsAdministrador)

    @extend_schema(
        tags=["Roles"],
        summary="Consultar detalle de un rol",
        responses={200: RolRespuestaSerializer},
    )
    def get(self, request: Request, rol_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        rol = construir_rol_service().obtener_rol(rol_id=rol_id, actor=actor)
        return Response(asdict(rol), status=status.HTTP_200_OK)
