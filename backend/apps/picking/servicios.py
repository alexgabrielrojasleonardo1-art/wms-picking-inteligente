"""Casos de uso transaccionales de planificación y ejecución de picking."""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.shared.servicios import ServicioAplicacionBase
from dominio.picking.entidades import ParadaPlan, distancia_almacen, optimizar_ruta
from dominio.picking.excepciones import (
    OperarioNoEncontradoError,
    OperarioOcupadoError,
    StockPickingInsuficienteError,
    TareaNoEncontradaError,
    TareaNoOperableError,
)
from dominio.shared.eventos import EventoDominio, PublicadorEventosPort
from dominio.shared.excepciones import ConflictoEstadoError, PermisoDenegadoError
from dominio.shared.unidad_trabajo import UnidadTrabajoPort
from dominio.usuarios.entidades import RolUsuario, Usuario
from infraestructura.persistencia.inventario_models import MovimientoInventarioORM, StockUbicacionORM
from infraestructura.persistencia.almacenes_models import ZonaOperativaORM
from infraestructura.persistencia.ordenes_models import DespachoORM, LineaOrdenORM, OrdenPedidoORM
from infraestructura.persistencia.picking_models import (
    LineaTareaPickingORM,
    ParadaPickingORM,
    TareaPickingORM,
)
from infraestructura.persistencia.picking_repositorios import RepositorioPickingDjango

from .dtos import (
    ConfirmarLineaPickingDTO,
    ConsolidacionOrdenDTO,
    ConsolidacionZonaDTO,
    LineaTareaRespuestaDTO,
    OrdenIncluidaRespuestaDTO,
    PlanificarLoteDTO,
    PlanificarLoteZonalDTO,
    ParadaRespuestaDTO,
    PlanificarTareaDTO,
    ReasignarTareaDTO,
    TareaRespuestaDTO,
)


def _exigir(actor: Usuario, permiso: str) -> None:
    if not actor.tiene_permiso(permiso):
        raise PermisoDenegadoError(
            mensaje="No tienes permiso para realizar esta operación.",
            detalles={"permiso_requerido": permiso},
        )


def _numero_estante(codigo: str) -> int:
    encontrado = re.search(r"(\d+)$", codigo.strip())
    return int(encontrado.group(1)) if encontrado else 1


class ServicioPicking(ServicioAplicacionBase):
    """Planifica paradas por geometría de pasillos y ejecuta reservas con bloqueo."""

    def __init__(
        self,
        *,
        repositorio: RepositorioPickingDjango,
        unidad_trabajo: UnidadTrabajoPort,
        publicador_eventos: PublicadorEventosPort | None = None,
    ) -> None:
        super().__init__(unidad_trabajo, publicador_eventos)
        self._repo = repositorio

    def planificar(self, *, dto: PlanificarTareaDTO, actor: Usuario) -> TareaRespuestaDTO:
        _exigir(actor, "picking.gestionar")
        try:
            with transaction.atomic():
                orden = self._repo.bloquear_orden(dto.orden_id)
                if orden is None:
                    raise TareaNoEncontradaError("La orden solicitada no existe.")
                if orden.estado not in (OrdenPedidoORM.Estado.PENDIENTE, OrdenPedidoORM.Estado.EN_PREPARACION):
                    raise TareaNoOperableError("La orden no está disponible para una nueva tarea.")
                lineas_orden = list(orden.lineas.all())
                reservado_por_linea = self._repo.reservado_activo_por_lineas([l.id for l in lineas_orden])
                pendiente_total = sum(
                    (max(Decimal("0"), l.cantidad_solicitada - l.cantidad_atendida - reservado_por_linea.get(l.id, Decimal("0")))
                     for l in lineas_orden),
                    Decimal("0"),
                )
                if self._repo.existe_tarea_activa_orden(orden.id) and pendiente_total <= Decimal("0"):
                    raise ConflictoEstadoError("La orden ya tiene una tarea de picking activa.")
                operario = self._repo.bloquear_operario(dto.operario_id)
                if operario is None:
                    raise OperarioNoEncontradoError("El operario no existe o está inactivo.")
                if self._repo.operario_ocupado(operario.id):
                    raise OperarioOcupadoError("El operario ya tiene una tarea activa.")

                stocks = self._repo.bloquear_stocks(orden)
                stocks_por_producto: dict[UUID, list[StockUbicacionORM]] = defaultdict(list)
                for stock in stocks:
                    if stock.producto.requiere_vencimiento and stock.lote_id is None:
                        continue
                    stocks_por_producto[stock.producto_id].append(stock)

                asignaciones: list[tuple[LineaOrdenORM, StockUbicacionORM, Decimal]] = []
                for linea in lineas_orden:
                    pendiente = max(
                        Decimal("0"),
                        linea.cantidad_solicitada - linea.cantidad_atendida - reservado_por_linea.get(linea.id, Decimal("0")),
                    )
                    candidatas = stocks_por_producto.get(linea.producto_id, [])
                    if linea.producto.requiere_vencimiento:
                        candidatas.sort(
                            key=lambda stock: (
                                stock.lote.fecha_vencimiento if stock.lote else date.max,
                                stock.lote.fecha_ingreso if stock.lote else date.max,
                                stock.ubicacion.pasillo.orden_secuencia,
                                _numero_estante(stock.ubicacion.estante),
                            )
                        )
                    else:
                        candidatas.sort(
                            key=lambda stock: (
                                stock.lote.fecha_ingreso if stock.lote else stock.creado_en.date(),
                                stock.ubicacion.pasillo.orden_secuencia,
                                _numero_estante(stock.ubicacion.estante),
                            )
                        )
                    restante = pendiente
                    for stock in candidatas:
                        if restante <= 0:
                            break
                        cantidad = min(restante, stock.cantidad_disponible)
                        if cantidad <= 0:
                            continue
                        stock.cantidad_disponible -= cantidad
                        stock.cantidad_reservada += cantidad
                        asignaciones.append((linea, stock, cantidad))
                        restante -= cantidad

                if not asignaciones:
                    raise StockPickingInsuficienteError(
                        "No hay existencias disponibles para preparar ninguna línea."
                    )

                ubicaciones = {stock.ubicacion_id: stock.ubicacion for _, stock, _ in asignaciones}
                planes = tuple(
                    ParadaPlan(
                        ubicacion_id=ubicacion.id,
                        codigo=ubicacion.codigo_ubicacion,
                        orden_pasillo=ubicacion.pasillo.orden_secuencia,
                        estante=_numero_estante(ubicacion.estante),
                        nivel=ubicacion.nivel,
                    )
                    for ubicacion in ubicaciones.values()
                )
                ruta = optimizar_ruta(planes)
                distancias: dict[UUID, int] = {}
                posicion = (1, 1, 1)
                for parada in ruta.paradas:
                    siguiente = (parada.orden_pasillo, parada.estante, parada.nivel)
                    distancias[parada.ubicacion_id] = distancia_almacen(posicion, siguiente)
                    posicion = siguiente

                tarea = TareaPickingORM(
                    orden=orden,
                    operario=operario,
                    estado=TareaPickingORM.Estado.ASIGNADA,
                    distancia_basica_m=ruta.distancia_orden_basico,
                    distancia_planificada_m=ruta.distancia_optimizada,
                    algoritmo_ruta=ruta.metodo,
                    creado_por_id=actor.id,
                    actualizado_por_id=actor.id,
                )
                paradas = [
                    ParadaPickingORM(
                        tarea=tarea,
                        ubicacion_id=plan.ubicacion_id,
                        secuencia=indice,
                        distancia_desde_anterior_m=distancias[plan.ubicacion_id],
                        creado_por_id=actor.id,
                        actualizado_por_id=actor.id,
                    )
                    for indice, plan in enumerate(ruta.paradas, start=1)
                ]
                paradas_por_ubicacion = {parada.ubicacion_id: parada for parada in paradas}
                lineas = [
                    LineaTareaPickingORM(
                        parada=paradas_por_ubicacion[stock.ubicacion_id],
                        linea_orden=linea,
                        stock=stock,
                        cantidad_asignada=cantidad,
                        creado_por_id=actor.id,
                        actualizado_por_id=actor.id,
                    )
                    for linea, stock, cantidad in asignaciones
                ]
                guardada = self._repo.guardar_plan(tarea, paradas, lineas, stocks)
                orden.estado = OrdenPedidoORM.Estado.EN_PREPARACION
                orden.actualizado_por_id = actor.id
                orden.save(update_fields=["estado", "actualizado_por_id", "actualizado_en"])
                evento_asignada = EventoDominio(
                    nombre="TareaAsignada",
                    agregado_id=guardada.id,
                    datos={"orden_id": str(orden.id), "operario_id": str(operario.id)},
                )
                transaction.on_commit(lambda: self._publicar(evento_asignada))
        except IntegrityError as exc:
            raise OperarioOcupadoError("El operario u orden recibió otra tarea concurrentemente.") from exc
        return self._convertir(guardada)

    def planificar_lote(self, *, dto: PlanificarLoteDTO, actor: Usuario) -> TareaRespuestaDTO:
        """Reserva una única ruta y un único operario para varias órdenes compatibles."""
        _exigir(actor, "picking.gestionar")
        if len(dto.orden_ids) < 2 or len(set(dto.orden_ids)) != len(dto.orden_ids):
            raise TareaNoOperableError("Selecciona al menos dos órdenes distintas para el lote.")
        try:
            with transaction.atomic():
                ordenes = self._repo.bloquear_ordenes(list(dto.orden_ids))
                if len(ordenes) != len(dto.orden_ids):
                    raise TareaNoEncontradaError("Una o más órdenes del lote no existen.")
                ordenes.sort(key=lambda orden: dto.orden_ids.index(orden.id))
                if len({orden.almacen_id for orden in ordenes}) != 1:
                    raise TareaNoOperableError("Un lote solo puede incluir órdenes del mismo almacén.")
                lineas_por_orden = {o.id: list(o.lineas.all()) for o in ordenes}
                reservado_por_linea = self._repo.reservado_activo_por_lineas(
                    [l.id for ls in lineas_por_orden.values() for l in ls]
                )
                for orden in ordenes:
                    if orden.estado not in (OrdenPedidoORM.Estado.PENDIENTE, OrdenPedidoORM.Estado.EN_PREPARACION):
                        raise TareaNoOperableError(f"La orden {orden.numero} no está disponible para picking.")
                    pendiente_orden = sum(
                        (max(Decimal("0"), l.cantidad_solicitada - l.cantidad_atendida - reservado_por_linea.get(l.id, Decimal("0")))
                         for l in lineas_por_orden[orden.id]),
                        Decimal("0"),
                    )
                    if self._repo.existe_tarea_activa_orden(orden.id) and pendiente_orden <= Decimal("0"):
                        raise ConflictoEstadoError(f"La orden {orden.numero} ya tiene picking activo.")
                operario = self._repo.bloquear_operario(dto.operario_id)
                if operario is None:
                    raise OperarioNoEncontradoError("El operario no existe o está inactivo.")
                if self._repo.operario_ocupado(operario.id):
                    raise OperarioOcupadoError("El operario ya tiene una tarea activa.")

                stocks = self._repo.bloquear_stocks_lote(ordenes)
                stocks_por_producto: dict[UUID, list[StockUbicacionORM]] = defaultdict(list)
                for stock in stocks:
                    if stock.producto.requiere_vencimiento and stock.lote_id is None:
                        continue
                    stocks_por_producto[stock.producto_id].append(stock)
                asignaciones: list[tuple[LineaOrdenORM, StockUbicacionORM, Decimal]] = []
                for orden in ordenes:
                    for linea in lineas_por_orden[orden.id]:
                        restante = max(
                            Decimal("0"),
                            linea.cantidad_solicitada - linea.cantidad_atendida - reservado_por_linea.get(linea.id, Decimal("0")),
                        )
                        candidatas = stocks_por_producto.get(linea.producto_id, [])
                        if linea.producto.requiere_vencimiento:
                            candidatas.sort(key=lambda stock: (
                                stock.lote.fecha_vencimiento if stock.lote else date.max,
                                stock.lote.fecha_ingreso if stock.lote else date.max,
                                stock.ubicacion.pasillo.orden_secuencia,
                                _numero_estante(stock.ubicacion.estante),
                            ))
                        else:
                            candidatas.sort(key=lambda stock: (
                                stock.lote.fecha_ingreso if stock.lote else stock.creado_en.date(),
                                stock.ubicacion.pasillo.orden_secuencia,
                                _numero_estante(stock.ubicacion.estante),
                            ))
                        for stock in candidatas:
                            if restante <= 0:
                                break
                            cantidad = min(restante, stock.cantidad_disponible)
                            if cantidad > 0:
                                stock.cantidad_disponible -= cantidad
                                stock.cantidad_reservada += cantidad
                                asignaciones.append((linea, stock, cantidad))
                                restante -= cantidad
                if not asignaciones:
                    raise StockPickingInsuficienteError("No hay existencias disponibles para preparar el lote.")

                ubicaciones = {stock.ubicacion_id: stock.ubicacion for _, stock, _ in asignaciones}
                planes = tuple(ParadaPlan(
                    ubicacion_id=ubicacion.id,
                    codigo=ubicacion.codigo_ubicacion,
                    orden_pasillo=ubicacion.pasillo.orden_secuencia,
                    estante=_numero_estante(ubicacion.estante),
                    nivel=ubicacion.nivel,
                ) for ubicacion in ubicaciones.values())
                ruta = optimizar_ruta(planes)
                distancias: dict[UUID, int] = {}
                posicion = (1, 1, 1)
                for parada in ruta.paradas:
                    destino = (parada.orden_pasillo, parada.estante, parada.nivel)
                    distancias[parada.ubicacion_id] = distancia_almacen(posicion, destino)
                    posicion = destino
                tarea = TareaPickingORM(
                    orden=ordenes[0], operario=operario,
                    estado=TareaPickingORM.Estado.ASIGNADA,
                    distancia_basica_m=ruta.distancia_orden_basico,
                    distancia_planificada_m=ruta.distancia_optimizada,
                    algoritmo_ruta=f"lote_{ruta.metodo}",
                    creado_por_id=actor.id, actualizado_por_id=actor.id,
                )
                paradas = [ParadaPickingORM(
                    tarea=tarea, ubicacion_id=plan.ubicacion_id, secuencia=indice,
                    distancia_desde_anterior_m=distancias[plan.ubicacion_id],
                    creado_por_id=actor.id, actualizado_por_id=actor.id,
                ) for indice, plan in enumerate(ruta.paradas, start=1)]
                por_ubicacion = {parada.ubicacion_id: parada for parada in paradas}
                lineas = [LineaTareaPickingORM(
                    parada=por_ubicacion[stock.ubicacion_id], linea_orden=linea,
                    stock=stock, cantidad_asignada=cantidad,
                    creado_por_id=actor.id, actualizado_por_id=actor.id,
                ) for linea, stock, cantidad in asignaciones]
                guardada = self._repo.guardar_plan(tarea, paradas, lineas, stocks, ordenes=ordenes)
                for orden in ordenes:
                    orden.estado = OrdenPedidoORM.Estado.EN_PREPARACION
                    orden.actualizado_por_id = actor.id
                    orden.save(update_fields=["estado", "actualizado_por_id", "actualizado_en"])
                    evento = EventoDominio(
                        nombre="TareaAsignada", agregado_id=guardada.id,
                        datos={"orden_id": str(orden.id), "operario_id": str(operario.id), "lote": True},
                    )
                    transaction.on_commit(lambda evento=evento: self._publicar(evento))
        except IntegrityError as exc:
            raise OperarioOcupadoError("El operario u orden recibió otra tarea concurrentemente.") from exc
        return self._convertir(guardada)

    def planificar_lote_por_zonas(self, *, dto: PlanificarLoteZonalDTO, actor: Usuario) -> tuple[TareaRespuestaDTO, ...]:
        """Parte una o varias órdenes en tareas por zona, reservando cada stock una sola vez."""
        _exigir(actor, "picking.gestionar")
        if len(dto.orden_ids) < 1 or len(set(dto.orden_ids)) != len(dto.orden_ids):
            raise TareaNoOperableError("Selecciona al menos una orden distinta.")
        zona_ids = [item.zona_id for item in dto.asignaciones]
        operario_ids = [item.operario_id for item in dto.asignaciones]
        if len(set(zona_ids)) != len(zona_ids) or len(set(operario_ids)) != len(operario_ids):
            raise TareaNoOperableError("Cada zona y cada operario deben aparecer una sola vez.")
        try:
            with transaction.atomic():
                ordenes = self._repo.bloquear_ordenes(list(dto.orden_ids))
                if len(ordenes) != len(dto.orden_ids):
                    raise TareaNoEncontradaError("Una o más órdenes no existen.")
                ordenes.sort(key=lambda orden: dto.orden_ids.index(orden.id))
                almacen_ids = {orden.almacen_id for orden in ordenes}
                if len(almacen_ids) != 1:
                    raise TareaNoOperableError("El batch zonal debe usar un único almacén.")
                lineas_por_orden = {o.id: list(o.lineas.all()) for o in ordenes}
                reservado_por_linea = self._repo.reservado_activo_por_lineas(
                    [l.id for ls in lineas_por_orden.values() for l in ls]
                )
                for orden in ordenes:
                    if orden.estado not in (OrdenPedidoORM.Estado.PENDIENTE, OrdenPedidoORM.Estado.EN_PREPARACION):
                        raise TareaNoOperableError(f"La orden {orden.numero} no está disponible.")
                    pendiente_orden = sum(
                        (max(Decimal("0"), l.cantidad_solicitada - l.cantidad_atendida - reservado_por_linea.get(l.id, Decimal("0")))
                         for l in lineas_por_orden[orden.id]),
                        Decimal("0"),
                    )
                    if self._repo.existe_tarea_activa_orden(orden.id) and pendiente_orden <= Decimal("0"):
                        raise ConflictoEstadoError(f"La orden {orden.numero} ya tiene picking activo.")
                zonas = {z.id: z for z in ZonaOperativaORM.objects.select_for_update().filter(
                    almacen_id=next(iter(almacen_ids)), activa=True, eliminado=False
                )}
                if not set(zona_ids).issubset(zonas):
                    raise TareaNoOperableError("Una zona no existe, está inactiva o pertenece a otro almacén.")
                stocks = self._repo.bloquear_stocks_lote(ordenes)
                por_producto: dict[UUID, list[StockUbicacionORM]] = defaultdict(list)
                for stock in stocks:
                    if stock.producto.requiere_vencimiento and stock.lote_id is None:
                        continue
                    if stock.ubicacion.zona_operativa_id in zonas:
                        por_producto[stock.producto_id].append(stock)
                por_zona: dict[UUID, list[tuple[LineaOrdenORM, StockUbicacionORM, Decimal]]] = defaultdict(list)
                for orden in ordenes:
                    for linea in lineas_por_orden[orden.id]:
                        restante = max(
                            Decimal("0"),
                            linea.cantidad_solicitada - linea.cantidad_atendida - reservado_por_linea.get(linea.id, Decimal("0")),
                        )
                        candidatas = por_producto.get(linea.producto_id, [])
                        if linea.producto.requiere_vencimiento:
                            candidatas.sort(key=lambda s: (s.lote.fecha_vencimiento if s.lote else date.max,
                                s.lote.fecha_ingreso if s.lote else date.max, s.ubicacion.pasillo.orden_secuencia,
                                _numero_estante(s.ubicacion.estante)))
                        else:
                            candidatas.sort(key=lambda s: (s.lote.fecha_ingreso if s.lote else s.creado_en.date(),
                                s.ubicacion.pasillo.orden_secuencia, _numero_estante(s.ubicacion.estante)))
                        for stock in candidatas:
                            if restante <= 0:
                                break
                            cantidad = min(restante, stock.cantidad_disponible)
                            if cantidad > 0:
                                stock.cantidad_disponible -= cantidad
                                stock.cantidad_reservada += cantidad
                                por_zona[stock.ubicacion.zona_operativa_id].append((linea, stock, cantidad))
                                restante -= cantidad
                        if restante > 0:
                            raise StockPickingInsuficienteError(
                                f"Stock zonificado insuficiente para {linea.producto.sku} en orden {orden.numero}."
                            )
                if not por_zona:
                    raise StockPickingInsuficienteError("No hay existencias disponibles en ubicaciones zonificadas.")
                asignacion_por_zona = {a.zona_id: a for a in dto.asignaciones}
                if not set(por_zona).issubset(asignacion_por_zona):
                    raise TareaNoOperableError("Asigna un operario a cada zona que contiene productos.")
                operarios = {}
                for zona_id in sorted(por_zona, key=str):
                    operario = self._repo.bloquear_operario(asignacion_por_zona[zona_id].operario_id)
                    if operario is None:
                        raise OperarioNoEncontradoError("Un operario no existe o está inactivo.")
                    if self._repo.operario_ocupado(operario.id):
                        raise OperarioOcupadoError(f"El operario {operario.nombre_completo} ya tiene una tarea activa.")
                    operarios[zona_id] = operario
                tareas_guardadas = []
                for zona_id, asignaciones in por_zona.items():
                    ubicaciones = {stock.ubicacion_id: stock.ubicacion for _, stock, _ in asignaciones}
                    planes = tuple(ParadaPlan(ubicacion_id=u.id, codigo=u.codigo_ubicacion,
                        orden_pasillo=u.pasillo.orden_secuencia, estante=_numero_estante(u.estante), nivel=u.nivel)
                        for u in ubicaciones.values())
                    ruta = optimizar_ruta(planes)
                    distancias, posicion = {}, (1, 1, 1)
                    for parada in ruta.paradas:
                        destino = (parada.orden_pasillo, parada.estante, parada.nivel)
                        distancias[parada.ubicacion_id] = distancia_almacen(posicion, destino)
                        posicion = destino
                    ordenes_zona = list({linea.orden_id: linea.orden for linea, _, _ in asignaciones}.values())
                    tarea = TareaPickingORM(orden=ordenes_zona[0], operario=operarios[zona_id], zona_id=zona_id,
                        estado=TareaPickingORM.Estado.ASIGNADA, distancia_basica_m=ruta.distancia_orden_basico,
                        distancia_planificada_m=ruta.distancia_optimizada, algoritmo_ruta=f"zona_lote_{ruta.metodo}",
                        creado_por_id=actor.id, actualizado_por_id=actor.id)
                    paradas = [ParadaPickingORM(tarea=tarea, ubicacion_id=p.ubicacion_id, secuencia=i,
                        distancia_desde_anterior_m=distancias[p.ubicacion_id], creado_por_id=actor.id,
                        actualizado_por_id=actor.id) for i, p in enumerate(ruta.paradas, 1)]
                    paradas_por_ubicacion = {p.ubicacion_id: p for p in paradas}
                    lineas = [LineaTareaPickingORM(parada=paradas_por_ubicacion[stock.ubicacion_id],
                        linea_orden=linea, stock=stock, cantidad_asignada=cantidad,
                        creado_por_id=actor.id, actualizado_por_id=actor.id) for linea, stock, cantidad in asignaciones]
                    guardada = self._repo.guardar_plan(tarea, paradas, lineas, stocks, ordenes=ordenes_zona)
                    tareas_guardadas.append(guardada)
                    for orden in ordenes_zona:
                        evento = EventoDominio(nombre="TareaAsignada", agregado_id=guardada.id,
                            datos={"orden_id": str(orden.id), "operario_id": str(tarea.operario_id),
                                   "zona_id": str(zona_id), "lote_zonal": True})
                        transaction.on_commit(lambda evento=evento: self._publicar(evento))
                for orden in ordenes:
                    orden.estado = OrdenPedidoORM.Estado.EN_PREPARACION
                    orden.actualizado_por_id = actor.id
                    orden.save(update_fields=["estado", "actualizado_por_id", "actualizado_en"])
        except IntegrityError as exc:
            raise OperarioOcupadoError("Una asignación concurrente ocupó un operario u orden del lote.") from exc
        return tuple(self._convertir(tarea) for tarea in tareas_guardadas)

    def iniciar(self, *, tarea_id: UUID, actor: Usuario) -> TareaRespuestaDTO:
        with transaction.atomic():
            tarea = self._repo.obtener_tarea(tarea_id, bloquear=True)
            self._autorizar_tarea(tarea, actor)
            if tarea.estado != TareaPickingORM.Estado.ASIGNADA:
                raise TareaNoOperableError("Solo se puede iniciar una tarea asignada.")
            tarea.estado = TareaPickingORM.Estado.EN_CURSO
            tarea.iniciada_en = timezone.now()
            tarea.actualizado_por_id = actor.id
            tarea.save(update_fields=["estado", "iniciada_en", "actualizado_por_id", "actualizado_en"])
        return self._convertir(self._repo.obtener_tarea(tarea.id))

    def cancelar(self, *, tarea_id: UUID, actor: Usuario) -> TareaRespuestaDTO:
        _exigir(actor, "picking.gestionar")
        with transaction.atomic():
            tarea = self._repo.obtener_tarea(tarea_id, bloquear=True)
            if tarea is None:
                raise TareaNoEncontradaError("La tarea solicitada no existe.")
            if tarea.estado not in (TareaPickingORM.Estado.ASIGNADA, TareaPickingORM.Estado.EN_CURSO):
                raise TareaNoOperableError("Solo se pueden cancelar tareas activas.")
            lineas = list(LineaTareaPickingORM.objects.select_for_update().filter(
                parada__tarea=tarea, confirmada=False
            ).select_related("stock"))
            for linea in lineas:
                stock = StockUbicacionORM.objects.select_for_update().get(id=linea.stock_id)
                if stock.cantidad_reservada < linea.cantidad_asignada:
                    raise TareaNoOperableError("La reserva no coincide con la asignación; cancelación revertida.")
                stock.cantidad_reservada -= linea.cantidad_asignada
                stock.cantidad_disponible += linea.cantidad_asignada
                stock.actualizado_por_id = actor.id
                stock.save(update_fields=["cantidad_disponible", "cantidad_reservada", "actualizado_por_id", "actualizado_en"])
            tarea.estado = TareaPickingORM.Estado.CANCELADA
            tarea.actualizado_por_id = actor.id
            tarea.save(update_fields=["estado", "actualizado_por_id", "actualizado_en"])
            orden_ids = list(tarea.ordenes_lote.values_list("id", flat=True)) or [tarea.orden_id]
            for orden in OrdenPedidoORM.objects.select_for_update().filter(id__in=orden_ids):
                if not self._repo.existe_tarea_activa_orden(orden.id):
                    pendientes = self._repo.lineas_orden(orden.id)
                    orden.estado = (OrdenPedidoORM.Estado.COMPLETADA if pendientes and all(
                        l.cantidad_atendida >= l.cantidad_solicitada for l in pendientes
                    ) else OrdenPedidoORM.Estado.PENDIENTE)
                    orden.actualizado_por_id = actor.id
                    orden.save(update_fields=["estado", "actualizado_por_id", "actualizado_en"])
        return self._convertir(self._repo.obtener_tarea(tarea.id))

    def reasignar(self, *, dto: ReasignarTareaDTO, actor: Usuario) -> TareaRespuestaDTO:
        """Reasigna una tarea ASIGNADA a otro operario disponible sin alterar reservas ni ruta."""
        _exigir(actor, "picking.gestionar")
        try:
            with transaction.atomic():
                tarea = self._repo.obtener_tarea(dto.tarea_id, bloquear=True)
                if tarea is None:
                    raise TareaNoEncontradaError("La tarea solicitada no existe.")
                if tarea.estado != TareaPickingORM.Estado.ASIGNADA:
                    raise TareaNoOperableError("Solo se pueden reasignar tareas pendientes en estado ASIGNADA.")
                if tarea.operario_id == dto.operario_id:
                    return self._convertir(tarea)
                operario = self._repo.bloquear_operario(dto.operario_id)
                if operario is None:
                    raise OperarioNoEncontradoError("El operario no existe o está inactivo.")
                if self._repo.operario_ocupado(operario.id):
                    raise OperarioOcupadoError(f"El operario {operario.nombre_completo} ya tiene una tarea activa.")
                tarea.operario = operario
                tarea.actualizado_por_id = actor.id
                tarea.save(update_fields=["operario", "actualizado_por_id", "actualizado_en"])
                evento = EventoDominio(
                    nombre="TareaAsignada",
                    agregado_id=tarea.id,
                    datos={"orden_id": str(tarea.orden_id), "operario_id": str(operario.id), "reasignada": True},
                )
                transaction.on_commit(lambda: self._publicar(evento))
        except IntegrityError as exc:
            raise OperarioOcupadoError("El operario recibió otra tarea concurrentemente.") from exc
        return self._convertir(self._repo.obtener_tarea(dto.tarea_id))

    def confirmar_linea(self, *, dto: ConfirmarLineaPickingDTO, actor: Usuario) -> TareaRespuestaDTO:
        with transaction.atomic():
            linea = self._repo.bloquear_linea_tarea(dto.linea_tarea_id)
            if linea is None:
                raise TareaNoEncontradaError("La línea de picking no existe.")
            tarea = linea.parada.tarea
            self._autorizar_tarea(tarea, actor)
            if tarea.estado != TareaPickingORM.Estado.EN_CURSO:
                raise TareaNoOperableError("La tarea debe estar iniciada para confirmar cantidades.")
            cantidad_real = dto.cantidad_real
            observacion = dto.observacion.strip()
            if linea.confirmada:
                if linea.cantidad_confirmada == cantidad_real and linea.observacion == observacion:
                    return self._convertir(self._repo.obtener_tarea(tarea.id))
                raise ConflictoEstadoError("La línea ya fue confirmada con otros valores.")
            if cantidad_real < 0 or cantidad_real > linea.cantidad_asignada:
                raise TareaNoOperableError("La cantidad real debe estar entre cero y la cantidad asignada.")
            if cantidad_real != linea.cantidad_asignada and not observacion:
                raise TareaNoOperableError("Registra una observación cuando exista una discrepancia.")
            stock = StockUbicacionORM.objects.select_for_update().get(id=linea.stock_id)
            if stock.cantidad_reservada < linea.cantidad_asignada:
                raise TareaNoOperableError("La reserva de inventario ya no coincide con la tarea.")
            stock.cantidad_reservada -= linea.cantidad_asignada
            stock.cantidad_disponible += linea.cantidad_asignada - cantidad_real
            stock.actualizado_por_id = actor.id
            stock.save(update_fields=["cantidad_reservada", "cantidad_disponible", "actualizado_por_id", "actualizado_en"])

            linea_orden = LineaOrdenORM.objects.select_for_update().get(id=linea.linea_orden_id)
            linea_orden.cantidad_atendida += cantidad_real
            linea_orden.actualizado_por_id = actor.id
            linea_orden.save(update_fields=["cantidad_atendida", "actualizado_por_id", "actualizado_en"])
            linea.cantidad_confirmada = cantidad_real
            linea.confirmada = True
            linea.observacion = observacion
            linea.confirmada_en = timezone.now()
            linea.actualizado_por_id = actor.id
            linea.save(update_fields=["cantidad_confirmada", "confirmada", "observacion", "confirmada_en", "actualizado_por_id", "actualizado_en"])

            if cantidad_real > 0:
                MovimientoInventarioORM.objects.create(
                    producto_id=stock.producto_id,
                    lote_id=stock.lote_id,
                    ubicacion_origen_id=stock.ubicacion_id,
                    tipo=MovimientoInventarioORM.Tipo.SALIDA,
                    cantidad=cantidad_real,
                    fecha=timezone.now(),
                    usuario_id=actor.id,
                    motivo=f"Picking de orden {linea_orden.orden.numero}",
                    referencia_documental=str(tarea.id),
                    creado_por_id=actor.id,
                    actualizado_por_id=actor.id,
                )
            if self._repo.total_stock_producto(tarea.orden.almacen_id, stock.producto_id) == 0:
                evento_agotado = EventoDominio(
                    nombre="ProductoAgotado",
                    agregado_id=stock.producto_id,
                    datos={"producto_id": str(stock.producto_id), "almacen_id": str(tarea.orden.almacen_id)},
                )
                transaction.on_commit(lambda: self._publicar(evento_agotado))

            if not self._repo.lineas_pendientes(tarea.id):
                tarea.estado = TareaPickingORM.Estado.COMPLETADA
                tarea.completada_en = timezone.now()
                tarea.actualizado_por_id = actor.id
                tarea.save(update_fields=["estado", "completada_en", "actualizado_por_id", "actualizado_en"])
                orden_ids = list(tarea.ordenes_lote.values_list("id", flat=True)) or [tarea.orden_id]
                ordenes = list(OrdenPedidoORM.objects.select_for_update().filter(id__in=orden_ids).order_by("id"))
                for orden in ordenes:
                    lineas_orden = self._repo.lineas_orden(orden.id)
                    if all(x.cantidad_atendida >= x.cantidad_solicitada for x in lineas_orden):
                        orden.estado = OrdenPedidoORM.Estado.COMPLETADA
                        DespachoORM.objects.get_or_create(
                            orden=orden,
                            defaults={
                                "numero": f"DSP-{orden.numero}",
                                "estado": DespachoORM.Estado.PREPARADO,
                                "preparado_en": timezone.now(),
                                "preparado_por_id": actor.id,
                                "creado_por_id": actor.id,
                                "actualizado_por_id": actor.id,
                            },
                        )
                    elif self._repo.existe_tarea_activa_orden(orden.id):
                        orden.estado = OrdenPedidoORM.Estado.EN_PREPARACION
                    else:
                        orden.estado = OrdenPedidoORM.Estado.PENDIENTE
                    orden.actualizado_por_id = actor.id
                    orden.save(update_fields=["estado", "actualizado_por_id", "actualizado_en"])
                    evento_completada = EventoDominio(
                        nombre="TareaCompletada", agregado_id=tarea.id,
                        datos={"orden_id": str(orden.id), "operario_id": str(tarea.operario_id)},
                    )
                    transaction.on_commit(lambda evento=evento_completada: self._publicar(evento))
        return self._convertir(self._repo.obtener_tarea(tarea.id))

    def actual(self, *, actor: Usuario) -> TareaRespuestaDTO | None:
        _exigir(actor, "picking.propias")
        tarea = self._repo.tarea_actual_operario(actor.id)
        return self._convertir(tarea) if tarea else None

    def listar(self, *, actor: Usuario, estado: str = "") -> tuple[TareaRespuestaDTO, ...]:
        if actor.rol_codigo == RolUsuario.OPERARIO:
            _exigir(actor, "picking.propias")
            operario_id = actor.id
        else:
            _exigir(actor, "picking.ver")
            operario_id = None
        return tuple(self._convertir(tarea) for tarea in self._repo.listar_tareas(operario_id=operario_id, estado=estado))

    def consolidacion(self, *, actor: Usuario) -> tuple[ConsolidacionOrdenDTO, ...]:
        """Consolida progreso por zona, reservas activas y preparación de despacho por orden."""
        _exigir(actor, "picking.ver")
        ordenes = self._repo.listar_ordenes_para_consolidacion()
        resultado: list[ConsolidacionOrdenDTO] = []
        for orden in ordenes:
            lineas_orden = list(orden.lineas.all())
            solicitadas = sum((l.cantidad_solicitada for l in lineas_orden), Decimal("0"))
            atendidas = sum((l.cantidad_atendida for l in lineas_orden), Decimal("0"))
            por_tarea: dict[UUID, dict[str, object]] = {}
            en_picking = Decimal("0")
            tareas_relacionadas = {
                t.id: t
                for t in list(orden.tareas_picking.all()) + list(orden.tareas_lote_picking.all())
                if t.estado != TareaPickingORM.Estado.CANCELADA
            }
            for tarea_id, tarea in sorted(tareas_relacionadas.items(), key=lambda par: par[1].creado_en):
                por_tarea[tarea_id] = {
                    "tarea": tarea,
                    "asignadas": Decimal("0"),
                    "confirmadas": Decimal("0"),
                    "totales": 0,
                    "hechas": 0,
                }
            for linea in lineas_orden:
                for asignacion in linea.asignaciones_picking.all():
                    tarea = asignacion.parada.tarea
                    if tarea.estado == TareaPickingORM.Estado.CANCELADA:
                        continue
                    entrada = por_tarea.get(tarea.id)
                    if entrada is None:
                        entrada = {
                            "tarea": tarea,
                            "asignadas": Decimal("0"),
                            "confirmadas": Decimal("0"),
                            "totales": 0,
                            "hechas": 0,
                        }
                        por_tarea[tarea.id] = entrada
                    entrada["asignadas"] = Decimal(entrada["asignadas"]) + asignacion.cantidad_asignada
                    entrada["totales"] = int(entrada["totales"]) + 1
                    if asignacion.confirmada:
                        entrada["confirmadas"] = Decimal(entrada["confirmadas"]) + asignacion.cantidad_confirmada
                        entrada["hechas"] = int(entrada["hechas"]) + 1
                    elif tarea.estado in (TareaPickingORM.Estado.ASIGNADA, TareaPickingORM.Estado.EN_CURSO):
                        en_picking += asignacion.cantidad_asignada
            try:
                despacho = orden.despacho
            except DespachoORM.DoesNotExist:
                despacho = None
            tareas_zonales = tuple(
                ConsolidacionZonaDTO(
                    tarea_id=t_id,
                    zona_id=datos["tarea"].zona_id,
                    zona_codigo=datos["tarea"].zona.codigo if datos["tarea"].zona_id else None,
                    operario_nombre=datos["tarea"].operario.nombre_completo,
                    estado=datos["tarea"].estado,
                    unidades_asignadas=Decimal(datos["asignadas"]),
                    unidades_confirmadas=Decimal(datos["confirmadas"]),
                    lineas_totales=int(datos["totales"]),
                    lineas_confirmadas=int(datos["hechas"]),
                )
                for t_id, datos in por_tarea.items()
            )
            completadas = sum(1 for t in tareas_zonales if t.estado == TareaPickingORM.Estado.COMPLETADA)
            activas = sum(1 for t in tareas_zonales if t.estado in (TareaPickingORM.Estado.ASIGNADA, TareaPickingORM.Estado.EN_CURSO))
            resultado.append(
                ConsolidacionOrdenDTO(
                    orden_id=orden.id,
                    numero=orden.numero,
                    cliente_nombre=orden.cliente.nombre,
                    estado=orden.estado,
                    unidades_solicitadas=solicitadas,
                    unidades_atendidas=atendidas,
                    unidades_en_picking=en_picking,
                    unidades_faltantes_asignar=max(Decimal("0"), solicitadas - atendidas - en_picking),
                    tareas_totales=len(tareas_zonales),
                    tareas_completadas=completadas,
                    tareas_activas=activas,
                    listo_para_despacho=orden.estado == OrdenPedidoORM.Estado.COMPLETADA and despacho is not None,
                    despacho_numero=despacho.numero if despacho else None,
                    despacho_estado=despacho.estado if despacho else None,
                    tareas_zonales=tareas_zonales,
                )
            )
        return tuple(resultado)

    def _autorizar_tarea(self, tarea: TareaPickingORM | None, actor: Usuario) -> None:
        if tarea is None:
            raise TareaNoEncontradaError("La tarea solicitada no existe.")
        if actor.rol_codigo == RolUsuario.OPERARIO:
            _exigir(actor, "picking.propias")
            if tarea.operario_id != actor.id:
                raise PermisoDenegadoError("La tarea no está asignada a tu usuario.")
        else:
            _exigir(actor, "picking.gestionar")

    def _publicar(self, evento: EventoDominio) -> None:
        if self._publicador_eventos:
            self._publicador_eventos.publicar(evento)

    def _convertir(self, tarea: TareaPickingORM | None) -> TareaRespuestaDTO:
        if tarea is None:
            raise TareaNoEncontradaError("La tarea solicitada no existe.")
        paradas: list[ParadaRespuestaDTO] = []
        asignadas_por_linea: dict[UUID, Decimal] = defaultdict(lambda: Decimal("0"))
        for parada in tarea.paradas.all():
            lineas = []
            for asignacion in parada.lineas.all():
                if not asignacion.confirmada:
                    asignadas_por_linea[asignacion.linea_orden_id] += asignacion.cantidad_asignada
                lineas.append(
                    LineaTareaRespuestaDTO(
                        id=asignacion.id,
                        orden_id=asignacion.linea_orden.orden_id,
                        numero_orden=asignacion.linea_orden.orden.numero,
                        linea_orden_id=asignacion.linea_orden_id,
                        sku=asignacion.linea_orden.producto.sku,
                        producto_nombre=asignacion.linea_orden.producto.nombre,
                        lote=asignacion.stock.lote.codigo_lote if asignacion.stock.lote_id else None,
                        cantidad_solicitada=asignacion.linea_orden.cantidad_solicitada,
                        cantidad_asignada=asignacion.cantidad_asignada,
                        cantidad_confirmada=asignacion.cantidad_confirmada,
                        confirmada=asignacion.confirmada,
                        observacion=asignacion.observacion,
                    )
                )
            paradas.append(
                ParadaRespuestaDTO(
                    id=parada.id,
                    secuencia=parada.secuencia,
                    ubicacion_id=parada.ubicacion_id,
                    codigo_ubicacion=parada.ubicacion.codigo_ubicacion,
                    distancia_desde_anterior_m=parada.distancia_desde_anterior_m,
                    lineas=tuple(lineas),
                )
            )
        orden_ids = list(tarea.ordenes_lote.values_list("id", flat=True)) or [tarea.orden_id]
        orden_lines = list(LineaOrdenORM.objects.filter(orden_id__in=orden_ids).select_related("orden"))
        reservado_activo = self._repo.reservado_activo_por_lineas([l.id for l in orden_lines])
        faltan = sum(
            (max(Decimal("0"), linea.cantidad_solicitada - linea.cantidad_atendida - reservado_activo.get(linea.id, asignadas_por_linea[linea.id])) for linea in orden_lines),
            Decimal("0"),
        )
        return TareaRespuestaDTO(
            id=tarea.id,
            orden_id=tarea.orden_id,
            numero_orden=tarea.orden.numero,
            operario_id=tarea.operario_id,
            operario_nombre=tarea.operario.nombre_completo,
            estado=tarea.estado,
            distancia_basica_m=tarea.distancia_basica_m,
            distancia_planificada_m=tarea.distancia_planificada_m,
            algoritmo_ruta=tarea.algoritmo_ruta,
            faltan_unidades=faltan,
            iniciada_en=tarea.iniciada_en.isoformat() if tarea.iniciada_en else None,
            completada_en=tarea.completada_en.isoformat() if tarea.completada_en else None,
            paradas=tuple(paradas),
            ordenes=tuple(
                OrdenIncluidaRespuestaDTO(id=orden.id, numero=orden.numero)
                for orden in tarea.ordenes_lote.all().order_by("numero")
            ) or (OrdenIncluidaRespuestaDTO(id=tarea.orden_id, numero=tarea.orden.numero),),
            zona_id=tarea.zona_id,
            zona_codigo=tarea.zona.codigo if tarea.zona_id else None,
        )
