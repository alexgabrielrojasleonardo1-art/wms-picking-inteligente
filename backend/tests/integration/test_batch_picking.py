from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.db.models import Sum
from rest_framework.test import APIClient

from infraestructura.persistencia.escenario_pruebas import CLAVE_QA_POR_DEFECTO, construir_escenario_qa
from infraestructura.persistencia.inventario_models import StockUbicacionORM
from infraestructura.persistencia.ordenes_models import DespachoORM
from infraestructura.persistencia.almacenes_models import UbicacionORM, ZonaOperativaORM
from infraestructura.persistencia.picking_models import LineaTareaPickingORM, OrdenTareaPickingORM


def _login(username: str) -> APIClient:
    client = APIClient()
    response = client.post("/api/v1/auth/token/", {
        "identificador": username, "password": CLAVE_QA_POR_DEFECTO,
    }, format="json")
    assert response.status_code == 200
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.json()['access']}")
    return client


@pytest.mark.django_db
def test_batch_compartido_reserva_una_ruta_y_conserva_trazabilidad_por_orden() -> None:
    escenario = construir_escenario_qa()
    admin = _login("qa_admin")
    operario = _login("qa_operario1")
    fecha = date.today()
    cliente = admin.post("/api/v1/ordenes/clientes/", {"codigo": "CLI-BATCH", "nombre": "Cliente Batch"}, format="json")
    assert cliente.status_code == 201
    orden_ids = []
    for numero in ("PED-BATCH-01", "PED-BATCH-02"):
        response = admin.post("/api/v1/ordenes/", {
            "numero": numero,
            "cliente_id": cliente.json()["id"],
            "almacen_id": str(escenario.almacen_id),
            "fecha_solicitud": fecha.isoformat(),
            "fecha_requerida": (fecha + timedelta(days=2)).isoformat(),
            "prioridad": "NORMAL",
            "lineas": [{"producto_id": str(escenario.productos["ELE001"]), "cantidad": "2.000"}],
        }, format="json")
        assert response.status_code == 201, response.content
        orden_ids.append(response.json()["id"])
    disponible_antes = StockUbicacionORM.objects.filter(
        ubicacion__almacen_id=escenario.almacen_id, producto_id=escenario.productos["ELE001"]
    ).aggregate(total=Sum("cantidad_disponible"))["total"]
    reservado_antes = StockUbicacionORM.objects.filter(
        ubicacion__almacen_id=escenario.almacen_id, producto_id=escenario.productos["ELE001"]
    ).aggregate(total=Sum("cantidad_reservada"))["total"]
    lote = admin.post("/api/v1/picking/lotes/", {
        "orden_ids": orden_ids, "operario_id": str(escenario.operario1_id),
    }, format="json")
    assert lote.status_code == 201, lote.content
    tarea = lote.json()
    assert {x["id"] for x in tarea["ordenes"]} == set(orden_ids)
    assert tarea["algoritmo_ruta"].startswith("lote_")
    assert len({p["ubicacion_id"] for p in tarea["paradas"]}) == len(tarea["paradas"])
    assert {linea["orden_id"] for parada in tarea["paradas"] for linea in parada["lineas"]} == set(orden_ids)
    assert OrdenTareaPickingORM.objects.filter(tarea_id=tarea["id"]).count() == 2
    disponible_despues = StockUbicacionORM.objects.filter(
        ubicacion__almacen_id=escenario.almacen_id, producto_id=escenario.productos["ELE001"]
    ).aggregate(total=Sum("cantidad_disponible"))["total"]
    reservado_despues = StockUbicacionORM.objects.filter(
        ubicacion__almacen_id=escenario.almacen_id, producto_id=escenario.productos["ELE001"]
    ).aggregate(total=Sum("cantidad_reservada"))["total"]
    assert disponible_antes - disponible_despues == Decimal("4.000")
    assert reservado_despues - reservado_antes == Decimal("4.000")
    duplicada = admin.post("/api/v1/picking/lotes/", {
        "orden_ids": orden_ids, "operario_id": str(escenario.operario2_id),
    }, format="json")
    assert duplicada.status_code == 409
    assert operario.post("/api/v1/picking/lotes/", {
        "orden_ids": orden_ids, "operario_id": str(escenario.operario2_id),
    }, format="json").status_code == 403

    assert operario.post(f"/api/v1/picking/tareas/{tarea['id']}/iniciar/").status_code == 200
    for parada in tarea["paradas"]:
        for linea in parada["lineas"]:
            response = operario.post(f"/api/v1/picking/lineas/{linea['id']}/confirmar/", {
                "cantidad_real": linea["cantidad_asignada"], "observacion": "",
            }, format="json")
            assert response.status_code == 200, response.content
    tareas = LineaTareaPickingORM.objects.filter(parada__tarea_id=tarea["id"], confirmada=True)
    assert tareas.count() == sum(len(p["lineas"]) for p in tarea["paradas"])
    despachos = DespachoORM.objects.filter(orden_id__in=orden_ids)
    assert despachos.count() == 2
    assert all(d.estado == DespachoORM.Estado.PREPARADO for d in despachos)
    listado_despachos = admin.get("/api/v1/ordenes/despachos/")
    assert listado_despachos.status_code == 200
    por_orden = {item["orden_id"]: item for item in listado_despachos.json()}
    for oid in orden_ids:
        assert por_orden[oid]["movimientos_salida"] >= 1
        assert Decimal(por_orden[oid]["unidades_despachadas"]) == Decimal("2.000")
        confirmado = admin.post(f"/api/v1/ordenes/despachos/{por_orden[oid]['id']}/confirmar/")
        assert confirmado.status_code == 200, confirmado.content
        assert confirmado.json()["estado"] == "DESPACHADO"


@pytest.mark.django_db(transaction=True)
def test_batch_zonal_divide_tareas_conserva_ordenes_permite_discrepancia_y_cancela_reservas() -> None:
    escenario = construir_escenario_qa()
    admin, operario1, operario2 = _login("qa_admin"), _login("qa_operario1"), _login("qa_operario2")
    almacen = str(escenario.almacen_id)
    zonas = []
    for codigo in ("Z-A", "Z-B"):
        response = admin.post(f"/api/v1/almacenes/{almacen}/zonas/", {"codigo": codigo, "nombre": f"Zona {codigo}"}, format="json")
        assert response.status_code == 201, response.content
        zonas.append(response.json())
    ubicaciones = list(UbicacionORM.objects.filter(codigo_ubicacion__in=("ALM001-P01-E01-N01", "ALM001-P01-E02-N01")).order_by("codigo_ubicacion"))
    assert len(ubicaciones) == 2
    for ubicacion, zona in zip(ubicaciones, zonas):
        response = admin.patch(f"/api/v1/almacenes/ubicaciones/{ubicacion.id}/zona/", {"zona_id": zona["id"]}, format="json")
        assert response.status_code == 200, response.content
    stock_a = StockUbicacionORM.objects.get(ubicacion=ubicaciones[0], producto_id=escenario.productos["ELE001"])
    stock_a.cantidad_disponible = Decimal("2.000")
    stock_a.save(update_fields=["cantidad_disponible"])

    cliente = admin.post("/api/v1/ordenes/clientes/", {"codigo": "CLI-ZONAL", "nombre": "Cliente Zonal"}, format="json")
    orden_ids = []
    for numero in ("PED-ZONAL-01", "PED-ZONAL-02"):
        creada = admin.post("/api/v1/ordenes/", {"numero": numero, "cliente_id": cliente.json()["id"],
            "almacen_id": almacen, "fecha_solicitud": date.today().isoformat(),
            "fecha_requerida": (date.today() + timedelta(days=2)).isoformat(), "prioridad": "NORMAL",
            "lineas": [{"producto_id": str(escenario.productos["ELE001"]), "cantidad": "2.000"}]}, format="json")
        assert creada.status_code == 201, creada.content
        orden_ids.append(creada.json()["id"])

    plan = admin.post("/api/v1/picking/lotes/zonas/", {"orden_ids": orden_ids, "asignaciones": [
        {"zona_id": zonas[0]["id"], "operario_id": str(escenario.operario1_id)},
        {"zona_id": zonas[1]["id"], "operario_id": str(escenario.operario2_id)},
    ]}, format="json")
    assert plan.status_code == 201, plan.content
    tareas = plan.json()["tareas"]
    assert len(tareas) == 2
    assert {t["zona_id"] for t in tareas} == {z["id"] for z in zonas}
    assert {t["operario_id"] for t in tareas} == {str(escenario.operario1_id), str(escenario.operario2_id)}
    orden_por_tarea = {t["id"]: {linea["orden_id"] for parada in t["paradas"] for linea in parada["lineas"]} for t in tareas}
    assert all(len(ordenes) == 1 for ordenes in orden_por_tarea.values())
    assert set.union(*orden_por_tarea.values()) == set(orden_ids)
    assert sum(len({linea["id"] for parada in t["paradas"] for linea in parada["lineas"]}) for t in tareas) == 2

    tarea1 = next(t for t in tareas if t["operario_id"] == str(escenario.operario1_id))
    tarea2 = next(t for t in tareas if t["operario_id"] == str(escenario.operario2_id))
    assert len(operario1.get("/api/v1/picking/tareas/").json()["resultados"]) == 1
    assert operario1.post(f"/api/v1/picking/tareas/{tarea2['id']}/iniciar/").status_code == 403
    assert operario1.post(f"/api/v1/picking/tareas/{tarea1['id']}/iniciar/").status_code == 200
    linea1 = tarea1["paradas"][0]["lineas"][0]
    assert operario1.post(f"/api/v1/picking/lineas/{linea1['id']}/confirmar/", {"cantidad_real": "2.000", "observacion": ""}, format="json").status_code == 200
    assert DespachoORM.objects.filter(orden_id=next(iter(orden_por_tarea[tarea1["id"]]))).count() == 1

    actual2 = operario2.get("/api/v1/picking/mi-tarea/").json()["tarea"]
    assert actual2["id"] == tarea2["id"] and actual2["zona_codigo"] == "Z-B"
    assert operario2.post(f"/api/v1/picking/tareas/{tarea2['id']}/iniciar/").status_code == 200
    linea2 = tarea2["paradas"][0]["lineas"][0]
    discrepancia = operario2.post(f"/api/v1/picking/lineas/{linea2['id']}/confirmar/", {"cantidad_real": "1.000", "observacion": "Falta una unidad"}, format="json")
    assert discrepancia.status_code == 200, discrepancia.content
    assert DespachoORM.objects.filter(orden_id=next(iter(orden_por_tarea[tarea2["id"]]))).count() == 0
    assert StockUbicacionORM.objects.get(ubicacion=ubicaciones[1], producto_id=escenario.productos["ELE001"]).cantidad_disponible >= Decimal("1.000")


@pytest.mark.django_db(transaction=True)
def test_cancelar_tarea_zonal_libera_solo_su_reserva_y_permite_replanificar() -> None:
    escenario = construir_escenario_qa()
    admin = _login("qa_admin")
    almacen = str(escenario.almacen_id)
    zona = admin.post(f"/api/v1/almacenes/{almacen}/zonas/", {"codigo": "Z-CANCEL", "nombre": "Zona cancelación"}, format="json").json()
    ubicacion = UbicacionORM.objects.get(codigo_ubicacion="ALM001-P01-E01-N01")
    admin.patch(f"/api/v1/almacenes/ubicaciones/{ubicacion.id}/zona/", {"zona_id": zona["id"]}, format="json")
    cliente = admin.post("/api/v1/ordenes/clientes/", {"codigo": "CLI-CANCEL", "nombre": "Cliente Cancelación"}, format="json")
    orden_ids = []
    for numero in ("PED-CANCEL-01", "PED-CANCEL-02"):
        creada = admin.post("/api/v1/ordenes/", {"numero": numero, "cliente_id": cliente.json()["id"], "almacen_id": almacen,
            "fecha_solicitud": date.today().isoformat(), "fecha_requerida": (date.today() + timedelta(days=1)).isoformat(),
            "lineas": [{"producto_id": str(escenario.productos["ELE001"]), "cantidad": "1.000"}]}, format="json")
        assert creada.status_code == 201, creada.content
        orden_ids.append(creada.json()["id"])
    plan = admin.post("/api/v1/picking/lotes/zonas/", {"orden_ids": orden_ids,
        "asignaciones": [{"zona_id": zona["id"], "operario_id": str(escenario.operario1_id)}]}, format="json")
    assert plan.status_code == 201, plan.content
    tarea = plan.json()["tareas"][0]
    assert sum((s.cantidad_reservada for s in StockUbicacionORM.objects.filter(producto_id=escenario.productos["ELE001"])), Decimal("0")) >= Decimal("2.000")
    cancelada = admin.post(f"/api/v1/picking/tareas/{tarea['id']}/cancelar/")
    assert cancelada.status_code == 200 and cancelada.json()["estado"] == "CANCELADA"
    assert sum((s.cantidad_reservada for s in StockUbicacionORM.objects.filter(producto_id=escenario.productos["ELE001"])), Decimal("0")) == Decimal("0.000")
    replan = admin.post("/api/v1/picking/lotes/zonas/", {"orden_ids": orden_ids,
        "asignaciones": [{"zona_id": zona["id"], "operario_id": str(escenario.operario2_id)}]}, format="json")
    assert replan.status_code == 201, replan.content


@pytest.mark.django_db(transaction=True)
def test_zone_picking_una_orden_multizona_consolidacion_y_despacho() -> None:
    escenario = construir_escenario_qa()
    admin, operario1, operario2 = _login("qa_admin"), _login("qa_operario1"), _login("qa_operario2")
    almacen = str(escenario.almacen_id)

    zona_a = admin.post(f"/api/v1/almacenes/{almacen}/zonas/", {"codigo": "Z-A", "nombre": "Zona Teclados"}, format="json")
    assert zona_a.status_code == 201
    assert admin.post(f"/api/v1/almacenes/{almacen}/zonas/", {"codigo": "Z-A", "nombre": "Duplicada"}, format="json").status_code == 409
    zona_b = admin.post(f"/api/v1/almacenes/{almacen}/zonas/", {"codigo": "Z-B", "nombre": "Zona Herramientas"}, format="json")
    assert zona_b.status_code == 201

    ubi_a = UbicacionORM.objects.get(codigo_ubicacion="ALM001-P01-E01-N01")
    ubi_b = UbicacionORM.objects.get(codigo_ubicacion="ALM001-P01-E03-N01")
    assert admin.patch(f"/api/v1/almacenes/ubicaciones/{ubi_a.id}/zona/", {"zona_id": zona_a.json()["id"]}, format="json").status_code == 200
    assert admin.patch(f"/api/v1/almacenes/ubicaciones/{ubi_b.id}/zona/", {"zona_id": zona_b.json()["id"]}, format="json").status_code == 200
    detalle_ubi = admin.get(f"/api/v1/ubicaciones/{ubi_a.id}/")
    assert detalle_ubi.status_code == 200 and detalle_ubi.json()["zona_codigo"] == "Z-A"

    cliente = admin.post("/api/v1/ordenes/clientes/", {"codigo": "CLI-1ORD-Z", "nombre": "Cliente Unico Zonal"}, format="json")
    orden = admin.post("/api/v1/ordenes/", {
        "numero": "PED-1ORD-ZONA",
        "cliente_id": cliente.json()["id"],
        "almacen_id": almacen,
        "fecha_solicitud": date.today().isoformat(),
        "fecha_requerida": (date.today() + timedelta(days=2)).isoformat(),
        "lineas": [
            {"producto_id": str(escenario.productos["ELE001"]), "cantidad": "2.000"},
            {"producto_id": str(escenario.productos["HER002"]), "cantidad": "3.000"},
        ],
    }, format="json")
    assert orden.status_code == 201, orden.content
    orden_id = orden.json()["id"]

    plan = admin.post("/api/v1/picking/lotes/zonas/", {
        "orden_ids": [orden_id],
        "asignaciones": [
            {"zona_id": zona_a.json()["id"], "operario_id": str(escenario.operario1_id)},
            {"zona_id": zona_b.json()["id"], "operario_id": str(escenario.operario2_id)},
        ],
    }, format="json")
    assert plan.status_code == 201, plan.content
    tareas = plan.json()["tareas"]
    assert len(tareas) == 2

    consol_0 = admin.get("/api/v1/picking/consolidacion/")
    assert consol_0.status_code == 200
    reg_0 = next(x for x in consol_0.json()["resultados"] if x["orden_id"] == orden_id)
    assert reg_0["tareas_totales"] == 2 and reg_0["tareas_completadas"] == 0 and reg_0["listo_para_despacho"] is False

    t_a = next(t for t in tareas if t["zona_codigo"] == "Z-A")
    t_b = next(t for t in tareas if t["zona_codigo"] == "Z-B")
    assert operario1.post(f"/api/v1/picking/tareas/{t_a['id']}/iniciar/").status_code == 200
    linea_a = t_a["paradas"][0]["lineas"][0]
    assert operario1.post(f"/api/v1/picking/lineas/{linea_a['id']}/confirmar/", {"cantidad_real": "2.000", "observacion": ""}, format="json").status_code == 200
    assert admin.get(f"/api/v1/ordenes/{orden_id}/").json()["estado"] == "EN_PREPARACION"
    assert DespachoORM.objects.filter(orden_id=orden_id).count() == 0

    reg_1 = next(x for x in admin.get("/api/v1/picking/consolidacion/").json()["resultados"] if x["orden_id"] == orden_id)
    assert reg_1["tareas_completadas"] == 1 and reg_1["tareas_activas"] == 1 and reg_1["listo_para_despacho"] is False

    assert operario2.post(f"/api/v1/picking/tareas/{t_b['id']}/iniciar/").status_code == 200
    linea_b = t_b["paradas"][0]["lineas"][0]
    assert operario2.post(f"/api/v1/picking/lineas/{linea_b['id']}/confirmar/", {"cantidad_real": "3.000", "observacion": ""}, format="json").status_code == 200
    assert admin.get(f"/api/v1/ordenes/{orden_id}/").json()["estado"] == "COMPLETADA"

    reg_2 = next(x for x in admin.get("/api/v1/picking/consolidacion/").json()["resultados"] if x["orden_id"] == orden_id)
    assert reg_2["tareas_completadas"] == 2 and reg_2["listo_para_despacho"] is True and reg_2["despacho_estado"] == "PREPARADO"

    despacho = DespachoORM.objects.get(orden_id=orden_id)
    confirmado = admin.post(f"/api/v1/ordenes/despachos/{despacho.id}/confirmar/")
    assert confirmado.status_code == 200, confirmado.content
    assert confirmado.json()["estado"] == "DESPACHADO"


@pytest.mark.django_db(transaction=True)
def test_cancelar_una_zona_con_otra_activa_y_reasignar() -> None:
    escenario = construir_escenario_qa()
    admin, operario1 = _login("qa_admin"), _login("qa_operario1")
    almacen = str(escenario.almacen_id)

    zona_a = admin.post(f"/api/v1/almacenes/{almacen}/zonas/", {"codigo": "Z-UNO", "nombre": "Zona 1"}, format="json").json()
    zona_b = admin.post(f"/api/v1/almacenes/{almacen}/zonas/", {"codigo": "Z-DOS", "nombre": "Zona 2"}, format="json").json()
    ubi_a = UbicacionORM.objects.get(codigo_ubicacion="ALM001-P01-E01-N01")
    ubi_b = UbicacionORM.objects.get(codigo_ubicacion="ALM001-P01-E03-N01")
    admin.patch(f"/api/v1/almacenes/ubicaciones/{ubi_a.id}/zona/", {"zona_id": zona_a["id"]}, format="json")
    admin.patch(f"/api/v1/almacenes/ubicaciones/{ubi_b.id}/zona/", {"zona_id": zona_b["id"]}, format="json")

    cliente = admin.post("/api/v1/ordenes/clientes/", {"codigo": "CLI-REPLAN", "nombre": "Cliente Replan"}, format="json").json()
    orden_id = admin.post("/api/v1/ordenes/", {
        "numero": "PED-PARCIAL-Z",
        "cliente_id": cliente["id"],
        "almacen_id": almacen,
        "fecha_solicitud": date.today().isoformat(),
        "fecha_requerida": (date.today() + timedelta(days=2)).isoformat(),
        "lineas": [
            {"producto_id": str(escenario.productos["ELE001"]), "cantidad": "2.000"},
            {"producto_id": str(escenario.productos["HER002"]), "cantidad": "3.000"},
        ],
    }, format="json").json()["id"]

    plan = admin.post("/api/v1/picking/lotes/zonas/", {
        "orden_ids": [orden_id],
        "asignaciones": [
            {"zona_id": zona_a["id"], "operario_id": str(escenario.operario1_id)},
            {"zona_id": zona_b["id"], "operario_id": str(escenario.operario2_id)},
        ],
    }, format="json").json()["tareas"]
    t_a = next(t for t in plan if t["zona_codigo"] == "Z-UNO")
    t_b = next(t for t in plan if t["zona_codigo"] == "Z-DOS")

    # Operario no puede reasignar; ni se puede reasignar a un operario ocupado (op2 tiene Z-DOS)
    assert operario1.post(f"/api/v1/picking/tareas/{t_a['id']}/reasignar/", {"operario_id": str(escenario.operario2_id)}, format="json").status_code == 403
    assert admin.post(f"/api/v1/picking/tareas/{t_a['id']}/reasignar/", {"operario_id": str(escenario.operario2_id)}, format="json").status_code == 409

    # Cancelar solo Z-UNO mientras Z-DOS sigue ASIGNADA
    assert admin.post(f"/api/v1/picking/tareas/{t_a['id']}/cancelar/").status_code == 200
    assert admin.get(f"/api/v1/ordenes/{orden_id}/").json()["estado"] == "EN_PREPARACION"
    res_ele = sum((s.cantidad_reservada for s in StockUbicacionORM.objects.filter(producto_id=escenario.productos["ELE001"])), Decimal("0"))
    res_her = sum((s.cantidad_reservada for s in StockUbicacionORM.objects.filter(producto_id=escenario.productos["HER002"])), Decimal("0"))
    assert res_ele == Decimal("0.000") and res_her == Decimal("3.000")

    # Replanificar únicamente la parte descubierta (Z-UNO -> op1) sin duplicar Z-DOS (HER002)
    replan = admin.post("/api/v1/picking/lotes/zonas/", {
        "orden_ids": [orden_id],
        "asignaciones": [{"zona_id": zona_a["id"], "operario_id": str(escenario.operario1_id)}],
    }, format="json")
    assert replan.status_code == 201, replan.content
    assert len(replan.json()["tareas"]) == 1 and replan.json()["tareas"][0]["zona_codigo"] == "Z-UNO"
    res_her_despues = sum((s.cantidad_reservada for s in StockUbicacionORM.objects.filter(producto_id=escenario.productos["HER002"])), Decimal("0"))
    assert res_her_despues == Decimal("3.000")
    # Una vez cubierta 100%, volver a planificar falla con 409
    assert admin.post("/api/v1/picking/lotes/zonas/", {
        "orden_ids": [orden_id],
        "asignaciones": [{"zona_id": zona_a["id"], "operario_id": str(escenario.operario1_id)}],
    }, format="json").status_code == 409

    # Liberar Z-UNO y reasignar Z-DOS de operario2 a operario1 sin perder reservas ni ruta
    t_a_nueva = replan.json()["tareas"][0]["id"]
    assert admin.post(f"/api/v1/picking/tareas/{t_a_nueva}/cancelar/").status_code == 200
    reasignada = admin.post(f"/api/v1/picking/tareas/{t_b['id']}/reasignar/", {"operario_id": str(escenario.operario1_id)}, format="json")
    assert reasignada.status_code == 200, reasignada.content
    assert reasignada.json()["operario_id"] == str(escenario.operario1_id)
    assert operario1.get("/api/v1/picking/mi-tarea/").json()["tarea"]["id"] == t_b["id"]
    assert operario1.post(f"/api/v1/picking/tareas/{t_b['id']}/iniciar/").status_code == 200
    # Una tarea EN_CURSO ya no se puede reasignar directamente
    assert admin.post(f"/api/v1/picking/tareas/{t_b['id']}/reasignar/", {"operario_id": str(escenario.operario2_id)}, format="json").status_code == 409
