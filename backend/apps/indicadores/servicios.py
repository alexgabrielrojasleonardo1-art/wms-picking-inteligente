"""Indicadores calculados a partir de tareas y líneas confirmadas."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F, Q, Sum
from django.db.models.functions import TruncDate, TruncWeek
from django.utils import timezone

from dominio.shared.excepciones import PermisoDenegadoError, ValidacionDominioError
from dominio.usuarios.entidades import RolUsuario, Usuario
from infraestructura.persistencia.picking_models import LineaTareaPickingORM, TareaPickingORM


class ServicioIndicadores:
    """Calcula cumplimiento y productividad en consultas agregadas sobre datos operativos."""

    @staticmethod
    def _fecha_periodo(valor) -> str:
        return valor.date().isoformat() if hasattr(valor, "date") else valor.isoformat()

    @staticmethod
    def _tareas_completadas(actor: Usuario, inicio: date, fin: date):
        if fin < inicio:
            raise ValidacionDominioError("La fecha final no puede preceder a la fecha inicial.")
        if (fin - inicio).days > 366:
            raise ValidacionDominioError("El periodo de consulta no puede superar 366 días.")
        tareas = TareaPickingORM.objects.filter(
            estado=TareaPickingORM.Estado.COMPLETADA,
            completada_en__date__gte=inicio,
            completada_en__date__lte=fin,
        )
        if actor.rol_codigo == RolUsuario.OPERARIO:
            if not actor.tiene_permiso("indicadores.propios"):
                raise PermisoDenegadoError("No tienes permiso para consultar productividad personal.")
            tareas = tareas.filter(operario_id=actor.id)
        elif not actor.tiene_permiso("indicadores.ver"):
            raise PermisoDenegadoError("No tienes permiso para consultar indicadores de operarios.")
        return tareas

    @staticmethod
    def _resumir_lineas(tarea_ids) -> dict[str, int | float]:
        resumen = LineaTareaPickingORM.objects.filter(
            parada__tarea_id__in=tarea_ids, confirmada=True
        ).aggregate(
            lineas=Count("linea_orden_id", distinct=True),
            unidades=Sum("cantidad_confirmada"),
            exactas=Count("id", filter=Q(cantidad_confirmada=F("cantidad_asignada"))),
            asignaciones=Count("id"),
        )
        exactas = resumen["exactas"] or 0
        asignaciones = resumen["asignaciones"] or 0
        return {
            "lineas_pickeadas": resumen["lineas"] or 0,
            "unidades_pickeadas": float(resumen["unidades"] or Decimal("0")),
            "precision_porcentaje": round(exactas * 100 / asignaciones, 2) if asignaciones else 0.0,
        }

    def resumen(self, *, actor: Usuario, inicio: date, fin: date) -> dict[str, object]:
        tareas = self._tareas_completadas(actor, inicio, fin)
        agregados = tareas.aggregate(
            tareas_completadas=Count("id"),
            ordenes_completadas=Count(
                "orden_id", distinct=True, filter=Q(orden__estado="COMPLETADA")
            ),
            segundos_promedio=Avg(
                ExpressionWrapper(
                    F("completada_en") - F("iniciada_en"), output_field=DurationField()
                )
            ),
            distancia_promedio=Avg("distancia_planificada_m"),
        )
        tarea_ids = tareas.values_list("id", flat=True)
        lineas = self._resumir_lineas(tarea_ids)
        diario = list(
            tareas.annotate(periodo=TruncDate("completada_en"))
            .values("periodo")
            .annotate(tareas=Count("id"), ordenes=Count("orden_id", distinct=True))
            .order_by("periodo")
        )
        semanal = list(
            tareas.annotate(periodo=TruncWeek("completada_en"))
            .values("periodo")
            .annotate(tareas=Count("id"), ordenes=Count("orden_id", distinct=True))
            .order_by("periodo")
        )
        salida: dict[str, object] = {
            "fecha_inicio": inicio.isoformat(),
            "fecha_fin": fin.isoformat(),
            "tareas_completadas": agregados["tareas_completadas"] or 0,
            "ordenes_completadas": agregados["ordenes_completadas"] or 0,
            "tiempo_promedio_segundos": round(agregados["segundos_promedio"].total_seconds(), 2)
            if agregados["segundos_promedio"]
            else 0.0,
            "distancia_promedio_m": round(agregados["distancia_promedio"] or 0, 2),
            **lineas,
            "diario": [
                {"fecha": self._fecha_periodo(x["periodo"]), "tareas": x["tareas"], "ordenes": x["ordenes"]}
                for x in diario
            ],
            "semanal": [
                {"semana": self._fecha_periodo(x["periodo"]), "tareas": x["tareas"], "ordenes": x["ordenes"]}
                for x in semanal
            ],
        }
        if actor.rol_codigo != RolUsuario.OPERARIO:
            operadores = []
            por_operario = list(
                tareas.values("operario_id", "operario__username", "operario__nombres", "operario__apellidos")
                .annotate(
                    tareas=Count("id"),
                    ordenes=Count("orden_id", distinct=True, filter=Q(orden__estado="COMPLETADA")),
                    segundos=Avg(ExpressionWrapper(F("completada_en") - F("iniciada_en"), output_field=DurationField())),
                    distancia=Avg("distancia_planificada_m"),
                )
                .order_by("-tareas", "operario__username")
            )
            metricas_por_operario = {
                fila["parada__tarea__operario_id"]: fila
                for fila in LineaTareaPickingORM.objects.filter(
                    parada__tarea_id__in=tarea_ids, confirmada=True
                )
                .values("parada__tarea__operario_id")
                .annotate(
                    lineas=Count("linea_orden_id", distinct=True),
                    unidades=Sum("cantidad_confirmada"),
                    exactas=Count("id", filter=Q(cantidad_confirmada=F("cantidad_asignada"))),
                    asignaciones=Count("id"),
                )
            }
            for item in por_operario:
                metricas = metricas_por_operario.get(item["operario_id"], {})
                asignaciones = metricas.get("asignaciones", 0) or 0
                exactas = metricas.get("exactas", 0) or 0
                operadores.append(
                    {
                        "operario_id": str(item["operario_id"]),
                        "usuario": item["operario__username"],
                        "nombre": f"{item['operario__nombres']} {item['operario__apellidos']}".strip(),
                        "tareas_completadas": item["tareas"],
                        "ordenes_completadas": item["ordenes"],
                        "tiempo_promedio_segundos": round(item["segundos"].total_seconds(), 2) if item["segundos"] else 0.0,
                        "distancia_promedio_m": round(item["distancia"] or 0, 2),
                        "lineas_pickeadas": metricas.get("lineas", 0) or 0,
                        "unidades_pickeadas": float(metricas.get("unidades", Decimal("0")) or Decimal("0")),
                        "precision_porcentaje": round(exactas * 100 / asignaciones, 2) if asignaciones else 0.0,
                    }
                )
            salida["operarios"] = operadores
        return salida

    def por_defecto(self, *, actor: Usuario, dias: int = 30) -> dict[str, object]:
        if dias < 1 or dias > 366:
            raise ValidacionDominioError("El periodo debe estar entre 1 y 366 días.")
        fin = timezone.localdate()
        return self.resumen(actor=actor, inicio=fin - timedelta(days=dias - 1), fin=fin)
