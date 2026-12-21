"""Casos de uso de recepción con confirmación atómica de inventario."""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from infraestructura.persistencia.almacenes_models import UbicacionORM
from infraestructura.persistencia.inventario_models import (
    LineaRecepcionORM,
    LoteORM,
    MovimientoInventarioORM,
    ProductoORM,
    RecepcionMercanciaORM,
    StockUbicacionORM,
)


class ServicioRecepciones:
    @staticmethod
    def crear(*, actor, proveedor: str, referencia: str, lineas: list[dict]) -> RecepcionMercanciaORM:
        if not lineas:
            raise ValidationError({"lineas": "La recepción debe incluir al menos una línea."})
        with transaction.atomic():
            recepcion = RecepcionMercanciaORM.objects.create(
                codigo=f"REC-{timezone.localdate():%Y%m%d}-{uuid4().hex[:8].upper()}",
                proveedor=proveedor.strip(),
                referencia_documental=referencia.strip(),
                creado_por_id=actor.id,
                actualizado_por_id=actor.id,
            )
            for datos in lineas:
                producto = ProductoORM.objects.filter(pk=datos["producto_id"], activo=True).first()
                ubicacion = UbicacionORM.objects.filter(pk=datos["ubicacion_destino_id"], activo=True).first()
                if producto is None:
                    raise ValidationError({"lineas": "Producto inexistente o inactivo."})
                if ubicacion is None:
                    raise ValidationError({"lineas": "Ubicación inexistente o inactiva."})
                lote_id = datos.get("lote_id")
                codigo_nuevo = (datos.get("codigo_lote_nuevo") or "").strip().upper()
                vencimiento = datos.get("vencimiento_lote_nuevo")
                if lote_id and codigo_nuevo:
                    raise ValidationError({"lineas": "Selecciona un lote existente o informa uno nuevo, no ambos."})
                lote = LoteORM.objects.filter(pk=lote_id, producto=producto).first() if lote_id else None
                if lote_id and lote is None:
                    raise ValidationError({"lineas": "El lote no existe o pertenece a otro producto."})
                if vencimiento and vencimiento <= timezone.localdate() and Decimal(str(datos["cantidad_recibida"])) > 0:
                    raise ValidationError({"lineas": "No se puede recibir una cantidad positiva en un lote vencido."})
                if producto.requiere_vencimiento and not lote and not vencimiento and Decimal(str(datos["cantidad_recibida"])) > 0:
                    raise ValidationError({"lineas": "Este producto requiere fecha de vencimiento para el lote recibido."})
                LineaRecepcionORM.objects.create(
                    recepcion=recepcion,
                    producto=producto,
                    ubicacion_destino=ubicacion,
                    lote=lote,
                    codigo_lote_nuevo=codigo_nuevo,
                    vencimiento_lote_nuevo=vencimiento,
                    cantidad_esperada=datos["cantidad_esperada"],
                    cantidad_recibida=datos["cantidad_recibida"],
                    creado_por_id=actor.id,
                    actualizado_por_id=actor.id,
                )
        return recepcion

    @staticmethod
    def confirmar(*, recepcion_id, actor) -> RecepcionMercanciaORM:
        with transaction.atomic():
            recepcion = RecepcionMercanciaORM.objects.select_for_update().filter(pk=recepcion_id).first()
            if recepcion is None:
                raise NotFound("No existe la recepción solicitada.")
            if recepcion.estado == RecepcionMercanciaORM.Estado.CONFIRMADA:
                raise ValidationError({"estado": "La recepción ya fue confirmada."})
            lineas = list(
                recepcion.lineas.select_related("producto", "ubicacion_destino", "lote").order_by("id")
            )
            if not lineas:
                raise ValidationError({"lineas": "La recepción no contiene líneas."})
            for linea in lineas:
                cantidad = linea.cantidad_recibida
                if cantidad <= Decimal("0"):
                    continue
                lote = linea.lote
                if not lote and linea.codigo_lote_nuevo:
                    fecha_ingreso = timezone.localdate()
                    lote, creado = LoteORM.objects.get_or_create(
                        producto=linea.producto,
                        codigo_lote=linea.codigo_lote_nuevo,
                        defaults={
                            "fecha_ingreso": fecha_ingreso,
                            "fecha_vencimiento": linea.vencimiento_lote_nuevo,
                            "estado": LoteORM.Estado.DISPONIBLE,
                            "creado_por_id": actor.id,
                            "actualizado_por_id": actor.id,
                        },
                    )
                    if not creado and lote.fecha_vencimiento != linea.vencimiento_lote_nuevo:
                        raise ValidationError({"lote": "El código de lote ya existe con otro vencimiento."})
                    linea.lote = lote
                    linea.codigo_lote_nuevo = ""
                    linea.save(update_fields=["lote", "codigo_lote_nuevo", "actualizado_en"])
                if lote and lote.fecha_vencimiento and lote.fecha_vencimiento <= timezone.localdate():
                    raise ValidationError({"lote": "No se puede ingresar existencias a un lote vencido."})
                if lote and (lote.estado != LoteORM.Estado.DISPONIBLE or lote.producto_id != linea.producto_id):
                    raise ValidationError({"lote": "El lote no está disponible para recibir existencias."})
                clave = {"producto": linea.producto, "ubicacion": linea.ubicacion_destino, "lote": lote}
                stock, _ = StockUbicacionORM.objects.get_or_create(**clave)
                stock = StockUbicacionORM.objects.select_for_update().get(pk=stock.pk)
                stock.cantidad_disponible += cantidad
                stock.actualizado_por_id = actor.id
                stock.save(update_fields=["cantidad_disponible", "actualizado_por_id", "actualizado_en"])
                MovimientoInventarioORM.objects.create(
                    producto=linea.producto,
                    lote=lote,
                    ubicacion_destino=linea.ubicacion_destino,
                    tipo=MovimientoInventarioORM.Tipo.ENTRADA,
                    cantidad=cantidad,
                    fecha=timezone.now(),
                    usuario=actor,
                    motivo=f"Recepción {recepcion.codigo}",
                    referencia_documental=recepcion.codigo,
                    clave_idempotencia=f"rec:{recepcion.id}:{linea.id}",
                    creado_por_id=actor.id,
                    actualizado_por_id=actor.id,
                )
            recepcion.estado = RecepcionMercanciaORM.Estado.CONFIRMADA
            recepcion.confirmada_en = timezone.now()
            recepcion.confirmada_por = actor
            recepcion.actualizado_por_id = actor.id
            recepcion.save(update_fields=["estado", "confirmada_en", "confirmada_por", "actualizado_por_id", "actualizado_en"])
        return recepcion

    @staticmethod
    def serializar(recepcion: RecepcionMercanciaORM) -> dict:
        return {
            "id": str(recepcion.id),
            "codigo": recepcion.codigo,
            "proveedor": recepcion.proveedor,
            "referencia_documental": recepcion.referencia_documental,
            "estado": recepcion.estado,
            "creado_en": recepcion.creado_en.isoformat(),
            "creado_por_id": str(recepcion.creado_por_id) if recepcion.creado_por_id else None,
            "confirmada_en": recepcion.confirmada_en.isoformat() if recepcion.confirmada_en else None,
            "confirmada_por_id": str(recepcion.confirmada_por_id) if recepcion.confirmada_por_id else None,
            "lineas": [
                {
                    "id": str(linea.id),
                    "producto_id": str(linea.producto_id),
                    "sku": linea.producto.sku,
                    "producto": linea.producto.nombre,
                    "ubicacion_destino_id": str(linea.ubicacion_destino_id),
                    "ubicacion": linea.ubicacion_destino.codigo_ubicacion,
                    "lote_id": str(linea.lote_id) if linea.lote_id else None,
                    "codigo_lote": linea.lote.codigo_lote if linea.lote_id else linea.codigo_lote_nuevo,
                    "cantidad_esperada": str(linea.cantidad_esperada),
                    "cantidad_recibida": str(linea.cantidad_recibida),
                    "diferencia": str(linea.diferencia),
                }
                for linea in recepcion.lineas.select_related("producto", "ubicacion_destino", "lote").all()
            ],
        }
