"""Fabrica de composicion de dependencias para el modulo de almacenes."""

from __future__ import annotations

from apps.almacenes.servicios import (
    AlmacenService,
    PasilloService,
    UbicacionService,
)
from apps.usuarios.factoria import _PublicadorEventosResiliente
from infraestructura.eventos.bus_celery import PublicadorEventosCelery
from infraestructura.persistencia.almacenes_repositorios import (
    RepositorioAlmacenesDjango,
    RepositorioPasillosDjango,
    RepositorioUbicacionesDjango,
)
from infraestructura.persistencia.inventario_repositorios import (
    VerificadorOperacionesConInventarioAdapter,
)
from infraestructura.persistencia.unidad_trabajo import UnidadTrabajoDjango
from infraestructura.persistencia.usuarios_repositorios import RegistradorAuditoriaDjango


def construir_almacen_service() -> AlmacenService:
    return AlmacenService(
        repo_almacenes=RepositorioAlmacenesDjango(),
        repo_ubicaciones=RepositorioUbicacionesDjango(),
        verificador_operaciones=VerificadorOperacionesConInventarioAdapter(),
        registrador_auditoria=RegistradorAuditoriaDjango(),
        unidad_trabajo=UnidadTrabajoDjango(),
        publicador_eventos=_PublicadorEventosResiliente(PublicadorEventosCelery()),
    )


def construir_pasillo_service() -> PasilloService:
    return PasilloService(
        repo_pasillos=RepositorioPasillosDjango(),
        repo_almacenes=RepositorioAlmacenesDjango(),
        verificador_operaciones=VerificadorOperacionesConInventarioAdapter(),
        registrador_auditoria=RegistradorAuditoriaDjango(),
        unidad_trabajo=UnidadTrabajoDjango(),
        publicador_eventos=_PublicadorEventosResiliente(PublicadorEventosCelery()),
    )


def construir_ubicacion_service() -> UbicacionService:
    return UbicacionService(
        repo_ubicaciones=RepositorioUbicacionesDjango(),
        repo_almacenes=RepositorioAlmacenesDjango(),
        repo_pasillos=RepositorioPasillosDjango(),
        verificador_operaciones=VerificadorOperacionesConInventarioAdapter(),
        registrador_auditoria=RegistradorAuditoriaDjango(),
        unidad_trabajo=UnidadTrabajoDjango(),
        publicador_eventos=_PublicadorEventosResiliente(PublicadorEventosCelery()),
    )
