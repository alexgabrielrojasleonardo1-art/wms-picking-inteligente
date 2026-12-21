"""Vistas REST delgadas del modulo de inventario."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
from uuid import UUID

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.inventario.dtos import (
    ActualizarCategoriaDTO,
    ActualizarLoteDTO,
    ActualizarProductoDTO,
    CrearCategoriaDTO,
    CrearLoteDTO,
    CrearProductoDTO,
    OperacionAjusteDTO,
    OperacionEntradaDTO,
    OperacionSalidaDTO,
    OperacionTrasladoDTO,
    _NO_SUMINISTRADO,
)
from apps.inventario.factoria import (
    construir_categoria_service,
    construir_inventario_service,
    construir_lote_service,
    construir_movimiento_service,
    construir_producto_service,
)
from apps.inventario.recepciones import ServicioRecepciones
from dominio.inventario.entidades import EstadoLote, TipoMovimiento
from dominio.inventario.excepciones import ValidacionInventarioError
from dominio.inventario.puertos import (
    FiltrosCategorias,
    FiltrosLotes,
    FiltrosMovimientos,
    FiltrosProductos,
    FiltrosStock,
)
from dominio.shared.value_objects import Paginacion
from interfaces.api.permisos import TienePermisoInventario
from interfaces.api.utilidades import obtener_actor_dominio, obtener_ip_cliente
from infraestructura.persistencia.inventario_models import RecepcionMercanciaORM

from .serializers import (
    ActualizarCategoriaSerializer,
    ActualizarLoteSerializer,
    ActualizarProductoSerializer,
    AjusteInventarioSerializer,
    CrearCategoriaSerializer,
    CrearLoteSerializer,
    CrearProductoSerializer,
    CrearRecepcionSerializer,
    EntradaInventarioSerializer,
    SalidaInventarioSerializer,
    TrasladoInventarioSerializer,
)


def _bool_opt(valor: str | None) -> bool | None:
    if valor is None or not valor.strip():
        return None
    norm = valor.strip().lower()
    if norm in ("true", "1", "activo", "activos", "si"):
        return True
    if norm in ("false", "0", "inactivo", "inactivos", "no"):
        return False
    raise ValidacionInventarioError("Valor de filtro booleano invalido.")


def _int_opt(valor: str | None, defecto: int | None, nombre: str) -> int | None:
    if valor is None or not valor.strip():
        return defecto
    try:
        return int(valor)
    except ValueError as exc:
        raise ValidacionInventarioError(f"{nombre} debe ser entero.") from exc


def _uuid_opt(valor: str | None, nombre: str) -> UUID | None:
    if valor is None or not valor.strip():
        return None
    try:
        return UUID(valor.strip())
    except ValueError as exc:
        raise ValidacionInventarioError(f"{nombre} no es un UUID valido.") from exc


def _dt_opt(valor: str | None, nombre: str, *, fin_de_dia: bool = False) -> datetime | None:
    if valor is None or not valor.strip():
        return None
    try:
        texto = valor.strip()
        if len(texto) == 10:
            sufijo = "T23:59:59.999999+00:00" if fin_de_dia else "T00:00:00+00:00"
            return datetime.fromisoformat(f"{texto}{sufijo}")
        return datetime.fromisoformat(texto.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidacionInventarioError(f"{nombre} debe tener formato ISO-8601.") from exc


def _clave_idempotencia_opt(request: Request, validated_data: dict) -> str | None:
    desde_body = validated_data.get("clave_idempotencia")
    desde_header = request.headers.get("Idempotency-Key")
    cruda = (desde_header or desde_body or "").strip()
    return cruda[:120] if cruda else None


def _paginar_dict(res) -> dict[str, object]:
    return {
        "total": res.total,
        "pagina": res.pagina,
        "tamano_pagina": res.tamano_pagina,
        "total_paginas": res.total_paginas,
        "resultados": [asdict(i) for i in res.items],
    }


class CategoriasColeccionView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Inventario"], summary="Listar categorias de producto")
    def get(self, request: Request) -> Response:
        actor = obtener_actor_dominio(request)
        p = request.query_params
        res = construir_categoria_service().listar(
            filtros=FiltrosCategorias(
                busqueda=p.get("busqueda"),
                activo=_bool_opt(p.get("estado") or p.get("activo")),
            ),
            paginacion=Paginacion(
                pagina=_int_opt(p.get("pagina"), 1, "pagina") or 1,
                tamano_pagina=_int_opt(p.get("tamano_pagina"), 50, "tamano_pagina") or 50,
            ),
            actor=actor,
        )
        return Response(_paginar_dict(res), status=status.HTTP_200_OK)

    @extend_schema(tags=["Inventario"], summary="Crear categoria", request=CrearCategoriaSerializer)
    def post(self, request: Request) -> Response:
        s = CrearCategoriaSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        creada = construir_categoria_service().crear(
            dto=CrearCategoriaDTO(**s.validated_data),
            actor=obtener_actor_dominio(request),
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(creada), status=status.HTTP_201_CREATED)


class CategoriaDetalleView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Inventario"], summary="Obtener detalle de categoria")
    def get(self, request: Request, categoria_id: UUID) -> Response:
        cat = construir_categoria_service().obtener(
            categoria_id=categoria_id, actor=obtener_actor_dominio(request)
        )
        return Response(asdict(cat))

    @extend_schema(tags=["Inventario"], summary="Actualizar categoria", request=ActualizarCategoriaSerializer)
    def patch(self, request: Request, categoria_id: UUID) -> Response:
        s = ActualizarCategoriaSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        act = construir_categoria_service().actualizar(
            categoria_id=categoria_id,
            dto=ActualizarCategoriaDTO(**s.validated_data),
            actor=obtener_actor_dominio(request),
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(act))


class CategoriaActivarView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Inventario"], summary="Activar categoria", request=None)
    def post(self, request: Request, categoria_id: UUID) -> Response:
        act = construir_categoria_service().activar(
            categoria_id=categoria_id,
            actor=obtener_actor_dominio(request),
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(act))


class CategoriaDesactivarView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Inventario"], summary="Desactivar categoria", request=None)
    def post(self, request: Request, categoria_id: UUID) -> Response:
        act = construir_categoria_service().desactivar(
            categoria_id=categoria_id,
            actor=obtener_actor_dominio(request),
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(act))


class ProductosColeccionView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Inventario"], summary="Listar productos con filtros y paginacion")
    def get(self, request: Request) -> Response:
        p = request.query_params
        res = construir_producto_service().listar(
            filtros=FiltrosProductos(
                busqueda=p.get("busqueda"),
                categoria_id=_uuid_opt(p.get("categoria"), "categoria"),
                activo=_bool_opt(p.get("estado") or p.get("activo")),
            ),
            paginacion=Paginacion(
                pagina=_int_opt(p.get("pagina"), 1, "pagina") or 1,
                tamano_pagina=_int_opt(p.get("tamano_pagina"), 20, "tamano_pagina") or 20,
            ),
            actor=obtener_actor_dominio(request),
        )
        return Response(_paginar_dict(res))

    @extend_schema(tags=["Inventario"], summary="Registrar producto SKU", request=CrearProductoSerializer)
    def post(self, request: Request) -> Response:
        s = CrearProductoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        creado = construir_producto_service().crear(
            dto=CrearProductoDTO(**s.validated_data),
            actor=obtener_actor_dominio(request),
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(creado), status=status.HTTP_201_CREATED)


class ProductoDetalleView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Inventario"], summary="Consultar detalle de producto")
    def get(self, request: Request, producto_id: UUID) -> Response:
        p = construir_producto_service().obtener(
            producto_id=producto_id, actor=obtener_actor_dominio(request)
        )
        return Response(asdict(p))

    @extend_schema(tags=["Inventario"], summary="Actualizar producto", request=ActualizarProductoSerializer)
    def patch(self, request: Request, producto_id: UUID) -> Response:
        s = ActualizarProductoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        act = construir_producto_service().actualizar(
            producto_id=producto_id,
            dto=ActualizarProductoDTO(
                sku=d.get("sku"),
                nombre=d.get("nombre"),
                categoria_id=d.get("categoria_id"),
                unidad_medida=d.get("unidad_medida"),
                peso_kg=d.get("peso_kg"),
                codigo_barras=d["codigo_barras"] if "codigo_barras" in request.data else _NO_SUMINISTRADO,
                ubicacion_principal_id=(
                    d["ubicacion_principal_id"]
                    if "ubicacion_principal_id" in request.data
                    else _NO_SUMINISTRADO
                ),
                stock_minimo=d.get("stock_minimo"),
                requiere_vencimiento=d.get("requiere_vencimiento"),
            ),
            actor=obtener_actor_dominio(request),
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(act))


class ProductoActivarView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Inventario"], summary="Activar producto", request=None)
    def post(self, request: Request, producto_id: UUID) -> Response:
        return Response(
            asdict(
                construir_producto_service().activar(
                    producto_id=producto_id,
                    actor=obtener_actor_dominio(request),
                    ip_origen=obtener_ip_cliente(request),
                )
            )
        )


class ProductoDesactivarView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Inventario"], summary="Desactivar producto", request=None)
    def post(self, request: Request, producto_id: UUID) -> Response:
        return Response(
            asdict(
                construir_producto_service().desactivar(
                    producto_id=producto_id,
                    actor=obtener_actor_dominio(request),
                    ip_origen=obtener_ip_cliente(request),
                )
            )
        )


class ProductoExistenciasView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Inventario"], summary="Consultar existencias de un producto por ubicacion")
    def get(self, request: Request, producto_id: UUID) -> Response:
        items = construir_producto_service().consultar_existencias(
            producto_id=producto_id, actor=obtener_actor_dominio(request)
        )
        return Response([asdict(i) for i in items])


class LotesColeccionView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Inventario"], summary="Listar lotes con filtros")
    def get(self, request: Request) -> Response:
        p = request.query_params
        est_raw = (p.get("estado") or "").strip().upper()
        estado = EstadoLote(est_raw) if est_raw in EstadoLote._value2member_map_ else None
        res = construir_lote_service().listar(
            filtros=FiltrosLotes(
                producto_id=_uuid_opt(p.get("producto"), "producto"),
                estado=estado,
                busqueda=p.get("busqueda"),
                proximos_vencer_dias=_int_opt(p.get("proximos_dias"), None, "proximos_dias"),
            ),
            paginacion=Paginacion(
                pagina=_int_opt(p.get("pagina"), 1, "pagina") or 1,
                tamano_pagina=_int_opt(p.get("tamano_pagina"), 20, "tamano_pagina") or 20,
            ),
            actor=obtener_actor_dominio(request),
        )
        return Response(_paginar_dict(res))

    @extend_schema(tags=["Inventario"], summary="Registrar lote", request=CrearLoteSerializer)
    def post(self, request: Request) -> Response:
        s = CrearLoteSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        creado = construir_lote_service().crear(
            dto=CrearLoteDTO(
                producto_id=d["producto_id"],
                codigo_lote=d["codigo_lote"],
                fecha_ingreso=d["fecha_ingreso"],
                fecha_vencimiento=d.get("fecha_vencimiento"),
                estado=EstadoLote(d["estado"]),
            ),
            actor=obtener_actor_dominio(request),
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(creado), status=status.HTTP_201_CREATED)


class LoteDetalleView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Inventario"], summary="Consultar detalle de lote")
    def get(self, request: Request, lote_id: UUID) -> Response:
        return Response(
            asdict(
                construir_lote_service().obtener(
                    lote_id=lote_id, actor=obtener_actor_dominio(request)
                )
            )
        )

    @extend_schema(tags=["Inventario"], summary="Actualizar lote", request=ActualizarLoteSerializer)
    def patch(self, request: Request, lote_id: UUID) -> Response:
        s = ActualizarLoteSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        act = construir_lote_service().actualizar(
            lote_id=lote_id,
            dto=ActualizarLoteDTO(
                fecha_vencimiento=(
                    d["fecha_vencimiento"] if "fecha_vencimiento" in request.data else _NO_SUMINISTRADO
                ),
                estado=EstadoLote(d["estado"]) if d.get("estado") else None,
            ),
            actor=obtener_actor_dominio(request),
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(act))


class ExistenciasColeccionView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Inventario"], summary="Consultar existencias por producto y ubicacion")
    def get(self, request: Request) -> Response:
        p = request.query_params
        res = construir_inventario_service().listar_existencias(
            filtros=FiltrosStock(
                producto_id=_uuid_opt(p.get("producto"), "producto"),
                ubicacion_id=_uuid_opt(p.get("ubicacion"), "ubicacion"),
                almacen_id=_uuid_opt(p.get("almacen"), "almacen"),
                pasillo_id=_uuid_opt(p.get("pasillo"), "pasillo"),
                estante=p.get("estante"),
                nivel=_int_opt(p.get("nivel"), None, "nivel"),
                lote_id=_uuid_opt(p.get("lote"), "lote"),
                solo_con_stock=bool(_bool_opt(p.get("solo_con_stock"))),
                busqueda=p.get("busqueda"),
            ),
            paginacion=Paginacion(
                pagina=_int_opt(p.get("pagina"), 1, "pagina") or 1,
                tamano_pagina=_int_opt(p.get("tamano_pagina"), 20, "tamano_pagina") or 20,
            ),
            actor=obtener_actor_dominio(request),
        )
        return Response(_paginar_dict(res))


class UbicacionExistenciasView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Inventario"], summary="Consultar existencias reales en una ubicacion")
    def get(self, request: Request, ubicacion_id: UUID) -> Response:
        items = construir_inventario_service().existencias_por_ubicacion(
            ubicacion_id=ubicacion_id, actor=obtener_actor_dominio(request)
        )
        return Response([asdict(i) for i in items])


class ResumenInventarioView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Inventario"], summary="Metricas consolidadas del inventario")
    def get(self, request: Request) -> Response:
        dias = _int_opt(request.query_params.get("dias"), 30, "dias") or 30
        resumen = construir_inventario_service().obtener_resumen(
            actor=obtener_actor_dominio(request), dias_vencimiento=dias
        )
        return Response(asdict(resumen))


class EstadosMapaUbicacionesView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(
        tags=["Inventario"],
        summary="Estado agregado de stock por ubicacion para el mapa del almacen",
        parameters=[OpenApiParameter("almacen", str, required=False)],
    )
    def get(self, request: Request) -> Response:
        almacen_id = _uuid_opt(request.query_params.get("almacen"), "almacen")
        estados = construir_inventario_service().obtener_estados_ubicaciones(
            actor=obtener_actor_dominio(request), almacen_id=almacen_id
        )
        return Response(estados)


class AlertasStockView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Inventario"], summary="Alertas de productos con stock bajo o agotados")
    def get(self, request: Request) -> Response:
        alertas = construir_inventario_service().obtener_alertas(
            actor=obtener_actor_dominio(request)
        )
        return Response([asdict(a) for a in alertas])


class ProximosVencerView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(
        tags=["Inventario"],
        summary="Lotes proximos a vencer",
        parameters=[OpenApiParameter("dias", int, required=False)],
    )
    def get(self, request: Request) -> Response:
        dias = _int_opt(request.query_params.get("dias"), 30, "dias") or 30
        lotes = construir_lote_service().listar_proximos_vencer(
            dias=dias, actor=obtener_actor_dominio(request)
        )
        return Response([asdict(l) for l in lotes])


class CandidatosPickingView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(
        tags=["Inventario"],
        summary="Candidatos de ubicacion y lote (FIFO/FEFO) para el motor de picking",
        parameters=[
            OpenApiParameter("producto", str, required=True),
            OpenApiParameter("almacen", str, required=False),
        ],
    )
    def get(self, request: Request) -> Response:
        producto_id = _uuid_opt(request.query_params.get("producto"), "producto")
        if producto_id is None:
            raise ValidacionInventarioError("El parametro producto (UUID) es obligatorio.")
        almacen_id = _uuid_opt(request.query_params.get("almacen"), "almacen")
        candidatos = construir_inventario_service().consultar_candidatos_picking(
            producto_id=producto_id,
            almacen_id=almacen_id,
            actor=obtener_actor_dominio(request),
        )
        return Response([asdict(c) for c in candidatos])


class MovimientosColeccionView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Movimientos"], summary="Historial filtrable de movimientos de inventario")
    def get(self, request: Request) -> Response:
        p = request.query_params
        tipo_raw = (p.get("tipo") or "").strip().upper()
        tipo = TipoMovimiento(tipo_raw) if tipo_raw in TipoMovimiento._value2member_map_ else None
        res = construir_movimiento_service().listar(
            filtros=FiltrosMovimientos(
                producto_id=_uuid_opt(p.get("producto"), "producto"),
                tipo=tipo,
                usuario_id=_uuid_opt(p.get("usuario"), "usuario"),
                ubicacion_id=_uuid_opt(p.get("ubicacion"), "ubicacion"),
                fecha_desde=_dt_opt(p.get("fecha_desde"), "fecha_desde"),
                fecha_hasta=_dt_opt(p.get("fecha_hasta"), "fecha_hasta", fin_de_dia=True),
                busqueda=p.get("busqueda"),
            ),
            paginacion=Paginacion(
                pagina=_int_opt(p.get("pagina"), 1, "pagina") or 1,
                tamano_pagina=_int_opt(p.get("tamano_pagina"), 20, "tamano_pagina") or 20,
            ),
            actor=obtener_actor_dominio(request),
        )
        return Response(_paginar_dict(res))


class MovimientoDetalleView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Movimientos"], summary="Consultar detalle de movimiento")
    def get(self, request: Request, movimiento_id: UUID) -> Response:
        return Response(
            asdict(
                construir_movimiento_service().obtener(
                    movimiento_id=movimiento_id, actor=obtener_actor_dominio(request)
                )
            )
        )


class RegistrarEntradaView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Movimientos"], summary="Registrar entrada de inventario", request=EntradaInventarioSerializer)
    def post(self, request: Request) -> Response:
        s = EntradaInventarioSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = dict(s.validated_data)
        d["clave_idempotencia"] = _clave_idempotencia_opt(request, d)
        mov = construir_movimiento_service().registrar_entrada(
            dto=OperacionEntradaDTO(**d),
            actor=obtener_actor_dominio(request),
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(mov), status=status.HTTP_201_CREATED)


class RegistrarSalidaView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Movimientos"], summary="Registrar salida de inventario", request=SalidaInventarioSerializer)
    def post(self, request: Request) -> Response:
        s = SalidaInventarioSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = dict(s.validated_data)
        d["clave_idempotencia"] = _clave_idempotencia_opt(request, d)
        mov = construir_movimiento_service().registrar_salida(
            dto=OperacionSalidaDTO(**d),
            actor=obtener_actor_dominio(request),
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(mov), status=status.HTTP_201_CREATED)


class RegistrarAjusteView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Movimientos"], summary="Registrar ajuste positivo o negativo", request=AjusteInventarioSerializer)
    def post(self, request: Request) -> Response:
        s = AjusteInventarioSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        mov = construir_movimiento_service().registrar_ajuste(
            dto=OperacionAjusteDTO(
                producto_id=d["producto_id"],
                ubicacion_id=d["ubicacion_id"],
                lote_id=d.get("lote_id"),
                tipo=TipoMovimiento(d["tipo"]),
                cantidad=d["cantidad"],
                motivo=d["motivo"],
                referencia_documental=d.get("referencia_documental", ""),
                clave_idempotencia=_clave_idempotencia_opt(request, d),
            ),
            actor=obtener_actor_dominio(request),
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(mov), status=status.HTTP_201_CREATED)


class RegistrarTrasladoView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Movimientos"], summary="Registrar traslado atomico entre ubicaciones", request=TrasladoInventarioSerializer)
    def post(self, request: Request) -> Response:
        s = TrasladoInventarioSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = dict(s.validated_data)
        d["clave_idempotencia"] = _clave_idempotencia_opt(request, d)
        mov = construir_movimiento_service().registrar_traslado(
            dto=OperacionTrasladoDTO(**d),
            actor=obtener_actor_dominio(request),
            ip_origen=obtener_ip_cliente(request),
        )
        return Response(asdict(mov), status=status.HTTP_201_CREATED)


class RecepcionesView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Recepciones"], summary="Listar recepciones")
    def get(self, request: Request) -> Response:
        consulta = RecepcionMercanciaORM.objects.prefetch_related("lineas__producto", "lineas__ubicacion_destino", "lineas__lote")
        estado = request.query_params.get("estado")
        if estado:
            consulta = consulta.filter(estado=estado)
        return Response([ServicioRecepciones.serializar(item) for item in consulta[:200]])

    @extend_schema(tags=["Recepciones"], summary="Registrar recepción y diferencias", request=CrearRecepcionSerializer)
    def post(self, request: Request) -> Response:
        serializer = CrearRecepcionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        datos = serializer.validated_data
        recepcion = ServicioRecepciones.crear(
            actor=request.user,
            proveedor=datos["proveedor"],
            referencia=datos["referencia_documental"],
            lineas=datos["lineas"],
        )
        return Response(ServicioRecepciones.serializar(recepcion), status=status.HTTP_201_CREATED)


class ConfirmarRecepcionView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoInventario)

    @extend_schema(tags=["Recepciones"], summary="Confirmar recepción y registrar existencias")
    def post(self, request: Request, recepcion_id: UUID) -> Response:
        recepcion = ServicioRecepciones.confirmar(recepcion_id=recepcion_id, actor=request.user)
        return Response(ServicioRecepciones.serializar(recepcion))
