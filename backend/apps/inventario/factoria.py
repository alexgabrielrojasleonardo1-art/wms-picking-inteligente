"""Fabrica de composicion de dependencias para el modulo de inventario."""

from __future__ import annotations

from apps.inventario.servicios import (
    CategoriaService,
    InventarioService,
    LoteService,
    MovimientoInventarioService,
    ProductoService,
)
from apps.usuarios.factoria import _PublicadorEventosResiliente
from infraestructura.eventos.bus_celery import PublicadorEventosCelery
from infraestructura.persistencia.almacenes_repositorios import RepositorioUbicacionesDjango
from infraestructura.persistencia.inventario_repositorios import (
    ConsultaInventarioPickingDjango,
    RepositorioCategoriasDjango,
    RepositorioLotesDjango,
    RepositorioMovimientosDjango,
    RepositorioProductosDjango,
    RepositorioStockDjango,
)
from infraestructura.persistencia.unidad_trabajo import UnidadTrabajoDjango
from infraestructura.persistencia.usuarios_repositorios import RegistradorAuditoriaDjango


def construir_categoria_service() -> CategoriaService:
    return CategoriaService(
        repo_categorias=RepositorioCategoriasDjango(),
        registrador_auditoria=RegistradorAuditoriaDjango(),
        unidad_trabajo=UnidadTrabajoDjango(),
    )


def construir_producto_service() -> ProductoService:
    return ProductoService(
        repo_productos=RepositorioProductosDjango(),
        repo_categorias=RepositorioCategoriasDjango(),
        repo_ubicaciones=RepositorioUbicacionesDjango(),
        repo_stock=RepositorioStockDjango(),
        registrador_auditoria=RegistradorAuditoriaDjango(),
        unidad_trabajo=UnidadTrabajoDjango(),
    )


def construir_lote_service() -> LoteService:
    return LoteService(
        repo_lotes=RepositorioLotesDjango(),
        repo_productos=RepositorioProductosDjango(),
        registrador_auditoria=RegistradorAuditoriaDjango(),
    )


def construir_inventario_service() -> InventarioService:
    return InventarioService(
        repo_stock=RepositorioStockDjango(),
        consulta_picking=ConsultaInventarioPickingDjango(),
    )


def construir_movimiento_service() -> MovimientoInventarioService:
    return MovimientoInventarioService(
        repo_movimientos=RepositorioMovimientosDjango(),
        repo_stock=RepositorioStockDjango(),
        repo_productos=RepositorioProductosDjango(),
        repo_lotes=RepositorioLotesDjango(),
        repo_ubicaciones=RepositorioUbicacionesDjango(),
        registrador_auditoria=RegistradorAuditoriaDjango(),
        unidad_trabajo=UnidadTrabajoDjango(),
        publicador_eventos=_PublicadorEventosResiliente(PublicadorEventosCelery()),
    )
