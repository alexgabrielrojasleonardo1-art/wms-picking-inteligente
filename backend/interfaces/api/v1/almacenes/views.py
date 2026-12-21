"""Vistas REST delgadas para almacenes, pasillos y ubicaciones fisicas."""

from __future__ import annotations

from dataclasses import asdict
from uuid import UUID

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db import IntegrityError, transaction
from django.db.models import Count, Q

from apps.almacenes.dtos import (
    ActualizarAlmacenDTO,
    ActualizarPasilloDTO,
    ActualizarUbicacionDTO,
    CrearAlmacenDTO,
    CrearPasilloDTO,
    CrearUbicacionDTO,
)
from apps.almacenes.factoria import (
    construir_almacen_service,
    construir_pasillo_service,
    construir_ubicacion_service,
)
from dominio.almacenes.excepciones import ValidacionAlmacenError
from dominio.almacenes.puertos import FiltrosAlmacenes, FiltrosUbicaciones
from dominio.shared.value_objects import Paginacion
from interfaces.api.permisos import TienePermisoAlmacen
from interfaces.api.utilidades import obtener_actor_dominio, obtener_ip_cliente
from infraestructura.persistencia.almacenes_models import AlmacenORM, UbicacionORM, ZonaOperativaORM

from .serializers import (
    ActualizarAlmacenRequestSerializer,
    ActualizarPasilloRequestSerializer,
    ActualizarUbicacionRequestSerializer,
    AlmacenRespuestaSerializer,
    CrearAlmacenRequestSerializer,
    CrearPasilloRequestSerializer,
    CrearUbicacionRequestSerializer,
    ListadoAlmacenesPaginadoSerializer,
    ListadoUbicacionesPaginadoSerializer,
    PasilloRespuestaSerializer,
    ResumenAlmacenSerializer,
    UbicacionRespuestaSerializer,
)


def _parsear_bool(valor: str | None) -> bool | None:
    if valor is None or not valor.strip():
        return None
    norm = valor.strip().lower()
    if norm in ("true", "1", "activo", "activos"):
        return True
    if norm in ("false", "0", "inactivo", "inactivos"):
        return False
    raise ValidacionAlmacenError(
        "El filtro de estado debe ser 'activo', 'inactivo', 'true' o 'false'."
    )


def _parsear_entero(valor: str | None, defecto: int | None, nombre: str) -> int | None:
    if valor is None or not valor.strip():
        return defecto
    try:
        return int(valor)
    except ValueError as exc:
        raise ValidacionAlmacenError(
            f"El parametro {nombre} debe ser un numero entero."
        ) from exc


def _parsear_uuid_opcional(valor: str | None, nombre: str) -> UUID | None:
    if valor is None or not valor.strip():
        return None
    try:
        return UUID(valor.strip())
    except ValueError as exc:
        raise ValidacionAlmacenError(
            f"El parametro {nombre} no es un UUID valido."
        ) from exc


class AlmacenesColeccionView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(
        tags=["Almacenes"],
        summary="Listar almacenes con filtros y paginacion",
        parameters=[
            OpenApiParameter("busqueda", str, description="Busca por nombre, codigo, direccion o responsable."),
            OpenApiParameter("estado", str, description="activo | inactivo | true | false"),
            OpenApiParameter("pagina", int),
            OpenApiParameter("tamano_pagina", int),
        ],
        responses={200: ListadoAlmacenesPaginadoSerializer},
    )
    def get(self, request: Request) -> Response:
        actor = obtener_actor_dominio(request)
        params = request.query_params
        filtros = FiltrosAlmacenes(
            busqueda=params.get("busqueda") or params.get("search"),
            activo=_parsear_bool(params.get("estado") or params.get("activo")),
        )
        paginacion = Paginacion(
            pagina=_parsear_entero(params.get("pagina"), 1, "pagina") or 1,
            tamano_pagina=_parsear_entero(
                params.get("tamano_pagina"), 20, "tamano_pagina"
            )
            or 20,
        )
        res = construir_almacen_service().listar_almacenes(
            filtros=filtros, paginacion=paginacion, actor=actor
        )
        return Response(
            {
                "total": res.total,
                "pagina": res.pagina,
                "tamano_pagina": res.tamano_pagina,
                "total_paginas": res.total_paginas,
                "resultados": [asdict(item) for item in res.items],
            },
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Almacenes"],
        summary="Registrar un nuevo almacen",
        request=CrearAlmacenRequestSerializer,
        responses={201: AlmacenRespuestaSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = CrearAlmacenRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        datos = serializer.validated_data
        actor = obtener_actor_dominio(request)
        creado = construir_almacen_service().crear_almacen(
            dto=CrearAlmacenDTO(**datos),
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(creado), status=status.HTTP_201_CREATED)


class AlmacenDetalleView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(
        tags=["Almacenes"],
        summary="Consultar detalle de un almacen",
        responses={200: AlmacenRespuestaSerializer},
    )
    def get(self, request: Request, almacen_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        almacen = construir_almacen_service().obtener_almacen(
            almacen_id=almacen_id, actor=actor
        )
        return Response(asdict(almacen), status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Almacenes"],
        summary="Actualizar datos de un almacen",
        request=ActualizarAlmacenRequestSerializer,
        responses={200: AlmacenRespuestaSerializer},
    )
    def patch(self, request: Request, almacen_id: UUID) -> Response:
        serializer = ActualizarAlmacenRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        actor = obtener_actor_dominio(request)
        actualizado = construir_almacen_service().actualizar_almacen(
            almacen_id=almacen_id,
            dto=ActualizarAlmacenDTO(**serializer.validated_data),
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(actualizado), status=status.HTTP_200_OK)


class AlmacenActivarView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(
        tags=["Almacenes"],
        summary="Activar un almacen",
        request=None,
        responses={200: AlmacenRespuestaSerializer},
    )
    def post(self, request: Request, almacen_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        almacen = construir_almacen_service().activar_almacen(
            almacen_id=almacen_id,
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(almacen), status=status.HTTP_200_OK)


class AlmacenDesactivarView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(
        tags=["Almacenes"],
        summary="Desactivar un almacen",
        request=None,
        responses={200: AlmacenRespuestaSerializer},
    )
    def post(self, request: Request, almacen_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        almacen = construir_almacen_service().desactivar_almacen(
            almacen_id=almacen_id,
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(almacen), status=status.HTTP_200_OK)


class AlmacenResumenView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(
        tags=["Almacenes"],
        summary="Consultar resumen topologico del almacen",
        responses={200: ResumenAlmacenSerializer},
    )
    def get(self, request: Request, almacen_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        resumen = construir_almacen_service().obtener_resumen_almacen(
            almacen_id=almacen_id, actor=actor
        )
        return Response(asdict(resumen), status=status.HTTP_200_OK)


class AlmacenPasillosView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(
        tags=["Pasillos"],
        summary="Listar pasillos de un almacen",
        parameters=[
            OpenApiParameter("estado", str, description="activo | inactivo | true | false"),
        ],
        responses={200: PasilloRespuestaSerializer(many=True)},
    )
    def get(self, request: Request, almacen_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        solo_activos = _parsear_bool(
            request.query_params.get("estado") or request.query_params.get("activo")
        )
        pasillos = construir_pasillo_service().listar_pasillos(
            almacen_id=almacen_id, actor=actor, solo_activos=solo_activos
        )
        return Response([asdict(p) for p in pasillos], status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Pasillos"],
        summary="Registrar un pasillo dentro de un almacen",
        request=CrearPasilloRequestSerializer,
        responses={201: PasilloRespuestaSerializer},
    )
    def post(self, request: Request, almacen_id: UUID) -> Response:
        serializer = CrearPasilloRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        actor = obtener_actor_dominio(request)
        creado = construir_pasillo_service().crear_pasillo(
            dto=CrearPasilloDTO(almacen_id=almacen_id, **serializer.validated_data),
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(creado), status=status.HTTP_201_CREATED)


class PasilloDetalleView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(
        tags=["Pasillos"],
        summary="Consultar detalle de un pasillo",
        responses={200: PasilloRespuestaSerializer},
    )
    def get(self, request: Request, pasillo_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        pasillo = construir_pasillo_service().obtener_pasillo(
            pasillo_id=pasillo_id, actor=actor
        )
        return Response(asdict(pasillo), status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Pasillos"],
        summary="Actualizar datos de un pasillo",
        request=ActualizarPasilloRequestSerializer,
        responses={200: PasilloRespuestaSerializer},
    )
    def patch(self, request: Request, pasillo_id: UUID) -> Response:
        serializer = ActualizarPasilloRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        actor = obtener_actor_dominio(request)
        actualizado = construir_pasillo_service().actualizar_pasillo(
            pasillo_id=pasillo_id,
            dto=ActualizarPasilloDTO(**serializer.validated_data),
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(actualizado), status=status.HTTP_200_OK)


class PasilloActivarView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(
        tags=["Pasillos"],
        summary="Activar un pasillo",
        request=None,
        responses={200: PasilloRespuestaSerializer},
    )
    def post(self, request: Request, pasillo_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        pasillo = construir_pasillo_service().activar_pasillo(
            pasillo_id=pasillo_id,
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(pasillo), status=status.HTTP_200_OK)


class PasilloDesactivarView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(
        tags=["Pasillos"],
        summary="Desactivar un pasillo",
        request=None,
        responses={200: PasilloRespuestaSerializer},
    )
    def post(self, request: Request, pasillo_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        pasillo = construir_pasillo_service().desactivar_pasillo(
            pasillo_id=pasillo_id,
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(pasillo), status=status.HTTP_200_OK)


class UbicacionesColeccionView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(
        tags=["Ubicaciones"],
        summary="Listar ubicaciones fisicas con filtros y paginacion",
        parameters=[
            OpenApiParameter("almacen", str, description="UUID del almacen"),
            OpenApiParameter("pasillo", str, description="UUID del pasillo"),
            OpenApiParameter("estante", str, description="Codigo de estante (ej. E01)"),
            OpenApiParameter("nivel", int, description="Numero de nivel"),
            OpenApiParameter("estado", str, description="activo | inactivo | true | false"),
            OpenApiParameter("busqueda", str, description="Texto en codigo de ubicacion, estante o pasillo"),
            OpenApiParameter("pagina", int),
            OpenApiParameter("tamano_pagina", int),
        ],
        responses={200: ListadoUbicacionesPaginadoSerializer},
    )
    def get(self, request: Request) -> Response:
        actor = obtener_actor_dominio(request)
        params = request.query_params
        filtros = FiltrosUbicaciones(
            almacen_id=_parsear_uuid_opcional(params.get("almacen") or params.get("almacen_id"), "almacen"),
            pasillo_id=_parsear_uuid_opcional(params.get("pasillo") or params.get("pasillo_id"), "pasillo"),
            estante=params.get("estante"),
            nivel=_parsear_entero(params.get("nivel"), None, "nivel"),
            activo=_parsear_bool(params.get("estado") or params.get("activo")),
            busqueda=params.get("busqueda") or params.get("search"),
        )
        paginacion = Paginacion(
            pagina=_parsear_entero(params.get("pagina"), 1, "pagina") or 1,
            tamano_pagina=_parsear_entero(
                params.get("tamano_pagina"), 20, "tamano_pagina"
            )
            or 20,
        )
        res = construir_ubicacion_service().listar_ubicaciones(
            filtros=filtros, paginacion=paginacion, actor=actor
        )
        return Response(
            {
                "total": res.total,
                "pagina": res.pagina,
                "tamano_pagina": res.tamano_pagina,
                "total_paginas": res.total_paginas,
                "resultados": [asdict(item) for item in res.items],
            },
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Ubicaciones"],
        summary="Registrar una nueva ubicacion fisica",
        request=CrearUbicacionRequestSerializer,
        responses={201: UbicacionRespuestaSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = CrearUbicacionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        actor = obtener_actor_dominio(request)
        creada = construir_ubicacion_service().crear_ubicacion(
            dto=CrearUbicacionDTO(**serializer.validated_data),
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(creada), status=status.HTTP_201_CREATED)


class AlmacenUbicacionesView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(
        tags=["Ubicaciones"],
        summary="Listar ubicaciones de un almacen especifico",
        parameters=[
            OpenApiParameter("pasillo", str, description="UUID del pasillo"),
            OpenApiParameter("estante", str),
            OpenApiParameter("nivel", int),
            OpenApiParameter("estado", str),
            OpenApiParameter("busqueda", str),
            OpenApiParameter("pagina", int),
            OpenApiParameter("tamano_pagina", int),
        ],
        responses={200: ListadoUbicacionesPaginadoSerializer},
    )
    def get(self, request: Request, almacen_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        construir_almacen_service().obtener_almacen(almacen_id=almacen_id, actor=actor)
        params = request.query_params
        filtros = FiltrosUbicaciones(
            almacen_id=almacen_id,
            pasillo_id=_parsear_uuid_opcional(params.get("pasillo") or params.get("pasillo_id"), "pasillo"),
            estante=params.get("estante"),
            nivel=_parsear_entero(params.get("nivel"), None, "nivel"),
            activo=_parsear_bool(params.get("estado") or params.get("activo")),
            busqueda=params.get("busqueda") or params.get("search"),
        )
        paginacion = Paginacion(
            pagina=_parsear_entero(params.get("pagina"), 1, "pagina") or 1,
            tamano_pagina=_parsear_entero(
                params.get("tamano_pagina"), 50, "tamano_pagina"
            )
            or 50,
        )
        res = construir_ubicacion_service().listar_ubicaciones(
            filtros=filtros, paginacion=paginacion, actor=actor
        )
        return Response(
            {
                "total": res.total,
                "pagina": res.pagina,
                "tamano_pagina": res.tamano_pagina,
                "total_paginas": res.total_paginas,
                "resultados": [asdict(item) for item in res.items],
            },
            status=status.HTTP_200_OK,
        )


class UbicacionBuscarView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(
        tags=["Ubicaciones"],
        summary="Buscar ubicaciones por codigo",
        parameters=[
            OpenApiParameter("codigo", str, required=True, description="Codigo o prefijo de ubicacion"),
            OpenApiParameter("almacen", str, required=False, description="UUID de almacen opcional"),
        ],
        responses={200: UbicacionRespuestaSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        actor = obtener_actor_dominio(request)
        codigo = request.query_params.get("codigo", "")
        almacen_id = _parsear_uuid_opcional(
            request.query_params.get("almacen") or request.query_params.get("almacen_id"),
            "almacen",
        )
        resultados = construir_ubicacion_service().buscar_por_codigo(
            codigo=codigo, actor=actor, almacen_id=almacen_id
        )
        return Response([asdict(u) for u in resultados], status=status.HTTP_200_OK)


class UbicacionDetalleView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(
        tags=["Ubicaciones"],
        summary="Consultar detalle de una ubicacion",
        responses={200: UbicacionRespuestaSerializer},
    )
    def get(self, request: Request, ubicacion_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        ubic = construir_ubicacion_service().obtener_ubicacion(
            ubicacion_id=ubicacion_id, actor=actor
        )
        return Response(asdict(ubic), status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Ubicaciones"],
        summary="Actualizar una ubicacion fisica",
        request=ActualizarUbicacionRequestSerializer,
        responses={200: UbicacionRespuestaSerializer},
    )
    @transaction.atomic
    def patch(self, request: Request, ubicacion_id: UUID) -> Response:
        serializer = ActualizarUbicacionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        actor = obtener_actor_dominio(request)
        actualizada = construir_ubicacion_service().actualizar_ubicacion(
            ubicacion_id=ubicacion_id,
            dto=ActualizarUbicacionDTO(**serializer.validated_data),
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(actualizada), status=status.HTTP_200_OK)


class UbicacionActivarView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(
        tags=["Ubicaciones"],
        summary="Activar una ubicacion",
        request=None,
        responses={200: UbicacionRespuestaSerializer},
    )
    def post(self, request: Request, ubicacion_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        ubic = construir_ubicacion_service().activar_ubicacion(
            ubicacion_id=ubicacion_id,
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(ubic), status=status.HTTP_200_OK)


class UbicacionDesactivarView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(
        tags=["Ubicaciones"],
        summary="Desactivar una ubicacion",
        request=None,
        responses={200: UbicacionRespuestaSerializer},
    )
    def post(self, request: Request, ubicacion_id: UUID) -> Response:
        actor = obtener_actor_dominio(request)
        ubic = construir_ubicacion_service().desactivar_ubicacion(
            ubicacion_id=ubicacion_id,
            actor=actor,
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(ubic), status=status.HTTP_200_OK)


class ZonasOperativasView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(tags=["Almacenes"], summary="Consultar zonas operativas de un almacen")
    def get(self, request: Request, almacen_id: UUID) -> Response:
        almacen = AlmacenORM.objects.filter(id=almacen_id, eliminado=False).first()
        if almacen is None:
            return Response({"detail": "El almacén solicitado no existe."}, status=status.HTTP_404_NOT_FOUND)
        zonas = (
            ZonaOperativaORM.objects.filter(almacen_id=almacen_id, eliminado=False)
            .annotate(total_ubicaciones=Count("ubicaciones", filter=Q(ubicaciones__eliminado=False)))
            .order_by("codigo")
        )
        return Response([
            {"id": str(z.id), "codigo": z.codigo, "nombre": z.nombre, "activa": z.activa, "ubicaciones": z.total_ubicaciones}
            for z in zonas
        ])

    @extend_schema(tags=["Almacenes"], summary="Crear zona operativa en un almacen")
    def post(self, request: Request, almacen_id: UUID) -> Response:
        almacen = AlmacenORM.objects.filter(id=almacen_id, eliminado=False).first()
        if almacen is None:
            return Response({"detail": "El almacén solicitado no existe."}, status=status.HTTP_404_NOT_FOUND)
        codigo = str(request.data.get("codigo", "")).strip().upper()
        nombre = str(request.data.get("nombre", "")).strip()
        if not codigo or not nombre:
            return Response({"detail": "codigo y nombre son obligatorios."}, status=status.HTTP_400_BAD_REQUEST)
        if len(codigo) > 30 or len(nombre) > 120:
            return Response({"detail": "codigo o nombre excede el límite permitido."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            zona = ZonaOperativaORM.objects.create(almacen=almacen, codigo=codigo, nombre=nombre)
        except IntegrityError:
            return Response({"detail": "Ya existe una zona con ese código en el almacén."}, status=status.HTTP_409_CONFLICT)
        return Response(
            {"id": str(zona.id), "codigo": zona.codigo, "nombre": zona.nombre, "activa": zona.activa, "ubicaciones": 0},
            status=status.HTTP_201_CREATED,
        )


class AsignarZonaUbicacionView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoAlmacen)

    @extend_schema(tags=["Ubicaciones"], summary="Asignar o quitar zona operativa a una ubicacion")
    @transaction.atomic
    def patch(self, request: Request, ubicacion_id: UUID) -> Response:
        ubicacion = UbicacionORM.objects.select_for_update().select_related("almacen").filter(
            id=ubicacion_id, eliminado=False
        ).first()
        if ubicacion is None:
            return Response({"detail": "La ubicación solicitada no existe."}, status=status.HTTP_404_NOT_FOUND)
        zona_id = request.data.get("zona_id")
        zona = None
        if zona_id:
            zona = ZonaOperativaORM.objects.filter(
                id=zona_id, almacen_id=ubicacion.almacen_id, activa=True, eliminado=False
            ).first()
            if zona is None:
                return Response(
                    {"detail": "La zona no existe, está inactiva o pertenece a otro almacén."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        ubicacion.zona_operativa = zona
        ubicacion.save(update_fields=["zona_operativa", "actualizado_en"])
        return Response({
            "ubicacion_id": str(ubicacion.id),
            "zona_id": str(zona.id) if zona else None,
            "zona_codigo": zona.codigo if zona else None,
        })
