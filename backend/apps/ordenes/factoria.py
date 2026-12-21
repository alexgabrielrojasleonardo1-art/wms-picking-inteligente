"""Composición de dependencias del módulo de órdenes."""

from apps.ordenes.servicios import ServicioOrdenes
from apps.usuarios.factoria import _publicador_seguro
from infraestructura.persistencia.ordenes_repositorios import RepositorioOrdenesDjango
from infraestructura.persistencia.unidad_trabajo import UnidadTrabajoDjango


def construir_ordenes_service() -> ServicioOrdenes:
    return ServicioOrdenes(
        repositorio=RepositorioOrdenesDjango(),
        unidad_trabajo=UnidadTrabajoDjango(),
        publicador_eventos=_publicador_seguro(),
    )
