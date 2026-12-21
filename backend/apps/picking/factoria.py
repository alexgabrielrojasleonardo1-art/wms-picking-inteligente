"""Composición de dependencias del módulo de picking."""

from apps.picking.servicios import ServicioPicking
from apps.usuarios.factoria import _publicador_seguro
from infraestructura.persistencia.picking_repositorios import RepositorioPickingDjango
from infraestructura.persistencia.unidad_trabajo import UnidadTrabajoDjango


def construir_picking_service() -> ServicioPicking:
    return ServicioPicking(
        repositorio=RepositorioPickingDjango(),
        unidad_trabajo=UnidadTrabajoDjango(),
        publicador_eventos=_publicador_seguro(),
    )
