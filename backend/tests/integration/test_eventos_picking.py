"""Reentregas, rollback y concurrencia del inbox de eventos picking."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from django.db import close_old_connections

from infraestructura.eventos.manejadores_picking import (
    EventoPickingInvalido,
    procesar_evento_picking,
)
from infraestructura.persistencia.models import EventoPickingProcesadoORM
from infraestructura.persistencia.picking_models import TareaPickingORM
from infraestructura.mensajeria.tareas_sistema import procesar_evento_dominio


@pytest.mark.django_db(transaction=True)
def test_evento_producto_agotado_concurrente_se_registra_una_vez() -> None:
    evento_id = str(uuid4())
    carga = {
        "evento_id": evento_id,
        "nombre": "ProductoAgotado",
        "agregado_id": str(uuid4()),
        "datos": {"producto_id": str(uuid4()), "almacen_id": str(uuid4())},
    }
    barrera = Barrier(2)

    def consumir() -> dict:
        close_old_connections()
        try:
            barrera.wait(timeout=10)
            return procesar_evento_picking(carga)
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as ejecutor:
        resultados = list(ejecutor.map(lambda _: consumir(), range(2)))

    assert sorted(item["duplicado"] for item in resultados) == [False, True]
    assert EventoPickingProcesadoORM.objects.filter(evento_id=evento_id).count() == 1
    assert all(item["agotado_al_procesar"] is True for item in resultados)
    with pytest.raises(EventoPickingInvalido):
        procesar_evento_picking({**carga, "datos": {**carga["datos"], "almacen_id": str(uuid4())}})


@pytest.mark.django_db(transaction=True)
def test_evento_invalido_o_con_estado_incompleto_no_deja_recibo() -> None:
    evento_id = str(uuid4())
    with pytest.raises(EventoPickingInvalido):
        procesar_evento_picking(
            {"evento_id": evento_id, "nombre": "EventoDesconocido", "datos": {}}
        )
    assert not EventoPickingProcesadoORM.objects.filter(evento_id=evento_id).exists()

    carga = {
        "evento_id": evento_id,
        "nombre": "TareaCompletada",
        "agregado_id": str(uuid4()),
        "datos": {},
    }
    with pytest.raises(TareaPickingORM.DoesNotExist):
        procesar_evento_picking(carga)
    assert not EventoPickingProcesadoORM.objects.filter(evento_id=evento_id).exists()


def test_tarea_celery_envia_eventos_picking_al_manejador_y_configura_reintentos(monkeypatch) -> None:
    esperado = {"evento_id": str(uuid4()), "duplicado": False, "ok": True}
    recibido: list[dict] = []

    def falso_manejador(carga: dict) -> dict:
        recibido.append(carga)
        return esperado

    monkeypatch.setattr(
        "infraestructura.mensajeria.tareas_sistema.procesar_evento_picking", falso_manejador
    )
    carga = {"evento_id": esperado["evento_id"], "nombre": "TareaCompletada", "datos": {}}
    assert procesar_evento_dominio.run(carga) == esperado
    assert recibido == [carga]
    assert procesar_evento_dominio.max_retries == 5
    assert procesar_evento_dominio.retry_backoff is True
    assert procesar_evento_dominio.acks_late is True
