"""Endpoints para alta, consulta y disponibilidad de órdenes."""

from dataclasses import asdict
from uuid import UUID

from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.ordenes.dtos import CrearClienteDTO, CrearLineaOrdenDTO, CrearOrdenDTO
from apps.ordenes.factoria import construir_ordenes_service
from infraestructura.persistencia.inventario_models import MovimientoInventarioORM
from infraestructura.persistencia.ordenes_models import DespachoORM
from infraestructura.persistencia.picking_models import LineaTareaPickingORM, TareaPickingORM
from interfaces.api.permisos import TienePermisoOrdenes
from interfaces.api.utilidades import obtener_actor_dominio

from .serializers import CrearClienteSerializer, CrearOrdenSerializer


class ClientesView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoOrdenes)

    @extend_schema(tags=["Órdenes"], summary="Consultar clientes activos")
    def get(self, request: Request) -> Response:
        clientes = construir_ordenes_service().listar_clientes(
            actor=obtener_actor_dominio(request), q=request.query_params.get("q", "")
        )
        return Response(
            [
                {"id": str(c.id), "codigo": c.codigo, "nombre": c.nombre, "correo": c.correo, "telefono": c.telefono}
                for c in clientes
            ]
        )

    @extend_schema(tags=["Órdenes"], request=CrearClienteSerializer)
    def post(self, request: Request) -> Response:
        entrada = CrearClienteSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        cliente = construir_ordenes_service().crear_cliente(
            dto=CrearClienteDTO(**entrada.validated_data), actor=obtener_actor_dominio(request)
        )
        return Response(
            {"id": str(cliente.id), "codigo": cliente.codigo, "nombre": cliente.nombre, "correo": cliente.correo, "telefono": cliente.telefono},
            status=status.HTTP_201_CREATED,
        )


class OrdenesView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoOrdenes)

    @extend_schema(tags=["Órdenes"], summary="Listar órdenes con disponibilidad por línea")
    def get(self, request: Request) -> Response:
        estado = request.query_params.get("estado", "").strip().upper()
        permitidos = {"", "PENDIENTE", "EN_PREPARACION", "COMPLETADA", "CANCELADA"}
        if estado not in permitidos:
            raise serializers.ValidationError({"estado": "Estado de orden no válido."})
        ordenes = construir_ordenes_service().listar(
            actor=obtener_actor_dominio(request),
            estado=estado,
            q=request.query_params.get("q", ""),
        )
        return Response({"total": len(ordenes), "resultados": [asdict(orden) for orden in ordenes]})

    @extend_schema(tags=["Órdenes"], request=CrearOrdenSerializer)
    def post(self, request: Request) -> Response:
        entrada = CrearOrdenSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data
        dto = CrearOrdenDTO(
            numero=datos["numero"],
            cliente_id=datos["cliente_id"],
            almacen_id=datos["almacen_id"],
            fecha_solicitud=datos["fecha_solicitud"],
            fecha_requerida=datos["fecha_requerida"],
            prioridad=datos["prioridad"],
            observaciones=datos["observaciones"],
            lineas=tuple(
                CrearLineaOrdenDTO(producto_id=linea["producto_id"], cantidad=linea["cantidad"])
                for linea in datos["lineas"]
            ),
        )
        orden = construir_ordenes_service().crear(dto=dto, actor=obtener_actor_dominio(request))
        return Response(asdict(orden), status=status.HTTP_201_CREATED)


class OrdenDetalleView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoOrdenes)

    @extend_schema(tags=["Órdenes"], summary="Consultar una orden y su disponibilidad")
    def get(self, request: Request, orden_id: UUID) -> Response:
        orden = construir_ordenes_service().obtener(
            orden_id=orden_id, actor=obtener_actor_dominio(request)
        )
        return Response(asdict(orden))


class DespachosView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoOrdenes)

    @extend_schema(tags=["Despachos"], summary="Consultar pedidos preparados y despachados")
    def get(self, request: Request) -> Response:
        consulta = DespachoORM.objects.select_related(
            "orden__cliente", "preparado_por", "despachado_por"
        ).prefetch_related("orden__lineas__producto")
        estado = request.query_params.get("estado", "").upper()
        if estado:
            consulta = consulta.filter(estado=estado)
        filas = []
        for despacho in consulta[:200]:
            tarea_ids = list(
                TareaPickingORM.objects.filter(
                    Q(orden_id=despacho.orden_id) | Q(ordenes_lote__id=despacho.orden_id)
                )
                .distinct()
                .values_list("id", flat=True)
            )
            referencias = [str(x) for x in tarea_ids]
            producto_ids = [linea.producto_id for linea in despacho.orden.lineas.all()]
            movimientos_orden = MovimientoInventarioORM.objects.filter(
                referencia_documental__in=referencias,
                tipo=MovimientoInventarioORM.Tipo.SALIDA,
                producto_id__in=producto_ids,
            )
            movimientos_etiquetados = movimientos_orden.filter(
                motivo=f"Picking de orden {despacho.orden.numero}"
            )
            lineas_confirmadas = LineaTareaPickingORM.objects.filter(
                parada__tarea_id__in=tarea_ids,
                linea_orden__orden_id=despacho.orden_id,
                confirmada=True,
            )
            if movimientos_etiquetados.exists():
                conteo_movimientos = movimientos_etiquetados.count()
            else:
                conteo_movimientos = movimientos_orden.count()
            unidades_picking = (
                lineas_confirmadas.aggregate(total=Sum("cantidad_confirmada"))["total"] or 0
            )
            filas.append({
                "id": str(despacho.id),
                "numero": despacho.numero,
                "orden_id": str(despacho.orden_id),
                "orden": despacho.orden.numero,
                "cliente": despacho.orden.cliente.nombre,
                "estado": despacho.estado,
                "preparado_en": despacho.preparado_en.isoformat(),
                "preparado_por": despacho.preparado_por.username,
                "despachado_en": despacho.despachado_en.isoformat() if despacho.despachado_en else None,
                "despachado_por": despacho.despachado_por.username if despacho.despachado_por_id else None,
                "lineas": [{
                    "sku": linea.producto.sku,
                    "producto": linea.producto.nombre,
                    "solicitada": str(linea.cantidad_solicitada),
                    "atendida": str(linea.cantidad_atendida),
                } for linea in despacho.orden.lineas.all()],
                "movimientos_salida": conteo_movimientos,
                "unidades_despachadas": str(unidades_picking),
            })
        return Response(filas)


class ConfirmarDespachoView(APIView):
    permission_classes = (IsAuthenticated, TienePermisoOrdenes)

    @extend_schema(tags=["Despachos"], summary="Confirmar salida del pedido preparado")
    def post(self, request: Request, despacho_id: UUID) -> Response:
        with transaction.atomic():
            despacho = DespachoORM.objects.select_for_update().filter(pk=despacho_id).first()
            if despacho is None:
                from rest_framework.exceptions import NotFound
                raise NotFound("No existe el despacho solicitado.")
            if despacho.estado != DespachoORM.Estado.PREPARADO:
                raise serializers.ValidationError({"estado": "El despacho ya fue confirmado."})
            if despacho.orden.estado != "COMPLETADA":
                raise serializers.ValidationError({"orden": "La orden aún no está completa."})
            tarea_ids = list(
                TareaPickingORM.objects.filter(
                    Q(orden_id=despacho.orden_id) | Q(ordenes_lote__id=despacho.orden_id)
                )
                .distinct()
                .values_list("id", flat=True)
            )
            referencias = [str(x) for x in tarea_ids]
            producto_ids = [linea.producto_id for linea in despacho.orden.lineas.all()]
            confirmado_orden = {
                fila["linea_orden__producto_id"]: fila["total"]
                for fila in LineaTareaPickingORM.objects.filter(
                    parada__tarea_id__in=tarea_ids,
                    linea_orden__orden_id=despacho.orden_id,
                    confirmada=True,
                )
                .values("linea_orden__producto_id")
                .annotate(total=Sum("cantidad_confirmada"))
            }
            movimientos_por_tarea_producto = {
                (fila["referencia_documental"], fila["producto_id"]): fila["total"]
                for fila in MovimientoInventarioORM.objects.filter(
                    referencia_documental__in=referencias,
                    tipo=MovimientoInventarioORM.Tipo.SALIDA,
                    producto_id__in=producto_ids,
                )
                .values("referencia_documental", "producto_id")
                .annotate(total=Sum("cantidad"))
            }
            confirmado_por_tarea_producto = {
                (str(fila["parada__tarea_id"]), fila["linea_orden__producto_id"]): fila["total"]
                for fila in LineaTareaPickingORM.objects.filter(
                    parada__tarea_id__in=tarea_ids,
                    confirmada=True,
                    linea_orden__producto_id__in=producto_ids,
                )
                .values("parada__tarea_id", "linea_orden__producto_id")
                .annotate(total=Sum("cantidad_confirmada"))
            }
            for linea in despacho.orden.lineas.all():
                if confirmado_orden.get(linea.producto_id, 0) != linea.cantidad_atendida:
                    raise serializers.ValidationError({
                        "inventario": "Las líneas confirmadas de picking no coinciden con las cantidades atendidas de la orden."
                    })
                for tarea_id in tarea_ids:
                    clave = (str(tarea_id), linea.producto_id)
                    confirmado_tarea = confirmado_por_tarea_producto.get(clave, 0)
                    if confirmado_tarea and movimientos_por_tarea_producto.get(clave, 0) != confirmado_tarea:
                        raise serializers.ValidationError({
                            "inventario": "Las cantidades de salida en inventario no coinciden con las tareas de picking."
                        })
            despacho.estado = DespachoORM.Estado.DESPACHADO
            despacho.despachado_en = timezone.now()
            despacho.despachado_por = request.user
            despacho.actualizado_por_id = request.user.id
            despacho.save(update_fields=["estado", "despachado_en", "despachado_por", "actualizado_por_id", "actualizado_en"])
        return Response({"id": str(despacho.id), "numero": despacho.numero, "estado": despacho.estado, "despachado_en": despacho.despachado_en.isoformat(), "despachado_por": request.user.username})
