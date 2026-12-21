"""DTOs de la capa de aplicacion para el modulo de inventario."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from dominio.inventario.entidades import (
    Categoria,
    EstadoLote,
    Lote,
    Producto,
    TipoMovimiento,
)
from dominio.inventario.puertos import (
    AlertaStockProducto,
    CandidatoPicking,
    MovimientoDetallado,
    ResumenInventarioMetricas,
    StockDetallado,
)

_NO_SUMINISTRADO = object()


@dataclass(frozen=True)
class CategoriaDTO:
    id: str
    codigo: str
    nombre: str
    descripcion: str
    activo: bool
    productos_activos: int
    creado_en: str
    actualizado_en: str

    @classmethod
    def desde_entidad(cls, c: Categoria, productos_activos: int = 0) -> CategoriaDTO:
        return cls(
            id=str(c.id),
            codigo=c.codigo,
            nombre=c.nombre,
            descripcion=c.descripcion,
            activo=c.activo,
            productos_activos=productos_activos,
            creado_en=c.creado_en.isoformat(),
            actualizado_en=c.actualizado_en.isoformat(),
        )


@dataclass(frozen=True)
class ProductoDTO:
    id: str
    sku: str
    nombre: str
    categoria_id: str
    categoria_nombre: str
    unidad_medida: str
    peso_kg: str
    codigo_barras: str | None
    ubicacion_principal_id: str | None
    ubicacion_principal_codigo: str | None
    stock_minimo: str
    requiere_vencimiento: bool
    activo: bool
    cantidad_disponible: str
    cantidad_reservada: str
    cantidad_bloqueada: str
    estado_stock: str
    creado_en: str
    actualizado_en: str

    @classmethod
    def desde_entidad(
        cls,
        p: Producto,
        *,
        categoria_nombre: str = "",
        ubicacion_principal_codigo: str | None = None,
        disp: Decimal = Decimal("0.000"),
        res: Decimal = Decimal("0.000"),
        bloq: Decimal = Decimal("0.000"),
    ) -> ProductoDTO:
        if disp <= 0:
            estado_stock = "AGOTADO"
        elif p.stock_minimo > 0 and disp < p.stock_minimo:
            estado_stock = "STOCK_BAJO"
        else:
            estado_stock = "DISPONIBLE"
        return cls(
            id=str(p.id),
            sku=p.sku,
            nombre=p.nombre,
            categoria_id=str(p.categoria_id),
            categoria_nombre=categoria_nombre,
            unidad_medida=p.unidad_medida,
            peso_kg=str(p.peso_kg),
            codigo_barras=p.codigo_barras,
            ubicacion_principal_id=(
                str(p.ubicacion_principal_id) if p.ubicacion_principal_id else None
            ),
            ubicacion_principal_codigo=ubicacion_principal_codigo,
            stock_minimo=str(p.stock_minimo),
            requiere_vencimiento=p.requiere_vencimiento,
            activo=p.activo,
            cantidad_disponible=str(disp),
            cantidad_reservada=str(res),
            cantidad_bloqueada=str(bloq),
            estado_stock=estado_stock,
            creado_en=p.creado_en.isoformat(),
            actualizado_en=p.actualizado_en.isoformat(),
        )


@dataclass(frozen=True)
class LoteDTO:
    id: str
    producto_id: str
    producto_sku: str
    producto_nombre: str
    codigo_lote: str
    fecha_ingreso: str
    fecha_vencimiento: str | None
    estado: str
    proximo_a_vencer: bool
    vencido: bool
    creado_en: str

    @classmethod
    def desde_entidad(
        cls,
        lote: Lote,
        *,
        producto_sku: str = "",
        producto_nombre: str = "",
        dias_umbral: int = 30,
    ) -> LoteDTO:
        return cls(
            id=str(lote.id),
            producto_id=str(lote.producto_id),
            producto_sku=producto_sku,
            producto_nombre=producto_nombre,
            codigo_lote=lote.codigo_lote,
            fecha_ingreso=lote.fecha_ingreso.isoformat(),
            fecha_vencimiento=(
                lote.fecha_vencimiento.isoformat() if lote.fecha_vencimiento else None
            ),
            estado=lote.estado.value,
            proximo_a_vencer=lote.esta_proximo_a_vencer(dias_umbral=dias_umbral),
            vencido=lote.esta_vencido(),
            creado_en=lote.creado_en.isoformat(),
        )


@dataclass(frozen=True)
class StockDetalladoDTO:
    stock_id: str
    producto_id: str
    sku: str
    producto_nombre: str
    unidad_medida: str
    peso_kg: str
    stock_minimo: str
    almacen_id: str
    almacen_codigo: str
    almacen_nombre: str
    pasillo_id: str
    pasillo_codigo: str
    orden_pasillo: int
    estante: str
    nivel: int
    ubicacion_id: str
    codigo_ubicacion: str
    ubicacion_activa: bool
    lote_id: str | None
    codigo_lote: str | None
    fecha_ingreso_lote: str | None
    fecha_vencimiento_lote: str | None
    estado_lote: str | None
    cantidad_disponible: str
    cantidad_reservada: str
    cantidad_bloqueada: str
    cantidad_total: str
    actualizado_en: str

    @classmethod
    def desde_detalle(cls, d: StockDetallado) -> StockDetalladoDTO:
        total = d.cantidad_disponible + d.cantidad_reservada + d.cantidad_bloqueada
        return cls(
            stock_id=str(d.stock_id),
            producto_id=str(d.producto_id),
            sku=d.sku,
            producto_nombre=d.producto_nombre,
            unidad_medida=d.unidad_medida,
            peso_kg=str(d.peso_kg),
            stock_minimo=str(d.stock_minimo),
            almacen_id=str(d.almacen_id),
            almacen_codigo=d.almacen_codigo,
            almacen_nombre=d.almacen_nombre,
            pasillo_id=str(d.pasillo_id),
            pasillo_codigo=d.pasillo_codigo,
            orden_pasillo=d.orden_pasillo,
            estante=d.estante,
            nivel=d.nivel,
            ubicacion_id=str(d.ubicacion_id),
            codigo_ubicacion=d.codigo_ubicacion,
            ubicacion_activa=d.ubicacion_activa,
            lote_id=str(d.lote_id) if d.lote_id else None,
            codigo_lote=d.codigo_lote,
            fecha_ingreso_lote=d.fecha_ingreso_lote.isoformat() if d.fecha_ingreso_lote else None,
            fecha_vencimiento_lote=(
                d.fecha_vencimiento_lote.isoformat() if d.fecha_vencimiento_lote else None
            ),
            estado_lote=d.estado_lote,
            cantidad_disponible=str(d.cantidad_disponible),
            cantidad_reservada=str(d.cantidad_reservada),
            cantidad_bloqueada=str(d.cantidad_bloqueada),
            cantidad_total=str(total),
            actualizado_en=d.actualizado_en.isoformat(),
        )


@dataclass(frozen=True)
class MovimientoDTO:
    id: str
    producto_id: str
    producto_sku: str
    producto_nombre: str
    lote_id: str | None
    lote_codigo: str | None
    ubicacion_origen_id: str | None
    ubicacion_origen_codigo: str | None
    ubicacion_destino_id: str | None
    ubicacion_destino_codigo: str | None
    tipo: str
    cantidad: str
    fecha: str
    usuario_id: str
    usuario_username: str
    usuario_nombre: str
    motivo: str
    referencia_documental: str

    @classmethod
    def desde_detalle(cls, d: MovimientoDetallado) -> MovimientoDTO:
        m = d.movimiento
        return cls(
            id=str(m.id),
            producto_id=str(m.producto_id),
            producto_sku=d.producto_sku,
            producto_nombre=d.producto_nombre,
            lote_id=str(m.lote_id) if m.lote_id else None,
            lote_codigo=d.lote_codigo,
            ubicacion_origen_id=str(m.ubicacion_origen_id) if m.ubicacion_origen_id else None,
            ubicacion_origen_codigo=d.ubicacion_origen_codigo,
            ubicacion_destino_id=str(m.ubicacion_destino_id) if m.ubicacion_destino_id else None,
            ubicacion_destino_codigo=d.ubicacion_destino_codigo,
            tipo=m.tipo.value,
            cantidad=str(m.cantidad),
            fecha=m.fecha.isoformat(),
            usuario_id=str(m.usuario_id),
            usuario_username=d.usuario_username,
            usuario_nombre=d.usuario_nombre,
            motivo=m.motivo,
            referencia_documental=m.referencia_documental,
        )


@dataclass(frozen=True)
class AlertaStockDTO:
    producto_id: str
    sku: str
    nombre: str
    categoria_nombre: str
    stock_minimo: str
    cantidad_disponible_total: str
    cantidad_reservada_total: str
    cantidad_bloqueada_total: str
    tipo_alerta: str

    @classmethod
    def desde_entidad(cls, a: AlertaStockProducto) -> AlertaStockDTO:
        return cls(
            producto_id=str(a.producto_id),
            sku=a.sku,
            nombre=a.nombre,
            categoria_nombre=a.categoria_nombre,
            stock_minimo=str(a.stock_minimo),
            cantidad_disponible_total=str(a.cantidad_disponible_total),
            cantidad_reservada_total=str(a.cantidad_reservada_total),
            cantidad_bloqueada_total=str(a.cantidad_bloqueada_total),
            tipo_alerta=a.tipo_alerta,
        )


@dataclass(frozen=True)
class ResumenInventarioDTO:
    productos_activos: int
    existencias_disponibles: str
    existencias_reservadas: str
    existencias_bloqueadas: str
    productos_stock_bajo: int
    productos_agotados: int
    lotes_proximos_vencer: int
    total_movimientos: int

    @classmethod
    def desde_metricas(cls, r: ResumenInventarioMetricas) -> ResumenInventarioDTO:
        return cls(
            productos_activos=r.productos_activos,
            existencias_disponibles=str(r.existencias_disponibles),
            existencias_reservadas=str(r.existencias_reservadas),
            existencias_bloqueadas=str(r.existencias_bloqueadas),
            productos_stock_bajo=r.productos_stock_bajo,
            productos_agotados=r.productos_agotados,
            lotes_proximos_vencer=r.lotes_proximos_vencer,
            total_movimientos=r.total_movimientos,
        )


@dataclass(frozen=True)
class CandidatoPickingDTO:
    producto_id: str
    sku: str
    nombre: str
    peso_kg: str
    requiere_vencimiento: bool
    estrategia_sugerida: str
    almacen_id: str
    almacen_codigo: str
    pasillo_id: str
    pasillo_codigo: str
    orden_pasillo: int
    estante: str
    nivel: int
    ubicacion_id: str
    codigo_ubicacion: str
    lote_id: str | None
    codigo_lote: str | None
    fecha_ingreso: str | None
    fecha_vencimiento: str | None
    cantidad_disponible: str
    cantidad_reservada: str

    @classmethod
    def desde_entidad(cls, c: CandidatoPicking) -> CandidatoPickingDTO:
        return cls(
            producto_id=str(c.producto_id),
            sku=c.sku,
            nombre=c.nombre,
            peso_kg=str(c.peso_kg),
            requiere_vencimiento=c.requiere_vencimiento,
            estrategia_sugerida=c.estrategia_sugerida,
            almacen_id=str(c.almacen_id),
            almacen_codigo=c.almacen_codigo,
            pasillo_id=str(c.pasillo_id),
            pasillo_codigo=c.pasillo_codigo,
            orden_pasillo=c.orden_pasillo,
            estante=c.estante,
            nivel=c.nivel,
            ubicacion_id=str(c.ubicacion_id),
            codigo_ubicacion=c.codigo_ubicacion,
            lote_id=str(c.lote_id) if c.lote_id else None,
            codigo_lote=c.codigo_lote,
            fecha_ingreso=c.fecha_ingreso.isoformat() if c.fecha_ingreso else None,
            fecha_vencimiento=c.fecha_vencimiento.isoformat() if c.fecha_vencimiento else None,
            cantidad_disponible=str(c.cantidad_disponible),
            cantidad_reservada=str(c.cantidad_reservada),
        )


@dataclass(frozen=True)
class CrearCategoriaDTO:
    nombre: str
    codigo: str
    descripcion: str = ""
    activo: bool = True


@dataclass(frozen=True)
class ActualizarCategoriaDTO:
    nombre: str | None = None
    codigo: str | None = None
    descripcion: str | None = None


@dataclass(frozen=True)
class CrearProductoDTO:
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


@dataclass(frozen=True)
class ActualizarProductoDTO:
    sku: str | None = None
    nombre: str | None = None
    categoria_id: UUID | None = None
    unidad_medida: str | None = None
    peso_kg: Decimal | None = None
    codigo_barras: str | None | object = _NO_SUMINISTRADO
    ubicacion_principal_id: UUID | None | object = _NO_SUMINISTRADO
    stock_minimo: Decimal | None = None
    requiere_vencimiento: bool | None = None


@dataclass(frozen=True)
class CrearLoteDTO:
    producto_id: UUID
    codigo_lote: str
    fecha_ingreso: date
    fecha_vencimiento: date | None = None
    estado: EstadoLote = EstadoLote.DISPONIBLE


@dataclass(frozen=True)
class ActualizarLoteDTO:
    fecha_vencimiento: date | None | object = _NO_SUMINISTRADO
    estado: EstadoLote | None = None


@dataclass(frozen=True)
class OperacionEntradaDTO:
    producto_id: UUID
    ubicacion_destino_id: UUID
    cantidad: Decimal
    motivo: str
    lote_id: UUID | None = None
    referencia_documental: str = ""
    clave_idempotencia: str | None = None


@dataclass(frozen=True)
class OperacionSalidaDTO:
    producto_id: UUID
    ubicacion_origen_id: UUID
    cantidad: Decimal
    motivo: str
    lote_id: UUID | None = None
    referencia_documental: str = ""
    clave_idempotencia: str | None = None


@dataclass(frozen=True)
class OperacionAjusteDTO:
    producto_id: UUID
    ubicacion_id: UUID
    tipo: TipoMovimiento
    cantidad: Decimal
    motivo: str
    lote_id: UUID | None = None
    referencia_documental: str = ""
    clave_idempotencia: str | None = None


@dataclass(frozen=True)
class OperacionTrasladoDTO:
    producto_id: UUID
    ubicacion_origen_id: UUID
    ubicacion_destino_id: UUID
    cantidad: Decimal
    motivo: str
    lote_id: UUID | None = None
    referencia_documental: str = ""
    clave_idempotencia: str | None = None
