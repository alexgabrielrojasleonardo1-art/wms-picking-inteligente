"""DTOs de entrada y salida para el ciclo de vida de pedidos."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True, kw_only=True)
class CrearClienteDTO:
    codigo: str
    nombre: str
    correo: str = ""
    telefono: str = ""


@dataclass(frozen=True, kw_only=True)
class CrearLineaOrdenDTO:
    producto_id: UUID
    cantidad: Decimal


@dataclass(frozen=True, kw_only=True)
class CrearOrdenDTO:
    numero: str
    cliente_id: UUID
    almacen_id: UUID
    fecha_solicitud: date
    fecha_requerida: date
    prioridad: str
    observaciones: str
    lineas: tuple[CrearLineaOrdenDTO, ...]


@dataclass(frozen=True, kw_only=True)
class LineaOrdenRespuestaDTO:
    id: UUID
    producto_id: UUID
    sku: str
    producto_nombre: str
    cantidad_solicitada: Decimal
    cantidad_disponible: Decimal
    cantidad_atendida: Decimal


@dataclass(frozen=True, kw_only=True)
class OrdenRespuestaDTO:
    id: UUID
    numero: str
    cliente_id: UUID
    cliente_codigo: str
    cliente_nombre: str
    almacen_id: UUID
    almacen_codigo: str
    prioridad: str
    estado: str
    fecha_solicitud: date
    fecha_requerida: date
    observaciones: str
    lineas: tuple[LineaOrdenRespuestaDTO, ...]
