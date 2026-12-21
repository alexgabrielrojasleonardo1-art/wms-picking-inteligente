"""Bateria integral de pruebas funcionales, integridad, concurrencia, N+1 y RBAC del WMS."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from django.db import close_old_connections, connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from apps.inventario.dtos import OperacionSalidaDTO, OperacionTrasladoDTO
from apps.inventario.factoria import construir_movimiento_service
from dominio.inventario.excepciones import (
    RestriccionInventarioError,
    StockInsuficienteError,
)
from infraestructura.persistencia.escenario_pruebas import (
    CLAVE_QA_POR_DEFECTO,
    EscenarioQAWMS,
    construir_escenario_qa,
)
from infraestructura.persistencia.inventario_models import (
    MovimientoInventarioORM,
    StockUbicacionORM,
)
from infraestructura.persistencia.usuarios_repositorios import RepositorioUsuariosDjango


def _cliente_login(username: str, password: str = CLAVE_QA_POR_DEFECTO) -> APIClient:
    c = APIClient()
    r = c.post(
        "/api/v1/auth/token/",
        {"identificador": username, "password": password},
        format="json",
    )
    assert r.status_code == 200, r.content
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.json()['access']}")
    return c


@pytest.mark.django_db
def test_qa_escenario_almacenes_inventario_movimientos_mapa_y_picking() -> None:
    esc: EscenarioQAWMS = construir_escenario_qa()
    c = _cliente_login("qa_admin")

    # --- 1. Verificar ALM001 existente y distribucion exacta (4 pasillos, 60 ubicaciones) ---
    resumen_alm = c.get(f"/api/v1/almacenes/{esc.almacen_id}/resumen/")
    assert resumen_alm.status_code == 200
    datos_res = resumen_alm.json()
    assert datos_res["almacen"]["codigo"] == "ALM001"
    assert datos_res["pasillos_total"] == 4
    assert datos_res["ubicaciones_total"] == 60
    assert len(datos_res["estantes"]) == 5
    assert datos_res["niveles"] == [1, 2, 3]

    # --- 2. Almacenes: crear ALM002, editar, pasillos, ubicaciones, filtros, busqueda, desactivar ---
    alm2_resp = c.post(
        "/api/v1/almacenes/",
        {
            "nombre": "Almacen Auxiliar Norte",
            "codigo": "ALM002",
            "direccion": "Calle 80",
            "num_pasillos": 2,
            "num_niveles": 2,
        },
        format="json",
    )
    assert alm2_resp.status_code == 201
    alm2 = alm2_resp.json()

    assert (
        c.post(
            "/api/v1/almacenes/",
            {"nombre": "Duplicado", "codigo": "ALM002", "num_pasillos": 1, "num_niveles": 1},
            format="json",
        ).status_code
        == 409
    )

    assert (
        c.patch(
            f"/api/v1/almacenes/{alm2['id']}/",
            {"nombre": "Almacen Auxiliar Actualizado"},
            format="json",
        ).json()["nombre"]
        == "Almacen Auxiliar Actualizado"
    )

    pas2 = c.post(
        f"/api/v1/almacenes/{alm2['id']}/pasillos/",
        {"codigo": "P01", "nombre": "Pasillo Aux", "orden_secuencia": 1},
        format="json",
    ).json()
    assert (
        c.post(
            f"/api/v1/almacenes/{alm2['id']}/pasillos/",
            {"codigo": "P01", "orden_secuencia": 2},
            format="json",
        ).status_code
        == 409
    )
    assert (
        c.patch(f"/api/v1/pasillos/{pas2['id']}/", {"nombre": "Pasillo Aux Ed"}, format="json").status_code
        == 200
    )

    u_aux1 = c.post(
        "/api/v1/ubicaciones/",
        {"almacen_id": alm2["id"], "pasillo_id": pas2["id"], "estante": "E01", "nivel": 1},
        format="json",
    ).json()
    assert u_aux1["codigo_ubicacion"] == "ALM002-P01-E01-N01"
    assert (
        c.post(
            "/api/v1/ubicaciones/",
            {"almacen_id": alm2["id"], "pasillo_id": pas2["id"], "estante": "E01", "nivel": 1},
            format="json",
        ).status_code
        == 409
    )

    # Filtros y busqueda por codigo en ALM001
    busq_u = c.get(f"/api/v1/ubicaciones/buscar/?codigo=ALM001-P02-E01&almacen={esc.almacen_id}")
    assert busq_u.status_code == 200
    assert len(busq_u.json()) == 3

    filtro_nv = c.get(
        f"/api/v1/ubicaciones/?almacen={esc.almacen_id}&estante=E01&nivel=2&tamano_pagina=50"
    )
    assert filtro_nv.status_code == 200
    assert filtro_nv.json()["total"] == 4

    # Activar/desactivar ubicacion sin stock funciona; ubicacion con stock se bloquea (422)
    assert c.post(f"/api/v1/ubicaciones/{u_aux1['id']}/desactivar/").status_code == 200
    assert c.post(f"/api/v1/ubicaciones/{u_aux1['id']}/activar/").status_code == 200
    u_con_stock = esc.ubicaciones["ALM001-P01-E01-N01"]
    assert c.post(f"/api/v1/ubicaciones/{u_con_stock}/desactivar/").status_code == 422

    # --- 3. Categorias y Productos: CRUD, busqueda, filtros, duplicados ---
    cat_tmp = c.post(
        "/api/v1/inventario/categorias/",
        {"codigo": "CAT_TMP", "nombre": "Temporal QA"},
        format="json",
    ).json()
    assert (
        c.post(
            "/api/v1/inventario/categorias/",
            {"codigo": "CAT001", "nombre": "Dup"},
            format="json",
        ).status_code
        == 409
    )
    assert (
        c.patch(
            f"/api/v1/inventario/categorias/{cat_tmp['id']}/",
            {"nombre": "Temporal QA Ed"},
            format="json",
        ).status_code
        == 200
    )
    assert c.post(f"/api/v1/inventario/categorias/{cat_tmp['id']}/desactivar/").status_code == 200
    assert c.post(f"/api/v1/inventario/categorias/{cat_tmp['id']}/activar/").status_code == 200
    # Categoria con productos activos no puede desactivarse
    assert c.post(f"/api/v1/inventario/categorias/{esc.categorias['CAT001']}/desactivar/").status_code == 422

    # Busqueda SKU/nombre y filtro categoria
    prods_elec = c.get(
        f"/api/v1/inventario/productos/?categoria={esc.categorias['CAT001']}&busqueda=Teclado"
    )
    assert prods_elec.status_code == 200
    assert prods_elec.json()["total"] == 1
    assert prods_elec.json()["resultados"][0]["sku"] == "ELE001"

    # SKU duplicado -> 409; producto con stock no se desactiva -> 422; producto sin stock (HER001) si
    assert (
        c.post(
            "/api/v1/inventario/productos/",
            {"sku": "ELE001", "nombre": "Dup", "categoria_id": str(esc.categorias["CAT001"])},
            format="json",
        ).status_code
        == 409
    )
    assert c.post(f"/api/v1/inventario/productos/{esc.productos['ELE001']}/desactivar/").status_code == 422
    assert c.post(f"/api/v1/inventario/productos/{esc.productos['HER001']}/desactivar/").status_code == 200
    assert c.post(f"/api/v1/inventario/productos/{esc.productos['HER001']}/activar/").status_code == 200

    # --- 4. Lotes, Vencimientos, FIFO y FEFO ---
    prox_lotes = c.get("/api/v1/inventario/proximos-vencer/?dias=30").json()
    assert any(l["codigo_lote"] == "LOT-EMB-PROX" for l in prox_lotes)
    assert not any(l["codigo_lote"] == "LOT-EMB-VIG" for l in prox_lotes)

    # Producto sin vencimiento (HER002) usa FIFO -> LOT-HER2-01 (ingreso hace 20d) primero
    cand_fifo = c.get(
        f"/api/v1/inventario/candidatos-picking/?producto={esc.productos['HER002']}"
    ).json()
    assert cand_fifo[0]["estrategia_sugerida"] == "FIFO"
    assert cand_fifo[0]["codigo_lote"] == "LOT-HER2-01"

    # Producto con vencimiento (EMB001) usa FEFO -> LOT-EMB-PROX (vence hoy+12d) primero
    cand_fefo = c.get(
        f"/api/v1/inventario/candidatos-picking/?producto={esc.productos['EMB001']}"
    ).json()
    assert cand_fefo[0]["estrategia_sugerida"] == "FEFO"
    assert cand_fefo[0]["codigo_lote"] == "LOT-EMB-PROX"

    # Editar estado de un lote y restaurar
    lot_prox_id = esc.lotes["LOT-EMB-PROX"]
    assert (
        c.patch(
            f"/api/v1/inventario/lotes/{lot_prox_id}/",
            {"estado": "BLOQUEADO"},
            format="json",
        ).json()["estado"]
        == "BLOQUEADO"
    )
    assert (
        c.patch(
            f"/api/v1/inventario/lotes/{lot_prox_id}/",
            {"estado": "DISPONIBLE"},
            format="json",
        ).json()["estado"]
        == "DISPONIBLE"
    )

    # --- 5. Mapa real y los 5 movimientos (Entrada, Salida, Ajuste +, Ajuste -, Traslado) ---
    mapa_inicial = c.get(
        f"/api/v1/inventario/mapa-ubicaciones/?almacen={esc.almacen_id}"
    ).json()
    assert mapa_inicial[str(esc.ubicaciones["ALM001-P01-E01-N01"])]["estado_inventario"] == "disponible"
    # Multi-lote mismo producto en P01-E05-N01 (6+6 = 12 >= min 10) debe ser disponible (no stock_bajo)
    assert mapa_inicial[str(esc.ubicaciones["ALM001-P01-E05-N01"])]["estado_inventario"] == "disponible"
    # Stock bajo (ELE002: 12 < min 20)
    assert mapa_inicial[str(esc.ubicaciones["ALM001-P02-E01-N01"])]["estado_inventario"] == "stock_bajo"
    # Agotada (HER001: 0)
    assert mapa_inicial[str(esc.ubicaciones["ALM001-P02-E02-N01"])]["estado_inventario"] == "agotado"
    # Sin inventario inicializado no aparece en mapa_inicial
    assert str(esc.ubicaciones["ALM001-P04-E05-N03"]) not in mapa_inicial

    # Traslado: mover 10 und de ELE001 de P01-E01-N01 (40->30) a P04-E01-N01 (0->10)
    u_ori = str(esc.ubicaciones["ALM001-P01-E01-N01"])
    u_des = str(esc.ubicaciones["ALM001-P04-E01-N01"])
    tras = c.post(
        "/api/v1/inventario/movimientos/traslado/",
        {
            "producto_id": str(esc.productos["ELE001"]),
            "ubicacion_origen_id": u_ori,
            "ubicacion_destino_id": u_des,
            "cantidad": "10.000",
            "motivo": "Traslado hacia zona D",
            "referencia_documental": "TR-001",
        },
        format="json",
        HTTP_IDEMPOTENCY_KEY="qa-traslado-001",
    )
    assert tras.status_code == 201
    # Verificar cantidades exactas antes/despues
    assert Decimal(c.get(f"/api/v1/inventario/ubicaciones/{u_ori}/existencias/").json()[0]["cantidad_disponible"]) == Decimal("30.000")
    assert Decimal(c.get(f"/api/v1/inventario/ubicaciones/{u_des}/existencias/").json()[0]["cantidad_disponible"]) == Decimal("10.000")

    # Idempotencia: reintento exacto con misma Idempotency-Key devuelve mismo movimiento y no vuelve a restar
    tras_retry = c.post(
        "/api/v1/inventario/movimientos/traslado/",
        {
            "producto_id": str(esc.productos["ELE001"]),
            "ubicacion_origen_id": u_ori,
            "ubicacion_destino_id": u_des,
            "cantidad": "10.000",
            "motivo": "Traslado hacia zona D",
        },
        format="json",
        HTTP_IDEMPOTENCY_KEY="qa-traslado-001",
    )
    assert tras_retry.status_code == 201
    assert tras_retry.json()["id"] == tras.json()["id"]
    assert Decimal(c.get(f"/api/v1/inventario/ubicaciones/{u_ori}/existencias/").json()[0]["cantidad_disponible"]) == Decimal("30.000")

    # Idempotency-Key reutilizada con cantidad distinta -> 409 Conflicto
    tras_conf = c.post(
        "/api/v1/inventario/movimientos/traslado/",
        {
            "producto_id": str(esc.productos["ELE001"]),
            "ubicacion_origen_id": u_ori,
            "ubicacion_destino_id": u_des,
            "cantidad": "5.000",
            "motivo": "Conflicto",
        },
        format="json",
        HTTP_IDEMPOTENCY_KEY="qa-traslado-001",
    )
    assert tras_conf.status_code == 409
    assert tras_conf.json()["error"]["codigo"] == "CLAVE_IDEMPOTENCIA_CONFLICTO"

    # Ajuste positivo en ELE002 (P02-E01-N01: 12 + 10 = 22 >= min 20 -> mapa pasa de amarillo a verde!)
    u_mouse = str(esc.ubicaciones["ALM001-P02-E01-N01"])
    aj_pos = c.post(
        "/api/v1/inventario/movimientos/ajuste/",
        {
            "producto_id": str(esc.productos["ELE002"]),
            "ubicacion_id": u_mouse,
            "tipo": "AJUSTE_POSITIVO",
            "cantidad": "10.000",
            "motivo": "Conteo ciclico excedente",
        },
        format="json",
    )
    assert aj_pos.status_code == 201
    mapa_tras_aj = c.get(f"/api/v1/inventario/mapa-ubicaciones/?almacen={esc.almacen_id}").json()
    assert mapa_tras_aj[u_mouse]["estado_inventario"] == "disponible"

    # Ajuste negativo en ELE002 (22 - 22 = 0 -> mapa pasa de verde a rojo agotado!)
    aj_neg = c.post(
        "/api/v1/inventario/movimientos/ajuste/",
        {
            "producto_id": str(esc.productos["ELE002"]),
            "ubicacion_id": u_mouse,
            "tipo": "AJUSTE_NEGATIVO",
            "cantidad": "22.000",
            "motivo": "Baja por control fisico",
        },
        format="json",
    )
    assert aj_neg.status_code == 201
    mapa_agotado = c.get(f"/api/v1/inventario/mapa-ubicaciones/?almacen={esc.almacen_id}").json()
    assert mapa_agotado[u_mouse]["estado_inventario"] == "agotado"

    # Stock insuficiente en salida no modifica parcialmente
    sal_fail = c.post(
        "/api/v1/inventario/movimientos/salida/",
        {
            "producto_id": str(esc.productos["ELE001"]),
            "ubicacion_origen_id": u_ori,
            "cantidad": "999.000",
            "motivo": "Exceso",
        },
        format="json",
    )
    assert sal_fail.status_code == 422
    assert Decimal(c.get(f"/api/v1/inventario/ubicaciones/{u_ori}/existencias/").json()[0]["cantidad_disponible"]) == Decimal("30.000")

    # Filtro fecha_desde / fecha_hasta incluye movimientos del dia de hoy
    hoy_str = date.today().isoformat()
    hist_hoy = c.get(
        f"/api/v1/inventario/movimientos/?fecha_desde={hoy_str}&fecha_hasta={hoy_str}"
    )
    assert hist_hoy.status_code == 200
    assert hist_hoy.json()["total"] >= 10

    # --- 6. Inmutabilidad de movimientos confirmados (API 405 y ORM bloqueado) ---
    mov_id = tras.json()["id"]
    assert c.patch(f"/api/v1/inventario/movimientos/{mov_id}/", {"cantidad": "1.000"}, format="json").status_code == 405
    assert c.delete(f"/api/v1/inventario/movimientos/{mov_id}/").status_code == 405
    mov_orm = MovimientoInventarioORM.objects.get(id=mov_id)
    mov_orm.motivo = "Manipulado"
    with pytest.raises(RestriccionInventarioError):
        mov_orm.save()
    with pytest.raises(RestriccionInventarioError):
        mov_orm.delete()

    # --- 7. Dashboard desde PostgreSQL ---
    dash = c.get("/api/v1/dashboard/resumen/").json()
    assert dash["almacenes"]["activos"] == 2  # ALM001 + ALM002
    assert dash["inventario"]["productos_activos"] == 5
    assert dash["inventario"]["lotes_proximos_vencer"] == 1
    assert len(dash["ultimos_movimientos"]) > 0


@pytest.mark.django_db
def test_qa_autorizacion_por_roles_y_endpoints_no_implementados() -> None:
    esc: EscenarioQAWMS = construir_escenario_qa()
    c_anon = APIClient()
    c_admin = _cliente_login("qa_admin")
    c_sup = _cliente_login("qa_supervisor")
    c_op1 = _cliente_login("qa_operario1")

    # Anonimo -> 401
    for ruta in (
        "/api/v1/dashboard/resumen/",
        "/api/v1/almacenes/",
        "/api/v1/inventario/productos/",
        "/api/v1/usuarios/",
    ):
        assert c_anon.get(ruta).status_code == 401

    # Administrador -> gestion completa
    assert c_admin.get("/api/v1/usuarios/").status_code == 200
    assert c_admin.get("/api/v1/roles/").status_code == 200

    # Supervisor -> lectura almacenes/inventario/dashboard OK; escritura y usuarios -> 403
    assert c_sup.get("/api/v1/almacenes/").status_code == 200
    assert c_sup.get(f"/api/v1/almacenes/{esc.almacen_id}/resumen/").status_code == 200
    assert c_sup.get("/api/v1/inventario/productos/").status_code == 200
    assert c_sup.get("/api/v1/inventario/existencias/").status_code == 200
    assert c_sup.get("/api/v1/inventario/lotes/").status_code == 200
    assert c_sup.get("/api/v1/inventario/movimientos/").status_code == 200
    assert c_sup.get("/api/v1/dashboard/resumen/").status_code == 200

    assert c_sup.get("/api/v1/usuarios/").status_code == 403
    assert c_sup.get("/api/v1/roles/").status_code == 403
    assert (
        c_sup.post(
            "/api/v1/almacenes/",
            {"nombre": "No", "codigo": "NO", "num_pasillos": 1, "num_niveles": 1},
            format="json",
        ).status_code
        == 403
    )
    assert (
        c_sup.post(
            "/api/v1/inventario/categorias/",
            {"nombre": "No", "codigo": "CATNO"},
            format="json",
        ).status_code
        == 403
    )

    # Operario -> solo perfil propio y dashboard minimo; 403 en gestion y otro operario
    assert c_op1.get("/api/v1/auth/me/").status_code == 200
    assert c_op1.get(f"/api/v1/usuarios/{esc.operario1_id}/").status_code == 200
    assert c_op1.get(f"/api/v1/usuarios/{esc.operario2_id}/").status_code == 403
    assert c_op1.get("/api/v1/usuarios/").status_code == 403
    assert c_op1.get("/api/v1/almacenes/").status_code == 403
    assert c_op1.get("/api/v1/inventario/productos/").status_code == 403
    assert c_op1.get("/api/v1/inventario/existencias/").status_code == 403
    assert c_op1.post(
        "/api/v1/inventario/movimientos/entrada/",
        {
            "producto_id": str(esc.productos["ELE001"]),
            "ubicacion_destino_id": str(esc.ubicaciones["ALM001-P01-E01-N01"]),
            "cantidad": "1.000",
            "motivo": "Intento no autorizado",
        },
        format="json",
    ).status_code == 403
    dash_op = c_op1.get("/api/v1/dashboard/resumen/")
    assert dash_op.status_code == 200
    assert set(dash_op.json().keys()) == {"rol", "usuario_nombre"}

    # 404 en recursos inexistentes
    assert c_admin.get(f"/api/v1/inventario/productos/{uuid4()}/").status_code == 404
    assert c_admin.get(f"/api/v1/almacenes/{uuid4()}/").status_code == 404


@pytest.mark.django_db(transaction=True)
def test_qa_concurrencia_real_traslados_cruzados_salidas_y_reintentos() -> None:
    esc: EscenarioQAWMS = construir_escenario_qa()
    actor_dom = RepositorioUsuariosDjango().obtener_por_id(esc.admin_id)
    assert actor_dom is not None

    prod_id = esc.productos["ELE001"]
    u1 = esc.ubicaciones["ALM001-P01-E01-N01"]  # inicia con 40.000
    u2 = esc.ubicaciones["ALM001-P01-E02-N01"]  # inicia con 25.000

    # 1. Cuatro hilos realizan traslados cruzados simultaneos (A->B y B->A):
    # Cero deadlocks y suma total u1 + u2 debe permanecer exactamente en 65.000.
    def _traslado_cruzado(idx: int) -> str:
        close_old_connections()
        origen, destino = (u1, u2) if idx % 2 == 0 else (u2, u1)
        try:
            construir_movimiento_service().registrar_traslado(
                dto=OperacionTrasladoDTO(
                    producto_id=prod_id,
                    ubicacion_origen_id=origen,
                    ubicacion_destino_id=destino,
                    cantidad=Decimal("3.000"),
                    motivo=f"Traslado concurrente {idx}",
                ),
                actor=actor_dom,
            )
            return "OK"
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=4) as pool:
        res_tras = list(pool.map(_traslado_cruzado, range(4)))
    assert res_tras == ["OK", "OK", "OK", "OK"]

    s1 = StockUbicacionORM.objects.get(producto_id=prod_id, ubicacion_id=u1, lote__isnull=True)
    s2 = StockUbicacionORM.objects.get(producto_id=prod_id, ubicacion_id=u2, lote__isnull=True)
    assert s1.cantidad_disponible + s2.cantidad_disponible == Decimal("65.000")
    assert s1.cantidad_disponible == Decimal("40.000")
    assert s2.cantidad_disponible == Decimal("25.000")

    # 2. Tres hilos compiten por retirar 15 und de u2 (solo hay 25): solo 1 gana, 2 fallan (nunca negativo)
    def _salida_comp(idx: int) -> str:
        close_old_connections()
        try:
            construir_movimiento_service().registrar_salida(
                dto=OperacionSalidaDTO(
                    producto_id=prod_id,
                    ubicacion_origen_id=u2,
                    cantidad=Decimal("15.000"),
                    motivo=f"Salida concurrente {idx}",
                ),
                actor=actor_dom,
            )
            return "OK"
        except StockInsuficienteError:
            return "INSUFICIENTE"
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=3) as pool:
        res_sal = sorted(pool.map(_salida_comp, range(3)))
    assert res_sal == ["INSUFICIENTE", "INSUFICIENTE", "OK"]
    s2.refresh_from_db()
    assert s2.cantidad_disponible == Decimal("10.000")

    # 3. Reintento concurrente con misma clave de idempotencia solo descuenta una vez
    clave_conc = f"conc-idem-{uuid4()}"

    def _salida_idem(_idx: int) -> str:
        close_old_connections()
        try:
            m = construir_movimiento_service().registrar_salida(
                dto=OperacionSalidaDTO(
                    producto_id=prod_id,
                    ubicacion_origen_id=u2,
                    cantidad=Decimal("4.000"),
                    motivo="Reintento concurrente",
                    clave_idempotencia=clave_conc,
                ),
                actor=actor_dom,
            )
            return m.id
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        ids_idem = list(pool.map(_salida_idem, [1, 2]))
    assert len(set(ids_idem)) == 1
    s2.refresh_from_db()
    assert s2.cantidad_disponible == Decimal("6.000")


@pytest.mark.django_db
def test_qa_consultas_acotadas_sin_n_mas_1() -> None:
    esc: EscenarioQAWMS = construir_escenario_qa()
    c = _cliente_login("qa_admin")

    # Crear 12 productos extra para verificar que el numero de queries no crece linealmente
    cat_id = str(esc.categorias["CAT001"])
    for idx in range(12):
        c.post(
            "/api/v1/inventario/productos/",
            {
                "sku": f"N1-{idx:03d}",
                "nombre": f"Producto Batch {idx}",
                "categoria_id": cat_id,
                "ubicacion_principal_id": str(esc.ubicaciones[f"ALM001-P01-E0{(idx % 5) + 1}-N01"]),
            },
            format="json",
        )

    with CaptureQueriesContext(connection) as ctx_prods:
        r_prods = c.get("/api/v1/inventario/productos/?tamano_pagina=50")
    assert r_prods.status_code == 200
    assert r_prods.json()["total"] == 17
    assert len(ctx_prods) <= 10

    with CaptureQueriesContext(connection) as ctx_cats:
        r_cats = c.get("/api/v1/inventario/categorias/?tamano_pagina=50")
    assert r_cats.status_code == 200
    assert len(ctx_cats) <= 8

    with CaptureQueriesContext(connection) as ctx_ubi:
        r_ubi = c.get(f"/api/v1/ubicaciones/?almacen={esc.almacen_id}&tamano_pagina=60")
    assert r_ubi.status_code == 200
    assert r_ubi.json()["total"] == 60
    assert len(ctx_ubi) <= 10

    with CaptureQueriesContext(connection) as ctx_dash:
        r_dash = c.get("/api/v1/dashboard/resumen/")
    assert r_dash.status_code == 200
    assert len(ctx_dash) <= 18
