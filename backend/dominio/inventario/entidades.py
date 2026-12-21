"""Entidades puras de dominio para categorias, productos, lotes, stock y movimientos."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from enum import StrEnum
import re
from uuid import UUID

from dominio.shared.entidades import EntidadBase, ahora_utc
from dominio.shared.eventos import EventoDominio

from .excepciones import (
    StockInsuficienteError,
    ValidacionInventarioError,
)

_REGEX_CODIGO = re.compile(r"^[A-Z0-9][A-Z0-9._-]*$")
CERO = Decimal("0")


class EstadoLote(StrEnum):
    DISPONIBLE = "DISPONIBLE"
    BLOQUEADO = "BLOQUEADO"
    VENCIDO = "VENCIDO"
    AGOTADO = "AGOTADO"


class TipoMovimiento(StrEnum):
    ENTRADA = "ENTRADA"
    SALIDA = "SALIDA"
    AJUSTE_POSITIVO = "AJUSTE_POSITIVO"
    AJUSTE_NEGATIVO = "AJUSTE_NEGATIVO"
    TRASLADO = "TRASLADO"


class EstrategiaSeleccionLote(StrEnum):
    FIFO = "FIFO"
    FEFO = "FEFO"


def normalizar_codigo_inv(valor: str, campo: str, max_len: int = 40) -> str:
    limpio = (valor or "").strip().upper()
    if not limpio or len(limpio) > max_len or not _REGEX_CODIGO.match(limpio):
        raise ValidacionInventarioError(
            f"El campo {campo} debe tener entre 1 y {max_len} caracteres alfanumericos, punto, guion o guion bajo."
        )
    return limpio


def normalizar_decimal_no_negativo(valor: Decimal | int | str, campo: str) -> Decimal:
    try:
        dec = Decimal(str(valor)).quantize(Decimal("0.001"))
    except Exception as exc:
        raise ValidacionInventarioError(f"El campo {campo} debe ser numerico.") from exc
    if dec < CERO:
        raise ValidacionInventarioError(f"El campo {campo} no puede ser negativo.")
    return dec


def normalizar_decimal_positivo(valor: Decimal | int | str, campo: str) -> Decimal:
    dec = normalizar_decimal_no_negativo(valor, campo)
    if dec <= CERO:
        raise ValidacionInventarioError(f"El campo {campo} debe ser mayor que cero.")
    return dec


@dataclass(kw_only=True)
class Categoria(EntidadBase):
    """Clasificacion logica de productos del almacen."""

    nombre: str
    codigo: str
    descripcion: str = ""
    activo: bool = True

    def __post_init__(self) -> None:
        self.nombre = " ".join((self.nombre or "").strip().split())
        if len(self.nombre) < 2 or len(self.nombre) > 120:
            raise ValidacionInventarioError(
                "El nombre de la categoria debe tener entre 2 y 120 caracteres."
            )
        self.codigo = normalizar_codigo_inv(self.codigo, "codigo", 30)
        self.descripcion = (self.descripcion or "").strip()[:500]

    def actualizar_datos(
        self,
        *,
        nombre: str | None = None,
        codigo: str | None = None,
        descripcion: str | None = None,
        actor_id: UUID | None = None,
    ) -> None:
        if nombre is not None:
            limpio = " ".join(nombre.strip().split())
            if len(limpio) < 2 or len(limpio) > 120:
                raise ValidacionInventarioError(
                    "El nombre de la categoria debe tener entre 2 y 120 caracteres."
                )
            self.nombre = limpio
        if codigo is not None:
            self.codigo = normalizar_codigo_inv(codigo, "codigo", 30)
        if descripcion is not None:
            self.descripcion = descripcion.strip()[:500]
        self.marcar_actualizacion(usuario_id=actor_id)

    def activar(self, actor_id: UUID) -> None:
        if self.activo:
            raise ValidacionInventarioError("La categoria ya se encuentra activa.")
        self.activo = True
        self.marcar_actualizacion(usuario_id=actor_id)

    def desactivar(self, actor_id: UUID) -> None:
        if not self.activo:
            raise ValidacionInventarioError("La categoria ya se encuentra inactiva.")
        self.activo = False
        self.marcar_actualizacion(usuario_id=actor_id)


@dataclass(kw_only=True)
class Producto(EntidadBase):
    """Maestro de SKU y especificaciones logisticas del almacen."""

    sku: str
    nombre: str
    categoria_id: UUID
    unidad_medida: str = "UN"
    peso_kg: Decimal = Decimal("0.000")
    codigo_barras: str | None = None
    ubicacion_principal_id: UUID | None = None
    stock_minimo: Decimal = Decimal("0.000")
    requiere_vencimiento: bool = False
    activo: bool = True

    def __post_init__(self) -> None:
        self.sku = normalizar_codigo_inv(self.sku, "sku", 50)
        self.nombre = " ".join((self.nombre or "").strip().split())
        if len(self.nombre) < 2 or len(self.nombre) > 180:
            raise ValidacionInventarioError(
                "El nombre del producto debe tener entre 2 y 180 caracteres."
            )
        self.unidad_medida = (self.unidad_medida or "UN").strip().upper()
        if not self.unidad_medida or len(self.unidad_medida) > 20:
            raise ValidacionInventarioError("Unidad de medida invalida.")
        self.peso_kg = normalizar_decimal_no_negativo(self.peso_kg, "peso_kg")
        self.stock_minimo = normalizar_decimal_no_negativo(self.stock_minimo, "stock_minimo")
        if self.codigo_barras is not None:
            cb = self.codigo_barras.strip()
            self.codigo_barras = cb if cb else None

    def actualizar_datos(
        self,
        *,
        sku: str | None = None,
        nombre: str | None = None,
        categoria_id: UUID | None = None,
        unidad_medida: str | None = None,
        peso_kg: Decimal | int | str | None = None,
        codigo_barras: str | None | object = ...,  # type: ignore[assignment]
        ubicacion_principal_id: UUID | None | object = ...,  # type: ignore[assignment]
        stock_minimo: Decimal | int | str | None = None,
        requiere_vencimiento: bool | None = None,
        actor_id: UUID | None = None,
    ) -> None:
        if sku is not None:
            self.sku = normalizar_codigo_inv(sku, "sku", 50)
        if nombre is not None:
            limpio = " ".join(nombre.strip().split())
            if len(limpio) < 2 or len(limpio) > 180:
                raise ValidacionInventarioError(
                    "El nombre del producto debe tener entre 2 y 180 caracteres."
                )
            self.nombre = limpio
        if categoria_id is not None:
            self.categoria_id = categoria_id
        if unidad_medida is not None:
            um = unidad_medida.strip().upper()
            if not um or len(um) > 20:
                raise ValidacionInventarioError("Unidad de medida invalida.")
            self.unidad_medida = um
        if peso_kg is not None:
            self.peso_kg = normalizar_decimal_no_negativo(peso_kg, "peso_kg")
        if codigo_barras is not ...:
            self.codigo_barras = (
                codigo_barras.strip() or None  # type: ignore[union-attr]
                if isinstance(codigo_barras, str)
                else None
            )
        if ubicacion_principal_id is not ...:
            self.ubicacion_principal_id = ubicacion_principal_id  # type: ignore[assignment]
        if stock_minimo is not None:
            self.stock_minimo = normalizar_decimal_no_negativo(stock_minimo, "stock_minimo")
        if requiere_vencimiento is not None:
            self.requiere_vencimiento = bool(requiere_vencimiento)
        self.marcar_actualizacion(usuario_id=actor_id)
        self.registrar_evento(
            EventoDominio(
                nombre="inventario.producto_actualizado",
                agregado_id=self.id,
                datos={"sku": self.sku},
            )
        )

    def activar(self, actor_id: UUID) -> None:
        if self.activo:
            raise ValidacionInventarioError("El producto ya se encuentra activo.")
        self.activo = True
        self.marcar_actualizacion(usuario_id=actor_id)

    def desactivar(self, actor_id: UUID) -> None:
        if not self.activo:
            raise ValidacionInventarioError("El producto ya se encuentra inactivo.")
        self.activo = False
        self.marcar_actualizacion(usuario_id=actor_id)


@dataclass(kw_only=True)
class Lote(EntidadBase):
    """Control de trazabilidad de lote y vencimiento opcional de un producto."""

    producto_id: UUID
    codigo_lote: str
    fecha_ingreso: date
    fecha_vencimiento: date | None = None
    estado: EstadoLote = EstadoLote.DISPONIBLE

    def __post_init__(self) -> None:
        self.codigo_lote = normalizar_codigo_inv(self.codigo_lote, "codigo_lote", 60)
        if isinstance(self.estado, str) and not isinstance(self.estado, EstadoLote):
            self.estado = EstadoLote(self.estado)
        if self.fecha_vencimiento is not None and self.fecha_vencimiento < self.fecha_ingreso:
            raise ValidacionInventarioError(
                "La fecha de vencimiento no puede ser anterior a la fecha de ingreso."
            )

    def esta_vencido(self, referencia: date | None = None) -> bool:
        if self.fecha_vencimiento is None:
            return False
        hoy = referencia or date.today()
        return self.fecha_vencimiento < hoy

    def esta_proximo_a_vencer(
        self, dias_umbral: int = 30, referencia: date | None = None
    ) -> bool:
        if self.fecha_vencimiento is None:
            return False
        hoy = referencia or date.today()
        limite = hoy + timedelta(days=dias_umbral)
        return hoy <= self.fecha_vencimiento <= limite

    def es_operable_para_entrada(self) -> bool:
        return self.estado != EstadoLote.VENCIDO and not self.esta_vencido()

    def es_operable_para_salida(self) -> bool:
        return self.estado == EstadoLote.DISPONIBLE and not self.esta_vencido()


@dataclass(kw_only=True)
class StockUbicacion(EntidadBase):
    """Saldo exacto de un producto y lote dentro de una ubicacion fisica."""

    producto_id: UUID
    ubicacion_id: UUID
    lote_id: UUID | None = None
    cantidad_disponible: Decimal = Decimal("0.000")
    cantidad_reservada: Decimal = Decimal("0.000")
    cantidad_bloqueada: Decimal = Decimal("0.000")

    def __post_init__(self) -> None:
        self.cantidad_disponible = normalizar_decimal_no_negativo(
            self.cantidad_disponible, "cantidad_disponible"
        )
        self.cantidad_reservada = normalizar_decimal_no_negativo(
            self.cantidad_reservada, "cantidad_reservada"
        )
        self.cantidad_bloqueada = normalizar_decimal_no_negativo(
            self.cantidad_bloqueada, "cantidad_bloqueada"
        )

    @property
    def cantidad_total(self) -> Decimal:
        return (
            self.cantidad_disponible + self.cantidad_reservada + self.cantidad_bloqueada
        )

    @property
    def esta_agotado(self) -> bool:
        return self.cantidad_disponible <= CERO

    def aplicar_entrada(self, cantidad: Decimal, actor_id: UUID | None = None) -> None:
        qty = normalizar_decimal_positivo(cantidad, "cantidad")
        self.cantidad_disponible += qty
        self.marcar_actualizacion(usuario_id=actor_id)

    def aplicar_salida(self, cantidad: Decimal, actor_id: UUID | None = None) -> None:
        qty = normalizar_decimal_positivo(cantidad, "cantidad")
        if self.cantidad_disponible < qty:
            raise StockInsuficienteError(
                mensaje=(
                    f"Stock disponible insuficiente. Disponible: {self.cantidad_disponible}, "
                    f"solicitado: {qty}."
                ),
                detalles={
                    "disponible": str(self.cantidad_disponible),
                    "solicitado": str(qty),
                },
            )
        self.cantidad_disponible -= qty
        self.marcar_actualizacion(usuario_id=actor_id)


@dataclass(kw_only=True)
class MovimientoInventario(EntidadBase):
    """Registro inmutable de trazabilidad de cada variacion de inventario."""

    producto_id: UUID
    lote_id: UUID | None = None
    ubicacion_origen_id: UUID | None = None
    ubicacion_destino_id: UUID | None = None
    tipo: TipoMovimiento
    cantidad: Decimal
    usuario_id: UUID
    motivo: str
    referencia_documental: str = ""
    clave_idempotencia: str | None = None
    fecha: datetime = field(default_factory=ahora_utc)

    def __post_init__(self) -> None:
        if isinstance(self.tipo, str) and not isinstance(self.tipo, TipoMovimiento):
            self.tipo = TipoMovimiento(self.tipo)
        self.cantidad = normalizar_decimal_positivo(self.cantidad, "cantidad")
        self.motivo = (self.motivo or "").strip()
        if len(self.motivo) < 3 or len(self.motivo) > 255:
            raise ValidacionInventarioError(
                "El motivo del movimiento debe tener entre 3 y 255 caracteres."
            )
        self.referencia_documental = (self.referencia_documental or "").strip()[:100]
        if self.clave_idempotencia is not None:
            clave = self.clave_idempotencia.strip()[:120]
            self.clave_idempotencia = clave if clave else None

        if self.tipo in (TipoMovimiento.ENTRADA, TipoMovimiento.AJUSTE_POSITIVO):
            if self.ubicacion_destino_id is None:
                raise ValidacionInventarioError(
                    "Los movimientos de entrada o ajuste positivo requieren ubicacion destino."
                )
        elif self.tipo in (TipoMovimiento.SALIDA, TipoMovimiento.AJUSTE_NEGATIVO):
            if self.ubicacion_origen_id is None:
                raise ValidacionInventarioError(
                    "Los movimientos de salida o ajuste negativo requieren ubicacion origen."
                )
        elif self.tipo == TipoMovimiento.TRASLADO:
            if self.ubicacion_origen_id is None or self.ubicacion_destino_id is None:
                raise ValidacionInventarioError(
                    "Un traslado requiere ubicacion origen y ubicacion destino."
                )
            if self.ubicacion_origen_id == self.ubicacion_destino_id:
                raise ValidacionInventarioError(
                    "La ubicacion destino debe ser distinta a la ubicacion origen."
                )


def seleccionar_estrategia_lote(requiere_vencimiento: bool) -> EstrategiaSeleccionLote:
    """Determina la politica por defecto: FEFO cuando aplica vencimiento, FIFO en caso contrario."""
    return (
        EstrategiaSeleccionLote.FEFO
        if requiere_vencimiento
        else EstrategiaSeleccionLote.FIFO
    )
