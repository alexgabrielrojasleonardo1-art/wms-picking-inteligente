from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.db.models import Sum
from rest_framework.test import APIClient

from infraestructura.persistencia.escenario_pruebas import CLAVE_QA_POR_DEFECTO, construir_escenario_qa
from infraestructura.persistencia.inventario_models import MovimientoInventarioORM
from infraestructura.persistencia.ordenes_models import DespachoORM, OrdenPedidoORM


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


@pytest.mark.django_db
def test_picking_completo_prepara_despacho_y_salida_es_confirmable_una_vez() -> None:
    escenario = construir_escenario_qa()
    admin = _login("qa_admin")
    supervisor = _login("qa_supervisor")
    operario = _login("qa_operario1")
    fecha = date.today()
    cliente = admin.post("/api/v1/ordenes/clientes/", {"codigo": "CLI-DESP", "nombre": "Cliente Despacho"}, format="json")
    assert cliente.status_code == 201
    orden = admin.post("/api/v1/ordenes/", {
        "numero": "PED-DESP-001",
        "cliente_id": cliente.json()["id"],
        "almacen_id": str(escenario.almacen_id),
        "fecha_solicitud": fecha.isoformat(),
        "fecha_requerida": (fecha + timedelta(days=1)).isoformat(),
        "prioridad": "NORMAL",
        "lineas": [{"producto_id": str(escenario.productos["ELE001"]), "cantidad": "2.000"}],
    }, format="json")
    assert orden.status_code == 201, orden.content
    tarea = admin.post("/api/v1/picking/tareas/", {
        "orden_id": orden.json()["id"], "operario_id": str(escenario.operario1_id),
    }, format="json")
    assert tarea.status_code == 201, tarea.content
    assert operario.post(f"/api/v1/picking/tareas/{tarea.json()['id']}/iniciar/").status_code == 200
    linea = tarea.json()["paradas"][0]["lineas"][0]
    confirmacion = operario.post(f"/api/v1/picking/lineas/{linea['id']}/confirmar/", {
        "cantidad_real": "2.000", "observacion": "",
    }, format="json")
    assert confirmacion.status_code == 200, confirmacion.content
    despacho = DespachoORM.objects.get(orden_id=orden.json()["id"])
    assert despacho.estado == DespachoORM.Estado.PREPARADO
    assert str(despacho.preparado_por_id) == str(escenario.operario1_id)
    assert MovimientoInventarioORM.objects.filter(
        referencia_documental=tarea.json()["id"], tipo=MovimientoInventarioORM.Tipo.SALIDA
    ).aggregate(total=Sum("cantidad"))["total"] == Decimal("2.000")
    listado = supervisor.get("/api/v1/ordenes/despachos/")
    assert listado.status_code == 200
    fila = next(x for x in listado.json() if x["id"] == str(despacho.id))
    assert fila["estado"] == "PREPARADO" and fila["movimientos_salida"] == 1
    assert operario.post(f"/api/v1/ordenes/despachos/{despacho.id}/confirmar/", {}, format="json").status_code == 403
    salida = supervisor.post(f"/api/v1/ordenes/despachos/{despacho.id}/confirmar/", {}, format="json")
    assert salida.status_code == 200, salida.content
    assert salida.json()["estado"] == "DESPACHADO"
    assert str(despacho.orden.estado) == OrdenPedidoORM.Estado.COMPLETADA
    assert supervisor.post(f"/api/v1/ordenes/despachos/{despacho.id}/confirmar/", {}, format="json").status_code == 400
    assert MovimientoInventarioORM.objects.filter(referencia_documental=tarea.json()["id"]).count() == 1
