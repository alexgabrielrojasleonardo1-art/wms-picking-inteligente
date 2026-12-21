"""Pruebas unitarias de primitivas compartidas de dominio."""

from uuid import uuid4

import pytest

from dominio.shared.entidades import EntidadBase
from dominio.shared.eventos import EventoDominio
from dominio.shared.excepciones import ConflictoEstadoError, ValidacionDominioError
from dominio.shared.value_objects import CodigoOperativo, Paginacion, ResultadoPaginado
from dominio.usuarios.entidades import RolUsuario
from infraestructura.eventos.bus_memoria import PublicadorEventosMemoria


def test_entidad_base_soft_delete_y_restauracion() -> None:
    usuario_id = uuid4()
    entidad = EntidadBase(creado_por_id=usuario_id)
    assert entidad.eliminado is False
    assert entidad.eliminado_en is None

    entidad.marcar_eliminado(usuario_id=usuario_id)
    assert entidad.eliminado is True
    assert entidad.eliminado_en is not None
    assert entidad.eliminado_por_id == usuario_id

    with pytest.raises(ConflictoEstadoError):
        entidad.marcar_eliminado(usuario_id=usuario_id)

    entidad.restaurar(usuario_id=usuario_id)
    assert entidad.eliminado is False
    assert entidad.eliminado_en is None
    assert entidad.eliminado_por_id is None


def test_entidad_base_acumula_y_extrae_eventos() -> None:
    entidad = EntidadBase()
    evento = EventoDominio(nombre="prueba.creada", agregado_id=entidad.id, datos={"ok": True})
    entidad.registrar_evento(evento)

    extraidos = entidad.extraer_eventos()
    assert extraidos == (evento,)
    assert entidad.extraer_eventos() == ()


def test_publicador_eventos_memoria_notifica_suscriptores() -> None:
    bus = PublicadorEventosMemoria()
    recibidos: list[str] = []

    bus.suscribir("orden.confirmada", lambda ev: recibidos.append(ev.nombre))
    bus.suscribir("*", lambda ev: recibidos.append(f"global:{ev.nombre}"))

    bus.publicar(EventoDominio(nombre="orden.confirmada"))
    assert recibidos == ["orden.confirmada", "global:orden.confirmada"]


def test_value_objects_validan_invariantes() -> None:
    pag = Paginacion(pagina=2, tamano_pagina=25)
    assert pag.desplazamiento == 25

    res = ResultadoPaginado(items=("A", "B"), total=45, pagina=2, tamano_pagina=25)
    assert res.total_paginas == 2

    codigo = CodigoOperativo("  alm-centro-01 ")
    assert codigo.valor == "ALM-CENTRO-01"

    with pytest.raises(ValidacionDominioError):
        Paginacion(pagina=0, tamano_pagina=20)

    with pytest.raises(ValidacionDominioError):
        CodigoOperativo("codigo invalido!")


def test_roles_principales_usuario() -> None:
    assert {rol.value for rol in RolUsuario} == {
        "ADMINISTRADOR",
        "SUPERVISOR",
        "OPERARIO",
    }
