"""Adaptador transaccional de picking sobre PostgreSQL y Django ORM."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db.models import F, Q, Sum
from django.utils import timezone

from .inventario_models import StockUbicacionORM
from .ordenes_models import LineaOrdenORM, OrdenPedidoORM
from .picking_models import LineaTareaPickingORM, OrdenTareaPickingORM, ParadaPickingORM, TareaPickingORM
from .usuarios_models import UsuarioORM


class RepositorioPickingDjango:
    def bloquear_ordenes(self, orden_ids: list[UUID]) -> list[OrdenPedidoORM]:
        return list(
            OrdenPedidoORM.objects.select_for_update()
            .select_related("almacen")
            .prefetch_related("lineas__producto")
            .filter(id__in=orden_ids)
            .order_by("id")
        )

    def bloquear_orden(self, orden_id: UUID) -> OrdenPedidoORM | None:
        return (
            OrdenPedidoORM.objects.select_for_update()
            .select_related("almacen")
            .prefetch_related("lineas__producto")
            .filter(id=orden_id)
            .first()
        )

    def bloquear_operario(self, operario_id: UUID) -> UsuarioORM | None:
        return (
            UsuarioORM.objects.select_for_update()
            .select_related("rol")
            .filter(id=operario_id, rol__codigo="OPERARIO", is_active=True)
            .first()
        )

    def bloquear_stocks(self, orden: OrdenPedidoORM) -> list[StockUbicacionORM]:
        return self.bloquear_stocks_lote([orden])

    def bloquear_stocks_lote(self, ordenes: list[OrdenPedidoORM]) -> list[StockUbicacionORM]:
        producto_ids = list({linea.producto_id for orden in ordenes for linea in orden.lineas.all()})
        almacen_ids = {orden.almacen_id for orden in ordenes}
        return list(
            StockUbicacionORM.objects.select_for_update(of=("self",))
            .select_related("producto", "lote", "ubicacion", "ubicacion__pasillo")
            .filter(
                producto_id__in=producto_ids,
                ubicacion__almacen_id__in=almacen_ids,
                ubicacion__activo=True,
                cantidad_disponible__gt=0,
            )
            .filter(Q(lote__isnull=True) | Q(lote__estado="DISPONIBLE"))
            .filter(Q(lote__fecha_vencimiento__isnull=True) | Q(lote__fecha_vencimiento__gte=timezone.localdate()))
            .order_by(
                "producto_id",
                F("lote__fecha_vencimiento").asc(nulls_last=True),
                "lote__fecha_ingreso",
                "ubicacion__pasillo__orden_secuencia",
                "ubicacion__estante",
                "ubicacion__nivel",
                "id",
            )
        )

    def existe_tarea_activa_orden(self, orden_id: UUID) -> bool:
        return TareaPickingORM.objects.filter(
            Q(orden_id=orden_id) | Q(ordenes_lote__id=orden_id),
            estado__in=("ASIGNADA", "EN_CURSO"),
        ).exists()

    def reservado_activo_por_lineas(self, linea_ids: list[UUID]) -> dict[UUID, Decimal]:
        if not linea_ids:
            return {}
        filas = (
            LineaTareaPickingORM.objects.filter(
                linea_orden_id__in=linea_ids,
                confirmada=False,
                parada__tarea__estado__in=("ASIGNADA", "EN_CURSO"),
            )
            .values("linea_orden_id")
            .annotate(total=Sum("cantidad_asignada"))
        )
        return {fila["linea_orden_id"]: fila["total"] or Decimal("0") for fila in filas}

    def listar_ordenes_para_consolidacion(self) -> list[OrdenPedidoORM]:
        return list(
            OrdenPedidoORM.objects.filter(
                Q(estado__in=(OrdenPedidoORM.Estado.EN_PREPARACION, OrdenPedidoORM.Estado.COMPLETADA))
                | Q(tareas_picking__isnull=False)
                | Q(tareas_lote_picking__isnull=False)
            )
            .distinct()
            .select_related("cliente", "almacen", "despacho")
            .prefetch_related(
                "lineas__asignaciones_picking__parada__tarea__operario",
                "lineas__asignaciones_picking__parada__tarea__zona",
                "tareas_picking__operario",
                "tareas_picking__zona",
                "tareas_lote_picking__operario",
                "tareas_lote_picking__zona",
            )
            .order_by("-actualizado_en")[:100]
        )

    def operario_ocupado(self, operario_id: UUID) -> bool:
        return TareaPickingORM.objects.filter(
            operario_id=operario_id, estado__in=("ASIGNADA", "EN_CURSO")
        ).exists()

    def guardar_plan(
        self,
        tarea: TareaPickingORM,
        paradas: list[ParadaPickingORM],
        lineas: list[LineaTareaPickingORM],
        stocks: list[StockUbicacionORM],
        ordenes: list[OrdenPedidoORM] | None = None,
    ) -> TareaPickingORM:
        for stock in stocks:
            stock.save(update_fields=["cantidad_disponible", "cantidad_reservada", "actualizado_en"])
        tarea.save(force_insert=True)
        OrdenTareaPickingORM.objects.bulk_create([
            OrdenTareaPickingORM(tarea=tarea, orden=orden) for orden in (ordenes or [tarea.orden])
        ])
        ParadaPickingORM.objects.bulk_create(paradas)
        LineaTareaPickingORM.objects.bulk_create(lineas)
        return self.obtener_tarea(tarea.id)  # type: ignore[return-value]

    def obtener_tarea(self, tarea_id: UUID, *, bloquear: bool = False) -> TareaPickingORM | None:
        consulta = TareaPickingORM.objects.select_related("orden", "operario", "zona")
        if bloquear:
            consulta = consulta.select_for_update(of=("self",))
        return (
            consulta.prefetch_related(
                "paradas__ubicacion",
                "ordenes_lote",
                "paradas__lineas__linea_orden__producto",
                "paradas__lineas__linea_orden__orden",
                "paradas__lineas__stock__lote",
            )
            .filter(id=tarea_id)
            .first()
        )

    def tarea_actual_operario(self, operario_id: UUID) -> TareaPickingORM | None:
        return (
            TareaPickingORM.objects.filter(
                operario_id=operario_id, estado__in=("ASIGNADA", "EN_CURSO")
            )
            .select_related("orden", "operario", "zona")
            .prefetch_related(
                "paradas__ubicacion",
                "ordenes_lote",
                "paradas__lineas__linea_orden__producto",
                "paradas__lineas__linea_orden__orden",
                "paradas__lineas__stock__lote",
            )
            .first()
        )

    def listar_tareas(self, *, operario_id: UUID | None = None, estado: str = "") -> list[TareaPickingORM]:
        consulta = TareaPickingORM.objects.select_related("orden", "operario", "zona")
        if operario_id:
            consulta = consulta.filter(operario_id=operario_id)
        if estado:
            consulta = consulta.filter(estado=estado)
        return list(
            consulta.prefetch_related(
                "paradas__ubicacion",
                "ordenes_lote",
                "paradas__lineas__linea_orden__producto",
                "paradas__lineas__linea_orden__orden",
                "paradas__lineas__stock__lote",
            ).order_by("-creado_en")[:100]
        )

    def bloquear_linea_tarea(self, linea_id: UUID) -> LineaTareaPickingORM | None:
        return (
            LineaTareaPickingORM.objects.select_for_update(of=("self",))
            .select_related(
                "parada__tarea__orden",
                "parada__tarea__operario",
                "parada__ubicacion",
                "linea_orden__orden",
                "linea_orden__producto",
                "stock__producto",
                "stock__lote",
            )
            .filter(id=linea_id)
            .first()
        )

    def lineas_pendientes(self, tarea_id: UUID) -> bool:
        return LineaTareaPickingORM.objects.filter(parada__tarea_id=tarea_id, confirmada=False).exists()

    def total_stock_producto(self, almacen_id: UUID, producto_id: UUID) -> Decimal:
        saldo = StockUbicacionORM.objects.filter(
            ubicacion__almacen_id=almacen_id, producto_id=producto_id
        ).aggregate(
            disponible=Sum("cantidad_disponible"), reservado=Sum("cantidad_reservada")
        )
        return (saldo["disponible"] or Decimal("0")) + (saldo["reservado"] or Decimal("0"))

    def lineas_orden(self, orden_id: UUID) -> list[LineaOrdenORM]:
        return list(LineaOrdenORM.objects.select_for_update().filter(orden_id=orden_id))
