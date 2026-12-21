"""Entidades puras del ciclo de vida de una orden de pedido."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from dominio.shared.entidades import EntidadBase
from dominio.shared.excepciones import ValidacionDominioError


class EstadoOrden(StrEnum):
    BORRADOR = "BORRADOR"
    PENDIENTE = "PENDIENTE"
    EN_PREPARACION = "EN_PREPARACION"
    COMPLETADA = "COMPLETADA"
    CANCELADA = "CANCELADA"


class PrioridadOrden(StrEnum):
    BAJA = "BAJA"
    NORMAL = "NORMAL"
    ALTA = "ALTA"
    URGENTE = "URGENTE"


@dataclass(kw_only=True)
class Cliente(EntidadBase):
    codigo: str
    nombre: str
    correo: str = ""
    telefono: str = ""
    activo: bool = True

    def __post_init__(self) -> None:
        self.codigo = self.codigo.strip().upper()
        self.nombre = " ".join(self.nombre.strip().split())
        if not self.codigo or not self.nombre:
            raise ValidacionDominioError("El cliente requiere codigo y nombre.")


@dataclass(kw_only=True)
class LineaOrden(EntidadBase):
    producto_id: UUID
    cantidad_solicitada: Decimal
    cantidad_atendida: Decimal = Decimal("0")

    def __post_init__(self) -> None:
        if self.cantidad_solicitada <= 0:
            raise ValidacionDominioError("La cantidad solicitada debe ser mayor que cero.")
        if self.cantidad_atendida < 0 or self.cantidad_atendida > self.cantidad_solicitada:
            raise ValidacionDominioError("La cantidad atendida no puede superar lo solicitado.")


@dataclass(kw_only=True)
class OrdenPedido(EntidadBase):
    numero: str
    cliente_id: UUID
    almacen_id: UUID
    fecha_solicitud: date
    fecha_requerida: date
    prioridad: PrioridadOrden = PrioridadOrden.NORMAL
    estado: EstadoOrden = EstadoOrden.PENDIENTE
    lineas: list[LineaOrden] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.numero = self.numero.strip().upper()
        if not self.numero:
            raise ValidacionDominioError("El numero de orden es obligatorio.")
        if self.fecha_requerida < self.fecha_solicitud:
            raise ValidacionDominioError("La fecha requerida no puede preceder a la solicitud.")
        if not self.lineas:
            raise ValidacionDominioError("La orden debe incluir al menos una linea.")
        if len({linea.producto_id for linea in self.lineas}) != len(self.lineas):
            raise ValidacionDominioError("No se permiten productos duplicados en la orden.")
