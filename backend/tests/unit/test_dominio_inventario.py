"""Pruebas unitarias puras del dominio de inventario (sin BD)."""

from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from dominio.inventario.entidades import (
    EstadoLote,
    EstrategiaSeleccionLote,
    Lote,
    MovimientoInventario,
    Producto,
    StockUbicacion,
    TipoMovimiento,
    seleccionar_estrategia_lote,
)
from dominio.inventario.excepciones import (
    StockInsuficienteError,
    ValidacionInventarioError,
)


def test_producto_normaliza_sku_y_valida_valores() -> None:
    prod = Producto(
        sku=" sku-aceite-01 ",
        nombre="Aceite Vegetal 1L",
        categoria_id=uuid4(),
        unidad_medida="un",
        peso_kg=Decimal("0.92"),
        stock_minimo=Decimal("10"),
    )
    assert prod.sku == "SKU-ACEITE-01"
    assert prod.unidad_medida == "UN"
    assert prod.peso_kg == Decimal("0.920")

    with pytest.raises(ValidacionInventarioError):
        Producto(
            sku="BAD",
            nombre="Peso negativo",
            categoria_id=uuid4(),
            peso_kg=Decimal("-1"),
        )


def test_stock_impide_valores_negativos_en_salida() -> None:
    stock = StockUbicacion(
        producto_id=uuid4(),
        ubicacion_id=uuid4(),
        cantidad_disponible=Decimal("15"),
    )
    stock.aplicar_entrada(Decimal("5"))
    assert stock.cantidad_disponible == Decimal("20.000")

    stock.aplicar_salida(Decimal("12"))
    assert stock.cantidad_disponible == Decimal("8.000")

    with pytest.raises(StockInsuficienteError):
        stock.aplicar_salida(Decimal("9"))


def test_lote_vencimientos_y_estrategia_fifo_fefo() -> None:
    hoy = date.today()
    lote_prox = Lote(
        producto_id=uuid4(),
        codigo_lote="l-001",
        fecha_ingreso=hoy - timedelta(days=5),
        fecha_vencimiento=hoy + timedelta(days=10),
    )
    assert lote_prox.esta_proximo_a_vencer(dias_umbral=30) is True
    assert lote_prox.esta_vencido() is False

    lote_vencido = Lote(
        producto_id=uuid4(),
        codigo_lote="l-002",
        fecha_ingreso=hoy - timedelta(days=30),
        fecha_vencimiento=hoy - timedelta(days=1),
        estado=EstadoLote.DISPONIBLE,
    )
    assert lote_vencido.esta_vencido() is True
    assert lote_vencido.es_operable_para_salida() is False

    with pytest.raises(ValidacionInventarioError):
        Lote(
            producto_id=uuid4(),
            codigo_lote="l-bad",
            fecha_ingreso=hoy,
            fecha_vencimiento=hoy - timedelta(days=2),
        )

    assert seleccionar_estrategia_lote(True) == EstrategiaSeleccionLote.FEFO
    assert seleccionar_estrategia_lote(False) == EstrategiaSeleccionLote.FIFO


def test_movimiento_valida_origen_y_destino() -> None:
    ubi = uuid4()
    with pytest.raises(ValidacionInventarioError):
        MovimientoInventario(
            producto_id=uuid4(),
            ubicacion_origen_id=ubi,
            ubicacion_destino_id=ubi,
            tipo=TipoMovimiento.TRASLADO,
            cantidad=Decimal("5"),
            usuario_id=uuid4(),
            motivo="Reubicacion",
        )
    with pytest.raises(ValidacionInventarioError):
        MovimientoInventario(
            producto_id=uuid4(),
            tipo=TipoMovimiento.ENTRADA,
            cantidad=Decimal("5"),
            usuario_id=uuid4(),
            motivo="Ingreso sin destino",
        )
