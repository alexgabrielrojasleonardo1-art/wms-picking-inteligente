"""Pruebas integrales de creación, disponibilidad y permisos de órdenes."""

from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from rest_framework.test import APIClient
from django.db.models import Sum

from infraestructura.persistencia.escenario_pruebas import (
    CLAVE_QA_POR_DEFECTO,
    construir_escenario_qa,
)
from infraestructura.eventos.manejadores_picking import procesar_evento_picking
from infraestructura.persistencia.models import EventoPickingProcesadoORM
from infraestructura.persistencia.inventario_models import MovimientoInventarioORM, StockUbicacionORM


def _login(username: str) -> APIClient:
    cliente = APIClient()
    respuesta = cliente.post(
        "/api/v1/auth/token/",
        {"identificador": username, "password": CLAVE_QA_POR_DEFECTO},
        format="json",
    )
    assert respuesta.status_code == 200
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {respuesta.json()['access']}")
    return cliente


@pytest.mark.django_db
def test_orden_cliente_disponibilidad_y_permisos_por_rol() -> None:
    escenario = construir_escenario_qa()
    admin = _login("qa_admin")
    supervisor = _login("qa_supervisor")
    operario = _login("qa_operario1")

    cliente = admin.post(
        "/api/v1/ordenes/clientes/",
        {"codigo": "CLI-ALFA", "nombre": "Cliente Alfa", "correo": "compras@alfa.test"},
        format="json",
    )
    assert cliente.status_code == 201, cliente.content

    fecha = date.today()
    payload = {
        "numero": "PED-2026-001",
        "cliente_id": cliente.json()["id"],
        "almacen_id": str(escenario.almacen_id),
        "fecha_solicitud": fecha.isoformat(),
        "fecha_requerida": (fecha + timedelta(days=2)).isoformat(),
        "prioridad": "ALTA",
        "lineas": [
            {"producto_id": str(escenario.productos["ELE001"]), "cantidad": "4.000"}
        ],
    }
    creada = admin.post("/api/v1/ordenes/", payload, format="json")
    assert creada.status_code == 201, creada.content
    datos = creada.json()
    assert datos["estado"] == "PENDIENTE"
    assert datos["prioridad"] == "ALTA"
    assert Decimal(datos["lineas"][0]["cantidad_disponible"]) >= Decimal("4.000")

    duplicada = admin.post("/api/v1/ordenes/", payload, format="json")
    assert duplicada.status_code == 409
    listado = supervisor.get("/api/v1/ordenes/?estado=PENDIENTE")
    assert listado.status_code == 200
    assert listado.json()["total"] == 1
    assert operario.get("/api/v1/ordenes/").status_code == 403
    assert operario.post("/api/v1/ordenes/", payload, format="json").status_code == 403
    operarios_asignables = supervisor.get("/api/v1/operarios/disponibles/")
    assert operarios_asignables.status_code == 200, operarios_asignables.content
    assert {fila["username"] for fila in operarios_asignables.json()} == {"qa_operario1", "qa_operario2"}
    assert operario.get("/api/v1/operarios/disponibles/").status_code == 403
    assert APIClient().get("/api/v1/ordenes/").status_code == 401


@pytest.mark.django_db
def test_planificacion_reserva_ejecucion_discrepancia_y_un_operario_una_tarea() -> None:
    escenario = construir_escenario_qa()
    admin = _login("qa_admin")
    operario = _login("qa_operario1")
    otro_operario = _login("qa_operario2")
    fecha = date.today()
    cliente = admin.post(
        "/api/v1/ordenes/clientes/",
        {"codigo": "CLI-PICK", "nombre": "Cliente Picking"},
        format="json",
    )
    assert cliente.status_code == 201
    payload = {
        "numero": "PED-PICK-001",
        "cliente_id": cliente.json()["id"],
        "almacen_id": str(escenario.almacen_id),
        "fecha_solicitud": fecha.isoformat(),
        "fecha_requerida": (fecha + timedelta(days=1)).isoformat(),
        "prioridad": "URGENTE",
        "lineas": [{"producto_id": str(escenario.productos["ELE001"]), "cantidad": "4.000"}],
    }
    orden = admin.post("/api/v1/ordenes/", payload, format="json")
    assert orden.status_code == 201, orden.content
    saldo_inicial = StockUbicacionORM.objects.filter(
        ubicacion__almacen_id=escenario.almacen_id,
        producto_id=escenario.productos["ELE001"],
    ).aggregate(disponible=Sum("cantidad_disponible"), reservado=Sum("cantidad_reservada"))
    saldo_inicial = (saldo_inicial["disponible"] or Decimal("0")) + (saldo_inicial["reservado"] or Decimal("0"))

    tarea = admin.post(
        "/api/v1/picking/tareas/",
        {"orden_id": orden.json()["id"], "operario_id": str(escenario.operario1_id)},
        format="json",
    )
    assert tarea.status_code == 201, tarea.content
    plan = tarea.json()
    assert plan["algoritmo_ruta"] == "held_karp_exacta"
    assert plan["distancia_planificada_m"] <= plan["distancia_basica_m"]
    assert len(plan["paradas"]) == 1
    evento_asignada = {
        "evento_id": str(uuid4()),
        "nombre": "TareaAsignada",
        "agregado_id": plan["id"],
        "datos": {"orden_id": orden.json()["id"], "operario_id": str(escenario.operario1_id)},
    }
    recibo_asignacion = procesar_evento_picking(evento_asignada)
    assert recibo_asignacion["duplicado"] is False
    assert procesar_evento_picking(evento_asignada)["duplicado"] is True
    assert otro_operario.get("/api/v1/picking/mi-tarea/").json()["tarea"] is None

    segunda = admin.post(
        "/api/v1/ordenes/",
        {**payload, "numero": "PED-PICK-002"},
        format="json",
    )
    assert segunda.status_code == 201
    ocupado = admin.post(
        "/api/v1/picking/tareas/",
        {"orden_id": segunda.json()["id"], "operario_id": str(escenario.operario1_id)},
        format="json",
    )
    assert ocupado.status_code == 409

    iniciada = operario.post(f"/api/v1/picking/tareas/{plan['id']}/iniciar/", format="json")
    assert iniciada.status_code == 200, iniciada.content
    linea = iniciada.json()["paradas"][0]["lineas"][0]
    discrepancia_sin_nota = operario.post(
        f"/api/v1/picking/lineas/{linea['id']}/confirmar/",
        {"cantidad_real": "3.000"},
        format="json",
    )
    assert discrepancia_sin_nota.status_code == 409
    confirmada = operario.post(
        f"/api/v1/picking/lineas/{linea['id']}/confirmar/",
        {"cantidad_real": "3.000", "observacion": "Se localizaron tres unidades."},
        format="json",
    )
    assert confirmada.status_code == 200, confirmada.content
    assert confirmada.json()["estado"] == "COMPLETADA"
    assert Decimal(str(confirmada.json()["faltan_unidades"])) == Decimal("1.000")
    detalle_orden = admin.get(f"/api/v1/ordenes/{orden.json()['id']}/")
    assert detalle_orden.status_code == 200
    assert detalle_orden.json()["estado"] == "PENDIENTE"
    assert Decimal(detalle_orden.json()["lineas"][0]["cantidad_atendida"]) == Decimal("3.000")
    saldo_final = StockUbicacionORM.objects.filter(
        ubicacion__almacen_id=escenario.almacen_id,
        producto_id=escenario.productos["ELE001"],
    ).aggregate(disponible=Sum("cantidad_disponible"), reservado=Sum("cantidad_reservada"))
    saldo_final = (saldo_final["disponible"] or Decimal("0")) + (saldo_final["reservado"] or Decimal("0"))
    assert saldo_inicial - saldo_final == Decimal("3.000")
    movimiento_salida = MovimientoInventarioORM.objects.filter(
        referencia_documental=plan["id"], tipo=MovimientoInventarioORM.Tipo.SALIDA
    ).aggregate(total=Sum("cantidad"))["total"]
    assert movimiento_salida == Decimal("3.000")
    assert admin.get("/api/v1/reportes/tareas/?estado=COMPLETADA").json()[0]["numero_orden"] == "PED-PICK-001"
    hoy = date.today().isoformat()
    tareas_filtradas = admin.get(
        f"/api/v1/reportes/tareas/?fecha_inicio={hoy}&fecha_fin={hoy}&estado=COMPLETADA&operario_id={escenario.operario1_id}"
    )
    assert tareas_filtradas.status_code == 200
    assert [fila["numero_orden"] for fila in tareas_filtradas.json()] == ["PED-PICK-001"]
    assert admin.get(
        f"/api/v1/reportes/tareas/?operario_id={escenario.operario2_id}"
    ).json() == []
    discrepancias = admin.get("/api/v1/reportes/discrepancias/").json()
    assert any(item["numero_orden"] == "PED-PICK-001" for item in discrepancias)
    discrepancias_filtradas = admin.get(
        f"/api/v1/reportes/discrepancias/?fecha_inicio={hoy}&fecha_fin={hoy}&operario_id={escenario.operario1_id}"
    )
    assert discrepancias_filtradas.status_code == 200
    assert [fila["numero_orden"] for fila in discrepancias_filtradas.json()] == ["PED-PICK-001"]
    movimientos = admin.get("/api/v1/reportes/movimientos/?tipo=SALIDA").json()
    assert any(item["referencia"] == plan["id"] for item in movimientos)
    indicadores_admin = admin.get("/api/v1/indicadores/productividad/?dias=30")
    assert indicadores_admin.status_code == 200, indicadores_admin.content
    assert indicadores_admin.json()["tareas_completadas"] == 1
    assert indicadores_admin.json()["lineas_pickeadas"] == 1
    assert indicadores_admin.json()["precision_porcentaje"] == 0.0
    indicadores_operario = operario.get("/api/v1/indicadores/productividad/?dias=30")
    assert indicadores_operario.status_code == 200
    assert "operarios" not in indicadores_operario.json()
    assert indicadores_operario.json()["unidades_pickeadas"] == 3.0
    evento_completada = {
        "evento_id": str(uuid4()),
        "nombre": "TareaCompletada",
        "agregado_id": plan["id"],
        "datos": {"orden_id": orden.json()["id"], "operario_id": str(escenario.operario1_id)},
    }
    proyeccion = procesar_evento_picking(evento_completada)
    assert proyeccion["lineas_confirmadas"] == 1
    assert Decimal(proyeccion["unidades_confirmadas"]) == Decimal("3.000")
    assert procesar_evento_picking(evento_completada)["duplicado"] is True
    assert EventoPickingProcesadoORM.objects.filter(evento_id=evento_completada["evento_id"]).count() == 1
