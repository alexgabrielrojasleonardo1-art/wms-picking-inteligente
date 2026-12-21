"""Prueba integral de ciclo completo WMS: recepción -> inventario -> picking (individual, batch, zonal) -> consolidación -> despacho -> reportes."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.db.models import Sum
from rest_framework.test import APIClient

from infraestructura.persistencia.almacenes_models import AlmacenORM, UbicacionORM
from infraestructura.persistencia.escenario_pruebas import (
    CLAVE_QA_POR_DEFECTO,
    construir_escenario_qa,
)
from infraestructura.persistencia.inventario_models import (
    MovimientoInventarioORM,
    RecepcionMercanciaORM,
    StockUbicacionORM,
)
from infraestructura.persistencia.ordenes_models import DespachoORM, OrdenPedidoORM


def _login(username: str) -> APIClient:
    client = APIClient()
    resp = client.post(
        "/api/v1/auth/token/",
        {"identificador": username, "password": CLAVE_QA_POR_DEFECTO},
        format="json",
    )
    assert resp.status_code == 200, resp.content
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.json()['access']}")
    return client


@pytest.mark.django_db(transaction=True)
def test_comando_cargar_demo_wms_es_idempotente_y_no_altera_cuentas_ni_alm001() -> None:
    escenario = construir_escenario_qa()
    call_command("cargar_demo_wms")
    mov_primera = MovimientoInventarioORM.objects.count()
    ord_primera = OrdenPedidoORM.objects.count()
    rec_primera = RecepcionMercanciaORM.objects.count()

    # Segunda ejecución no debe duplicar ni romper nada
    call_command("cargar_demo_wms")
    assert MovimientoInventarioORM.objects.count() == mov_primera
    assert OrdenPedidoORM.objects.count() == ord_primera
    assert RecepcionMercanciaORM.objects.count() == rec_primera

    alm = AlmacenORM.objects.get(codigo="ALM001")
    assert alm.id == escenario.almacen_id
    assert UbicacionORM.objects.filter(almacen=alm, eliminado=False).count() == 60
    assert RecepcionMercanciaORM.objects.filter(referencia_documental="GR-DEMO-2026", estado="BORRADOR").exists()
    assert OrdenPedidoORM.objects.filter(numero="PED-DEMO-001", estado="PENDIENTE").exists()


@pytest.mark.django_db(transaction=True)
def test_ciclo_operativo_completo_recepcion_picking_consolidacion_despacho_y_roles() -> None:
    escenario = construir_escenario_qa()
    call_command("cargar_demo_wms")

    admin = _login("qa_admin")
    supervisor = _login("qa_supervisor")
    op1 = _login("qa_operario1")
    op2 = _login("qa_operario2")

    # 1. Supervisor puede consultar recepciones/órdenes/mapa, pero no crear recepciones ni zonas
    assert supervisor.get("/api/v1/inventario/recepciones/").status_code == 200
    assert supervisor.get(f"/api/v1/inventario/mapa-ubicaciones/?almacen={escenario.almacen_id}").status_code == 200
    assert supervisor.post(
        "/api/v1/inventario/recepciones/",
        {"proveedor": "X", "lineas": []},
        format="json",
    ).status_code == 403
    assert supervisor.post(
        f"/api/v1/almacenes/{escenario.almacen_id}/zonas/",
        {"codigo": "Z-NO", "nombre": "No permitido"},
        format="json",
    ).status_code == 403

    # 2. Administrador confirma la recepción demo en borrador y verifica incremento real en stock
    recepciones = admin.get("/api/v1/inventario/recepciones/?estado=BORRADOR").json()
    assert len(recepciones) == 1
    rec_id = recepciones[0]["id"]
    her001_antes = StockUbicacionORM.objects.filter(
        ubicacion__almacen_id=escenario.almacen_id, producto_id=escenario.productos["HER001"]
    ).aggregate(total=Sum("cantidad_disponible"))["total"] or Decimal("0")
    conf_rec = admin.post(f"/api/v1/inventario/recepciones/{rec_id}/confirmar/")
    assert conf_rec.status_code == 200 and conf_rec.json()["estado"] == "CONFIRMADA"
    her001_despues = StockUbicacionORM.objects.filter(
        ubicacion__almacen_id=escenario.almacen_id, producto_id=escenario.productos["HER001"]
    ).aggregate(total=Sum("cantidad_disponible"))["total"] or Decimal("0")
    assert her001_despues - her001_antes == Decimal("10.000")

    # Verificar que el mapa refleja zonas y estado real de stock
    ubic_ele = UbicacionORM.objects.get(codigo_ubicacion="ALM001-P01-E01-N01")
    assert admin.get(f"/api/v1/ubicaciones/{ubic_ele.id}/").json()["zona_codigo"] == "Z-NORTE"

    # 3. Picking Individual completo (Supervisor planifica, Operario 1 ejecuta, Supervisor despacha)
    cliente_id = admin.get("/api/v1/ordenes/clientes/").json()[0]["id"]
    orden_ind = supervisor.post(
        "/api/v1/ordenes/",
        {
            "numero": "PED-CICLO-IND",
            "cliente_id": cliente_id,
            "almacen_id": str(escenario.almacen_id),
            "fecha_solicitud": date.today().isoformat(),
            "fecha_requerida": (date.today() + timedelta(days=1)).isoformat(),
            "prioridad": "ALTA",
            "lineas": [{"producto_id": str(escenario.productos["HER001"]), "cantidad": "2.000"}],
        },
        format="json",
    )
    assert orden_ind.status_code == 201
    t_ind = supervisor.post(
        "/api/v1/picking/tareas/",
        {"orden_id": orden_ind.json()["id"], "operario_id": str(escenario.operario1_id)},
        format="json",
    )
    assert t_ind.status_code == 201
    t_ind_id = t_ind.json()["id"]
    assert op1.post(f"/api/v1/picking/tareas/{t_ind_id}/iniciar/").status_code == 200
    linea_ind = t_ind.json()["paradas"][0]["lineas"][0]
    assert op1.post(
        f"/api/v1/picking/lineas/{linea_ind['id']}/confirmar/",
        {"cantidad_real": "2.000", "observacion": ""},
        format="json",
    ).status_code == 200
    desp_ind = DespachoORM.objects.get(orden_id=orden_ind.json()["id"])
    assert supervisor.post(f"/api/v1/ordenes/despachos/{desp_ind.id}/confirmar/").json()["estado"] == "DESPACHADO"

    # 4. Batch Picking (2 órdenes compatibles en una ruta) + Confirmación + Despacho de ambas
    lote_ids = []
    for num in ("PED-CICLO-B1", "PED-CICLO-B2"):
        r_ord = supervisor.post(
            "/api/v1/ordenes/",
            {
                "numero": num,
                "cliente_id": cliente_id,
                "almacen_id": str(escenario.almacen_id),
                "fecha_solicitud": date.today().isoformat(),
                "fecha_requerida": (date.today() + timedelta(days=1)).isoformat(),
                "prioridad": "NORMAL",
                "lineas": [{"producto_id": str(escenario.productos["HER001"]), "cantidad": "1.000"}],
            },
            format="json",
        )
        assert r_ord.status_code == 201
        lote_ids.append(r_ord.json()["id"])
    t_batch = supervisor.post(
        "/api/v1/picking/lotes/",
        {"orden_ids": lote_ids, "operario_id": str(escenario.operario1_id)},
        format="json",
    )
    assert t_batch.status_code == 201, t_batch.content
    assert op1.post(f"/api/v1/picking/tareas/{t_batch.json()['id']}/iniciar/").status_code == 200
    for parada in t_batch.json()["paradas"]:
        for linea in parada["lineas"]:
            assert op1.post(
                f"/api/v1/picking/lineas/{linea['id']}/confirmar/",
                {"cantidad_real": linea["cantidad_asignada"], "observacion": ""},
                format="json",
            ).status_code == 200
    for oid in lote_ids:
        desp_b = DespachoORM.objects.get(orden_id=oid)
        assert supervisor.post(f"/api/v1/ordenes/despachos/{desp_b.id}/confirmar/").json()["estado"] == "DESPACHADO"

    # 5. Zone Picking sobre PED-DEMO-001 (ELE001 en Z-NORTE y EMB001 en Z-SUR) -> Consolidación -> Despacho
    zonas = {z["codigo"]: z["id"] for z in admin.get(f"/api/v1/almacenes/{escenario.almacen_id}/zonas/").json()}
    ped_demo_1 = next(x for x in supervisor.get("/api/v1/ordenes/?q=PED-DEMO-001").json()["resultados"] if x["numero"] == "PED-DEMO-001")
    plan_zonal = supervisor.post(
        "/api/v1/picking/lotes/zonas/",
        {
            "orden_ids": [ped_demo_1["id"]],
            "asignaciones": [
                {"zona_id": zonas["Z-NORTE"], "operario_id": str(escenario.operario1_id)},
                {"zona_id": zonas["Z-SUR"], "operario_id": str(escenario.operario2_id)},
            ],
        },
        format="json",
    )
    assert plan_zonal.status_code == 201, plan_zonal.content
    tareas_z = plan_zonal.json()["tareas"]
    assert len(tareas_z) == 2

    # Operario 1 completa su zona y Operario 2 completa la suya de forma independiente
    for cliente_op, op_uuid in ((op1, str(escenario.operario1_id)), (op2, str(escenario.operario2_id))):
        tarea_op = next(t for t in tareas_z if t["operario_id"] == op_uuid)
        assert cliente_op.post(f"/api/v1/picking/tareas/{tarea_op['id']}/iniciar/").status_code == 200
        for parada in tarea_op["paradas"]:
            for linea in parada["lineas"]:
                assert cliente_op.post(
                    f"/api/v1/picking/lineas/{linea['id']}/confirmar/",
                    {"cantidad_real": linea["cantidad_asignada"], "observacion": ""},
                    format="json",
                ).status_code == 200

    consolidacion = supervisor.get("/api/v1/picking/consolidacion/").json()["resultados"]
    registro = next(x for x in consolidacion if x["orden_id"] == ped_demo_1["id"])
    assert registro["listo_para_despacho"] is True
    assert registro["despacho_estado"] == "PREPARADO"

    desp_zonal = DespachoORM.objects.get(orden_id=ped_demo_1["id"])
    conf_desp_zonal = supervisor.post(f"/api/v1/ordenes/despachos/{desp_zonal.id}/confirmar/")
    assert conf_desp_zonal.status_code == 200 and conf_desp_zonal.json()["estado"] == "DESPACHADO"

    # 5. Dashboard, Reportes e Indicadores reales + aislamiento del Operario
    assert supervisor.get("/api/v1/dashboard/resumen/").status_code == 200
    assert op1.get("/api/v1/reportes/tareas/").status_code == 403
    assert op1.get("/api/v1/indicadores/productividad/?dias=30").status_code == 200
    assert supervisor.get("/api/v1/reportes/tareas/?estado=COMPLETADA").status_code == 200
    assert supervisor.get("/api/v1/reportes/movimientos/?tipo=SALIDA").status_code == 200
