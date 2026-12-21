"""Adaptador de lectura y escritura para pedidos y disponibilidad."""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal
from uuid import UUID

from django.db.models import Q
from django.db.models import Sum
from django.utils import timezone

from .almacenes_models import AlmacenORM
from .inventario_models import ProductoORM, StockUbicacionORM
from .ordenes_models import ClienteORM, LineaOrdenORM, OrdenPedidoORM


class RepositorioOrdenesDjango:
    """Implementa las consultas del módulo de órdenes con lotes de lectura."""

    def obtener_cliente(self, cliente_id: UUID) -> ClienteORM | None:
        return ClienteORM.objects.filter(id=cliente_id, activo=True).first()

    def listar_clientes(self, q: str = "") -> list[ClienteORM]:
        consulta = ClienteORM.objects.filter(activo=True)
        if q:
            consulta = consulta.filter(nombre__icontains=q) | consulta.filter(codigo__icontains=q)
        return list(consulta.order_by("nombre", "codigo")[:200])

    def guardar_cliente(self, cliente: ClienteORM) -> ClienteORM:
        cliente.save(force_insert=True)
        return cliente

    def obtener_almacen(self, almacen_id: UUID) -> AlmacenORM | None:
        return AlmacenORM.objects.filter(id=almacen_id, activo=True).first()

    def productos_activos(self, ids: Iterable[UUID]) -> dict[UUID, ProductoORM]:
        return {
            producto.id: producto
            for producto in ProductoORM.objects.filter(id__in=tuple(ids), activo=True)
        }

    def existe_numero(self, numero: str) -> bool:
        return OrdenPedidoORM.objects.filter(numero=numero).exists()

    def guardar(self, orden: OrdenPedidoORM, lineas: list[LineaOrdenORM]) -> OrdenPedidoORM:
        orden.save(force_insert=True)
        LineaOrdenORM.objects.bulk_create(lineas)
        return self.obtener(orden.id)  # type: ignore[return-value]

    def obtener(self, orden_id: UUID) -> OrdenPedidoORM | None:
        return (
            OrdenPedidoORM.objects.select_related("cliente", "almacen")
            .prefetch_related("lineas__producto")
            .filter(id=orden_id)
            .first()
        )

    def listar(self, *, estado: str = "", q: str = "", limite: int = 100) -> list[OrdenPedidoORM]:
        consulta = OrdenPedidoORM.objects.select_related("cliente", "almacen").prefetch_related(
            "lineas__producto"
        )
        if estado:
            consulta = consulta.filter(estado=estado)
        if q:
            consulta = consulta.filter(numero__icontains=q) | consulta.filter(
                cliente__nombre__icontains=q
            )
        return list(consulta.order_by("fecha_requerida", "-prioridad", "creado_en")[:limite])

    def disponibilidad_por_ordenes(
        self, ordenes: Iterable[OrdenPedidoORM]
    ) -> dict[tuple[UUID, UUID], Decimal]:
        pares = {
            (orden.almacen_id, linea.producto_id)
            for orden in ordenes
            for linea in orden.lineas.all()
        }
        if not pares:
            return {}
        almacen_ids = {almacen_id for almacen_id, _ in pares}
        producto_ids = {producto_id for _, producto_id in pares}
        filas = (
            StockUbicacionORM.objects.filter(
                ubicacion__almacen_id__in=almacen_ids,
                producto_id__in=producto_ids,
                ubicacion__activo=True,
            )
            .filter(Q(lote__isnull=True) | Q(lote__estado="DISPONIBLE"))
            .filter(
                Q(lote__fecha_vencimiento__isnull=True)
                | Q(lote__fecha_vencimiento__gte=timezone.localdate())
            )
            .values("ubicacion__almacen_id", "producto_id")
            .annotate(total=Sum("cantidad_disponible"))
        )
        return {
            (fila["ubicacion__almacen_id"], fila["producto_id"]): fila["total"] or Decimal("0")
            for fila in filas
        }
