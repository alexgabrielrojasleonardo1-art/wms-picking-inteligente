"""Casos de uso de clientes y órdenes de pedido."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from django.db import IntegrityError, transaction

from apps.shared.servicios import ServicioAplicacionBase
from dominio.ordenes.entidades import Cliente, LineaOrden, OrdenPedido, PrioridadOrden
from dominio.ordenes.excepciones import (
    ClienteDuplicadoError,
    ClienteNoEncontradoError,
    OrdenDuplicadaError,
    OrdenNoEncontradaError,
    ValidacionOrdenError,
)
from dominio.shared.eventos import EventoDominio, PublicadorEventosPort
from dominio.shared.excepciones import PermisoDenegadoError
from dominio.shared.excepciones import ValidacionDominioError
from dominio.shared.unidad_trabajo import UnidadTrabajoPort
from dominio.usuarios.entidades import Usuario
from infraestructura.persistencia.ordenes_models import (
    ClienteORM,
    LineaOrdenORM,
    OrdenPedidoORM,
)
from infraestructura.persistencia.ordenes_repositorios import RepositorioOrdenesDjango

from .dtos import (
    CrearClienteDTO,
    CrearOrdenDTO,
    LineaOrdenRespuestaDTO,
    OrdenRespuestaDTO,
)


def _exigir(actor: Usuario, permiso: str) -> None:
    if not actor.tiene_permiso(permiso):
        raise PermisoDenegadoError(
            mensaje="No tienes permiso para realizar esta operación.",
            detalles={"permiso_requerido": permiso},
        )


class ServicioOrdenes(ServicioAplicacionBase):
    def __init__(
        self,
        *,
        repositorio: RepositorioOrdenesDjango,
        unidad_trabajo: UnidadTrabajoPort,
        publicador_eventos: PublicadorEventosPort | None = None,
    ) -> None:
        super().__init__(unidad_trabajo, publicador_eventos)
        self._repo = repositorio

    def crear_cliente(self, *, dto: CrearClienteDTO, actor: Usuario) -> ClienteORM:
        _exigir(actor, "ordenes.gestionar")
        try:
            entidad = Cliente(codigo=dto.codigo, nombre=dto.nombre, correo=dto.correo, telefono=dto.telefono)
        except ValidacionDominioError as exc:
            raise ValidacionOrdenError(exc.mensaje, detalles=exc.detalles) from exc
        try:
            with transaction.atomic():
                return self._repo.guardar_cliente(ClienteORM(
                id=entidad.id,
                codigo=entidad.codigo,
                nombre=entidad.nombre,
                correo=entidad.correo,
                telefono=entidad.telefono,
                creado_por_id=actor.id,
                actualizado_por_id=actor.id,
                ))
        except IntegrityError as exc:
            raise ClienteDuplicadoError("Ya existe un cliente con ese código.") from exc

    def listar_clientes(self, *, actor: Usuario, q: str = "") -> tuple[ClienteORM, ...]:
        _exigir(actor, "ordenes.ver")
        return tuple(self._repo.listar_clientes(q.strip()))

    @staticmethod
    def _convertir(orden: OrdenPedidoORM, disponibilidad: dict[tuple[UUID, UUID], Decimal]) -> OrdenRespuestaDTO:
        return OrdenRespuestaDTO(
            id=orden.id,
            numero=orden.numero,
            cliente_id=orden.cliente_id,
            cliente_codigo=orden.cliente.codigo,
            cliente_nombre=orden.cliente.nombre,
            almacen_id=orden.almacen_id,
            almacen_codigo=orden.almacen.codigo,
            prioridad=orden.prioridad,
            estado=orden.estado,
            fecha_solicitud=orden.fecha_solicitud,
            fecha_requerida=orden.fecha_requerida,
            observaciones=orden.observaciones,
            lineas=tuple(
                LineaOrdenRespuestaDTO(
                    id=linea.id,
                    producto_id=linea.producto_id,
                    sku=linea.producto.sku,
                    producto_nombre=linea.producto.nombre,
                    cantidad_solicitada=linea.cantidad_solicitada,
                    cantidad_disponible=disponibilidad.get(
                        (orden.almacen_id, linea.producto_id), Decimal("0")
                    ),
                    cantidad_atendida=linea.cantidad_atendida,
                )
                for linea in orden.lineas.all()
            ),
        )

    def crear(self, *, dto: CrearOrdenDTO, actor: Usuario) -> OrdenRespuestaDTO:
        _exigir(actor, "ordenes.gestionar")
        try:
            prioridad = PrioridadOrden(dto.prioridad)
            entidad = OrdenPedido(
                numero=dto.numero,
                cliente_id=dto.cliente_id,
                almacen_id=dto.almacen_id,
                fecha_solicitud=dto.fecha_solicitud,
                fecha_requerida=dto.fecha_requerida,
                prioridad=prioridad,
                lineas=[
                    LineaOrden(producto_id=linea.producto_id, cantidad_solicitada=linea.cantidad)
                    for linea in dto.lineas
                ],
            )
        except (ValueError, TypeError) as exc:
            raise ValidacionOrdenError("Prioridad de orden no válida.") from exc
        except ValidacionDominioError as exc:
            raise ValidacionOrdenError(exc.mensaje, detalles=exc.detalles) from exc

        numero = entidad.numero
        if self._repo.existe_numero(numero):
            raise OrdenDuplicadaError("Ya existe una orden con ese número.")
        if self._repo.obtener_cliente(dto.cliente_id) is None:
            raise ClienteNoEncontradoError("El cliente no existe o está inactivo.")
        almacen = self._repo.obtener_almacen(dto.almacen_id)
        if almacen is None:
            raise ValidacionOrdenError("El almacén no existe o está inactivo.")
        productos = self._repo.productos_activos(linea.producto_id for linea in dto.lineas)
        if len(productos) != len(dto.lineas):
            raise ValidacionOrdenError("Todas las líneas deben referirse a productos activos.")

        orden = OrdenPedidoORM(
            id=entidad.id,
            numero=numero,
            cliente_id=dto.cliente_id,
            almacen_id=dto.almacen_id,
            prioridad=prioridad.value,
            estado=OrdenPedidoORM.Estado.PENDIENTE,
            fecha_solicitud=dto.fecha_solicitud,
            fecha_requerida=dto.fecha_requerida,
            observaciones=dto.observaciones.strip(),
            creada_por_id=actor.id,
            creado_por_id=actor.id,
            actualizado_por_id=actor.id,
        )
        lineas = [
            LineaOrdenORM(
                id=linea.id,
                orden=orden,
                producto=productos[linea.producto_id],
                cantidad_solicitada=linea.cantidad_solicitada,
                creado_por_id=actor.id,
                actualizado_por_id=actor.id,
            )
            for linea in entidad.lineas
        ]
        try:
            with transaction.atomic():
                guardada = self._repo.guardar(orden, lineas)
                evento = EventoDominio(
                    nombre="orden.creada",
                    agregado_id=guardada.id,
                    datos={"numero": guardada.numero, "almacen_id": str(guardada.almacen_id)},
                )
                transaction.on_commit(
                    lambda: self._publicador_eventos.publicar(evento)
                    if self._publicador_eventos
                    else None
                )
        except IntegrityError as exc:
            raise OrdenDuplicadaError("El número de orden ya está registrado.") from exc
        return self._convertir(guardada, self._repo.disponibilidad_por_ordenes([guardada]))

    def listar(self, *, actor: Usuario, estado: str = "", q: str = "") -> tuple[OrdenRespuestaDTO, ...]:
        _exigir(actor, "ordenes.ver")
        ordenes = self._repo.listar(estado=estado.strip().upper(), q=q.strip())
        disponibilidad = self._repo.disponibilidad_por_ordenes(ordenes)
        return tuple(self._convertir(orden, disponibilidad) for orden in ordenes)

    def obtener(self, *, orden_id: UUID, actor: Usuario) -> OrdenRespuestaDTO:
        _exigir(actor, "ordenes.ver")
        orden = self._repo.obtener(orden_id)
        if orden is None:
            raise OrdenNoEncontradaError("La orden solicitada no existe.")
        disponibilidad = self._repo.disponibilidad_por_ordenes([orden])
        return self._convertir(orden, disponibilidad)
