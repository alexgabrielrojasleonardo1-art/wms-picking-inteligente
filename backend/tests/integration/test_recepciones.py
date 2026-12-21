from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.db import close_old_connections, connections
from rest_framework.test import APIClient

from infraestructura.persistencia.escenario_pruebas import CLAVE_QA_POR_DEFECTO, construir_escenario_qa
from infraestructura.persistencia.inventario_models import (
    LoteORM,
    MovimientoInventarioORM,
    RecepcionMercanciaORM,
    StockUbicacionORM,
)
from infraestructura.persistencia.usuarios_models import UsuarioORM


def _login(username: str) -> APIClient:
    client = APIClient()
    response = client.post(
        "/api/v1/auth/token/",
        {"identificador": username, "password": CLAVE_QA_POR_DEFECTO},
        format="json",
    )
    assert response.status_code == 200
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.json()['access']}")
    return client


@pytest.mark.django_db(transaction=True)
def test_recepcion_diferencia_lote_trazabilidad_y_entrada_atomica() -> None:
    escenario = construir_escenario_qa()
    admin = _login("qa_admin")
    ubicacion_id = escenario.ubicaciones["ALM001-P04-E05-N03"]
    producto_id = escenario.productos["ELE001"]
    lote_existente = LoteORM.objects.create(
        producto_id=producto_id,
        codigo_lote="QA-REC-EXIST",
        fecha_ingreso=date.today() - timedelta(days=10),
        fecha_vencimiento=date.today() + timedelta(days=120),
    )
    stock_antes = StockUbicacionORM.objects.filter(producto_id=producto_id, ubicacion_id=ubicacion_id).first()
    cantidad_antes = stock_antes.cantidad_disponible if stock_antes else Decimal("0")
    response = admin.post(
        "/api/v1/inventario/recepciones/",
        {
            "proveedor": "Proveedor QA",
            "referencia_documental": "GUIA-QA-RECEPCION-01",
            "lineas": [{
                "producto_id": str(producto_id),
                "ubicacion_destino_id": str(ubicacion_id),
                "codigo_lote_nuevo": "QA-REC-LOT-01",
                "vencimiento_lote_nuevo": (date.today() + timedelta(days=180)).isoformat(),
                "cantidad_esperada": "10.000",
                "cantidad_recibida": "8.000",
            }, {
                "producto_id": str(producto_id),
                "ubicacion_destino_id": str(ubicacion_id),
                "lote_id": str(lote_existente.id),
                "cantidad_esperada": "5.000",
                "cantidad_recibida": "4.000",
            }],
        },
        format="json",
    )
    assert response.status_code == 201, response.content
    recepcion = response.json()
    assert recepcion["lineas"][0]["diferencia"] == "-2.000"
    confirmada = admin.post(f"/api/v1/inventario/recepciones/{recepcion['id']}/confirmar/", {}, format="json")
    assert confirmada.status_code == 200, confirmada.content
    assert confirmada.json()["estado"] == "CONFIRMADA"
    assert confirmada.json()["creado_por_id"] == confirmada.json()["confirmada_por_id"]
    lote = LoteORM.objects.get(producto_id=producto_id, codigo_lote="QA-REC-LOT-01")
    assert lote.fecha_ingreso == date.today()
    assert lote.fecha_vencimiento == date.today() + timedelta(days=180)
    stock_despues = StockUbicacionORM.objects.get(producto_id=producto_id, ubicacion_id=ubicacion_id, lote=lote)
    assert stock_despues.cantidad_disponible == Decimal("8.000")
    assert StockUbicacionORM.objects.get(producto_id=producto_id, ubicacion_id=ubicacion_id, lote=lote_existente).cantidad_disponible == Decimal("4.000")
    movimientos = MovimientoInventarioORM.objects.filter(referencia_documental=recepcion["codigo"])
    assert movimientos.count() == 2
    assert all(m.tipo == MovimientoInventarioORM.Tipo.ENTRADA for m in movimientos)
    assert all(str(m.usuario_id) == confirmada.json()["confirmada_por_id"] for m in movimientos)
    assert admin.post(f"/api/v1/inventario/recepciones/{recepcion['id']}/confirmar/", {}, format="json").status_code == 400


@pytest.mark.django_db(transaction=True)
def test_confirmacion_concurrente_crea_una_sola_entrada_y_operario_sin_permiso() -> None:
    escenario = construir_escenario_qa()
    admin = _login("qa_admin")
    operario = _login("qa_operario1")
    crear = admin.post(
        "/api/v1/inventario/recepciones/",
        {"lineas": [{
            "producto_id": str(escenario.productos["ELE001"]),
            "ubicacion_destino_id": str(escenario.ubicaciones["ALM001-P04-E04-N03"]),
            "cantidad_esperada": "5.000",
            "cantidad_recibida": "5.000",
        }]},
        format="json",
    )
    assert crear.status_code == 201, crear.content
    rid = crear.json()["id"]
    assert operario.post(f"/api/v1/inventario/recepciones/{rid}/confirmar/", {}, format="json").status_code == 403
    access = admin._credentials["HTTP_AUTHORIZATION"]

    def confirmar() -> int:
        close_old_connections()
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=access)
        result = client.post(f"/api/v1/inventario/recepciones/{rid}/confirmar/", {}, format="json")
        connections.close_all()
        return result.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        estados = list(pool.map(lambda _: confirmar(), range(2)))
    connections.close_all()
    assert sorted(estados) == [200, 400]
    assert RecepcionMercanciaORM.objects.get(pk=rid).estado == RecepcionMercanciaORM.Estado.CONFIRMADA
    assert MovimientoInventarioORM.objects.filter(referencia_documental=crear.json()["codigo"]).count() == 1
