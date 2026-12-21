"""Resumen operativo consolidado por rol para la pantalla de inicio WMS."""

from __future__ import annotations

from dataclasses import asdict

from django.db.models import Count, Q
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.inventario.factoria import construir_inventario_service
from infraestructura.persistencia.inventario_repositorios import (
    RepositorioMovimientosDjango,
)
from dominio.usuarios.entidades import RolUsuario
from infraestructura.persistencia.almacenes_models import (
    AlmacenORM,
    PasilloORM,
    UbicacionORM,
)
from infraestructura.persistencia.modelos_base import RegistroAuditoriaORM
from infraestructura.persistencia.usuarios_models import UsuarioORM
from infraestructura.persistencia.ordenes_models import OrdenPedidoORM
from infraestructura.persistencia.picking_models import TareaPickingORM
from infraestructura.persistencia.inventario_models import RecepcionMercanciaORM
from infraestructura.persistencia.ordenes_models import DespachoORM
from dominio.inventario.puertos import FiltrosMovimientos
from dominio.shared.value_objects import Paginacion
from interfaces.api.utilidades import obtener_actor_dominio


class DashboardResumenView(APIView):
    """Entrega unicamente metricas reales acordes al rol autenticado."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        tags=["Dashboard"],
        summary="Resumen operativo del tablero principal segun rol",
    )
    def get(self, request: Request) -> Response:
        actor = obtener_actor_dominio(request)
        rol = actor.rol_codigo

        if rol == RolUsuario.OPERARIO:
            return Response(
                {
                    "rol": rol.value,
                    "usuario_nombre": actor.nombre_completo,
                }
            )

        servicio_inv = construir_inventario_service()
        resumen_inv, alertas_todas = servicio_inv.obtener_resumen_y_alertas(actor=actor)
        alertas = alertas_todas[:5]
        movimientos_res = RepositorioMovimientosDjango().listar_paginado(
            FiltrosMovimientos(), Paginacion(pagina=1, tamano_pagina=6)
        )
        metricas_almacen = AlmacenORM.objects.aggregate(
            total=Count("id"), activos=Count("id", filter=Q(activo=True))
        )
        metricas_pasillo = PasilloORM.objects.aggregate(
            activos=Count("id", filter=Q(activo=True))
        )
        metricas_ubicacion = UbicacionORM.objects.aggregate(
            total=Count("id"), activos=Count("id", filter=Q(activo=True))
        )
        metricas_usuarios = UsuarioORM.objects.aggregate(
            total=Count("id"),
            activos=Count("id", filter=Q(is_active=True)),
            inactivos=Count("id", filter=Q(is_active=False)),
            operarios_activos=Count("id", filter=Q(is_active=True, rol__codigo=RolUsuario.OPERARIO.value)),
        )

        payload: dict[str, object] = {
            "rol": rol.value,
            "usuario_nombre": actor.nombre_completo,
            "almacenes": {
                "total": metricas_almacen["total"],
                "activos": metricas_almacen["activos"],
                "pasillos_activos": metricas_pasillo["activos"],
                "ubicaciones_activas": metricas_ubicacion["activos"],
                "ubicaciones_total": metricas_ubicacion["total"],
            },
            "inventario": asdict(resumen_inv),
            "alertas_destacadas": [asdict(a) for a in alertas],
            "ultimos_movimientos": [
                {
                    "id": str(d.movimiento.id),
                    "tipo": d.movimiento.tipo.value,
                    "producto_sku": d.producto_sku,
                    "producto_nombre": d.producto_nombre,
                    "cantidad": str(d.movimiento.cantidad),
                    "fecha": d.movimiento.fecha.isoformat(),
                    "usuario_nombre": d.usuario_nombre,
                    "ubicacion_origen_codigo": d.ubicacion_origen_codigo,
                    "ubicacion_destino_codigo": d.ubicacion_destino_codigo,
                }
                for d in movimientos_res.items
            ],
            "operarios_activos": metricas_usuarios["operarios_activos"],
            "operacion": {
                "ordenes_pendientes": OrdenPedidoORM.objects.filter(eliminado=False, estado__in=["PENDIENTE", "EN_PREPARACION"]).count(),
                "picking_en_ejecucion": TareaPickingORM.objects.filter(eliminado=False, estado__in=["ASIGNADA", "EN_CURSO"]).count(),
                "recepciones_pendientes": RecepcionMercanciaORM.objects.filter(eliminado=False, estado="BORRADOR").count(),
                "despachos_preparados": DespachoORM.objects.filter(eliminado=False, estado="PREPARADO").count(),
            },
        }

        if rol == RolUsuario.ADMINISTRADOR:
            payload["usuarios"] = {
                "total": metricas_usuarios["total"],
                "activos": metricas_usuarios["activos"],
                "inactivos": metricas_usuarios["inactivos"],
            }
            payload["actividad_reciente"] = [
                {
                    "id": str(r.id),
                    "entidad": r.entidad,
                    "accion": r.accion,
                    "creado_en": r.creado_en.isoformat(),
                    "detalles": r.datos_nuevos,
                }
                for r in RegistroAuditoriaORM.objects.all()[:8]
            ]

        return Response(payload)
