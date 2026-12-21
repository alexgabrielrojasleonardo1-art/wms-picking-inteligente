"""Manejadores de negocio para los eventos publicados por picking."""

from __future__ import annotations

from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db import transaction
from django.db.models import Sum

from infraestructura.persistencia.inventario_models import StockUbicacionORM
from infraestructura.persistencia.ordenes_models import OrdenPedidoORM
from infraestructura.persistencia.picking_models import LineaTareaPickingORM, TareaPickingORM
from infraestructura.persistencia.models import EventoPickingProcesadoORM


class EventoPickingInvalido(ValueError):
    """El sobre o el tipo de evento no cumple el contrato publicado."""


def _uuid(valor: Any, campo: str, *, opcional: bool = False) -> UUID | None:
    if valor is None and opcional:
        return None
    try:
        return UUID(str(valor))
    except (ValueError, TypeError, AttributeError) as exc:
        raise EventoPickingInvalido(f"{campo} debe ser un UUID válido.") from exc


def procesar_evento_picking(carga: dict[str, Any]) -> dict[str, Any]:
    """Valida estado persistido y registra una proyección de negocio idempotente.

    La reserva, salida física, estado de orden y métricas se confirman en la
    transacción síncrona de picking. Este consumidor verifica esos hechos y
    deja un recibo durable para auditoría y reentregas de Celery.
    """
    if not isinstance(carga, dict) or not isinstance(carga.get("datos", {}), dict):
        raise EventoPickingInvalido("El evento debe ser un objeto con datos tipo objeto.")
    evento_id = _uuid(carga.get("evento_id"), "evento_id")
    assert evento_id is not None
    nombre = carga.get("nombre")
    if nombre not in {"TareaAsignada", "TareaCompletada", "ProductoAgotado"}:
        raise EventoPickingInvalido(f"Evento de picking no soportado: {nombre!r}.")
    agregado_id = _uuid(carga.get("agregado_id"), "agregado_id", opcional=True)
    datos = carga.get("datos", {})

    with transaction.atomic():
        recibo, creado = EventoPickingProcesadoORM.objects.get_or_create(
            evento_id=evento_id,
            defaults={
                "nombre": nombre,
                "agregado_id": agregado_id,
                "carga": carga,
                "resultado": {},
            },
        )
        if not creado:
            if (
                recibo.nombre != nombre
                or recibo.agregado_id != agregado_id
                or recibo.carga != carga
            ):
                raise EventoPickingInvalido("El evento_id ya se registró con otro contenido.")
            return {"evento_id": str(evento_id), "duplicado": True, **recibo.resultado}

        if nombre in {"TareaAsignada", "TareaCompletada"}:
            tarea_id = agregado_id
            if tarea_id is None:
                tarea_id = _uuid(datos.get("tarea_id"), "datos.tarea_id")
            tarea = TareaPickingORM.objects.select_related("orden").get(id=tarea_id)
            if nombre == "TareaAsignada":
                operario_id = _uuid(datos.get("operario_id"), "datos.operario_id")
                orden_id = _uuid(datos.get("orden_id"), "datos.orden_id")
                ordenes_tarea = set(tarea.ordenes_lote.values_list("id", flat=True)) or {tarea.orden_id}
                if tarea.operario_id != operario_id or orden_id not in ordenes_tarea:
                    raise EventoPickingInvalido("La tarea no coincide con el operario y la orden publicados.")
                if tarea.estado not in {
                    TareaPickingORM.Estado.ASIGNADA,
                    TareaPickingORM.Estado.EN_CURSO,
                    TareaPickingORM.Estado.COMPLETADA,
                }:
                    raise EventoPickingInvalido("La tarea asignada no está en un estado operativo válido.")
                resultado = {
                    "tarea_id": str(tarea.id),
                    "orden_id": str(tarea.orden_id),
                    "operario_id": str(tarea.operario_id),
                    "estado_actual": tarea.estado,
                }
            else:
                if tarea.estado != TareaPickingORM.Estado.COMPLETADA or not tarea.completada_en:
                    raise RuntimeError("La tarea aún no refleja el estado completado; se puede reintentar.")
                lineas = LineaTareaPickingORM.objects.filter(parada__tarea_id=tarea.id, confirmada=True)
                agregado = lineas.aggregate(
                    unidades=Sum("cantidad_confirmada"),
                )
                resultado = {
                    "tarea_id": str(tarea.id),
                    "orden_id": str(tarea.orden_id),
                    "estado_orden": tarea.orden.estado,
                    "lineas_confirmadas": lineas.count(),
                    "unidades_confirmadas": str(agregado["unidades"] or Decimal("0")),
                    "completada_en": tarea.completada_en.isoformat(),
                }
        else:
            producto_id = _uuid(datos.get("producto_id") or agregado_id, "datos.producto_id")
            almacen_id = _uuid(datos.get("almacen_id"), "datos.almacen_id")
            saldo = StockUbicacionORM.objects.filter(
                ubicacion__almacen_id=almacen_id, producto_id=producto_id
            ).aggregate(disponible=Sum("cantidad_disponible"), reservado=Sum("cantidad_reservada"))
            resultado = {
                "producto_id": str(producto_id),
                "almacen_id": str(almacen_id),
                "cantidad_disponible": str(saldo["disponible"] or Decimal("0")),
                "cantidad_reservada": str(saldo["reservado"] or Decimal("0")),
                "agotado_al_procesar": not (saldo["disponible"] or saldo["reservado"]),
            }

        recibo.resultado = resultado
        recibo.save(update_fields=["resultado"])
        return {"evento_id": str(evento_id), "duplicado": False, **resultado}
