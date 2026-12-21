"""Consultas de trazabilidad y discrepancias a partir de operaciones registradas."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from django.db.models import Count, F, Q

from dominio.shared.excepciones import PermisoDenegadoError, ValidacionDominioError
from dominio.usuarios.entidades import Usuario
from infraestructura.persistencia.inventario_models import MovimientoInventarioORM
from infraestructura.persistencia.picking_models import LineaTareaPickingORM, TareaPickingORM


class ServicioReportes:
    def _autorizar(self, actor: Usuario) -> None:
        if not actor.tiene_permiso("reportes.ver"):
            raise PermisoDenegadoError("No tienes permiso para consultar reportes operativos.")

    @staticmethod
    def _periodo(inicio: date | None, fin: date | None) -> None:
        if inicio and fin and fin < inicio:
            raise ValidacionDominioError("La fecha final no puede preceder a la fecha inicial.")
        if inicio and fin and (fin - inicio).days > 366:
            raise ValidacionDominioError("El periodo de consulta no puede superar 366 días.")

    def historial_tareas(
        self,
        *,
        actor: Usuario,
        inicio: date | None = None,
        fin: date | None = None,
        estado: str = "",
        operario_id: UUID | None = None,
        limite: int = 100,
    ) -> list[dict[str, object]]:
        self._autorizar(actor)
        self._periodo(inicio, fin)
        consulta = TareaPickingORM.objects.select_related("orden", "operario")
        if inicio:
            consulta = consulta.filter(creado_en__date__gte=inicio)
        if fin:
            consulta = consulta.filter(creado_en__date__lte=fin)
        if estado:
            consulta = consulta.filter(estado=estado)
        if operario_id:
            consulta = consulta.filter(operario_id=operario_id)
        filas = consulta.annotate(
            num_paradas=Count("paradas", distinct=True),
            lineas=Count("paradas__lineas", distinct=True),
            discrepancias=Count(
                "paradas__lineas",
                distinct=True,
                filter=Q(paradas__lineas__confirmada=True)
                & ~Q(paradas__lineas__cantidad_confirmada=F("paradas__lineas__cantidad_asignada")),
            ),
        ).order_by("-creado_en")[:limite]
        return [
            {
                "tarea_id": str(tarea.id),
                "orden_id": str(tarea.orden_id),
                "numero_orden": tarea.orden.numero,
                "operario_id": str(tarea.operario_id),
                "operario": tarea.operario.nombre_completo,
                "estado": tarea.estado,
                "fecha_asignacion": tarea.creado_en.isoformat(),
                "iniciada_en": tarea.iniciada_en.isoformat() if tarea.iniciada_en else None,
                "completada_en": tarea.completada_en.isoformat() if tarea.completada_en else None,
                "paradas": tarea.num_paradas,
                "lineas": tarea.lineas,
                "discrepancias": tarea.discrepancias,
                "distancia_basica_m": tarea.distancia_basica_m,
                "distancia_planificada_m": tarea.distancia_planificada_m,
            }
            for tarea in filas
        ]

    def discrepancias(
        self,
        *,
        actor: Usuario,
        inicio: date | None = None,
        fin: date | None = None,
        operario_id: UUID | None = None,
        limite: int = 200,
    ) -> list[dict[str, object]]:
        self._autorizar(actor)
        self._periodo(inicio, fin)
        consulta = LineaTareaPickingORM.objects.filter(
            confirmada=True
        ).filter(~Q(cantidad_confirmada=F("cantidad_asignada"))).select_related(
            "linea_orden__producto", "parada__tarea__orden", "parada__tarea__operario", "parada__ubicacion", "stock__lote"
        )
        if inicio:
            consulta = consulta.filter(confirmada_en__date__gte=inicio)
        if fin:
            consulta = consulta.filter(confirmada_en__date__lte=fin)
        if operario_id:
            consulta = consulta.filter(parada__tarea__operario_id=operario_id)
        return [
            {
                "id": str(linea.id),
                "numero_orden": linea.parada.tarea.orden.numero,
                "operario": linea.parada.tarea.operario.nombre_completo,
                "sku": linea.linea_orden.producto.sku,
                "producto": linea.linea_orden.producto.nombre,
                "ubicacion": linea.parada.ubicacion.codigo_ubicacion,
                "lote": linea.stock.lote.codigo_lote if linea.stock.lote_id else "",
                "cantidad_asignada": str(linea.cantidad_asignada),
                "cantidad_confirmada": str(linea.cantidad_confirmada),
                "observacion": linea.observacion,
                "fecha": linea.confirmada_en.isoformat() if linea.confirmada_en else None,
            }
            for linea in consulta.order_by("-confirmada_en")[:limite]
        ]

    def movimientos(
        self,
        *,
        actor: Usuario,
        inicio: date | None = None,
        fin: date | None = None,
        tipo: str = "",
        limite: int = 200,
    ) -> list[dict[str, object]]:
        self._autorizar(actor)
        self._periodo(inicio, fin)
        consulta = MovimientoInventarioORM.objects.select_related(
            "producto", "usuario", "lote", "ubicacion_origen", "ubicacion_destino"
        )
        if inicio:
            consulta = consulta.filter(fecha__date__gte=inicio)
        if fin:
            consulta = consulta.filter(fecha__date__lte=fin)
        if tipo:
            consulta = consulta.filter(tipo=tipo)
        return [
            {
                "id": str(movimiento.id),
                "fecha": movimiento.fecha.isoformat(),
                "tipo": movimiento.tipo,
                "sku": movimiento.producto.sku,
                "producto": movimiento.producto.nombre,
                "cantidad": str(movimiento.cantidad),
                "lote": movimiento.lote.codigo_lote if movimiento.lote_id else "",
                "origen": movimiento.ubicacion_origen.codigo_ubicacion if movimiento.ubicacion_origen_id else "",
                "destino": movimiento.ubicacion_destino.codigo_ubicacion if movimiento.ubicacion_destino_id else "",
                "usuario": movimiento.usuario.nombre_completo,
                "motivo": movimiento.motivo,
                "referencia": movimiento.referencia_documental,
            }
            for movimiento in consulta.order_by("-fecha")[:limite]
        ]
