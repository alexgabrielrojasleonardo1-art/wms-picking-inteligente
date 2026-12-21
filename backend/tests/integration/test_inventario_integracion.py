"""Pruebas de integracion completas del modulo de inventario y mapa WMS."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.db import close_old_connections
from rest_framework.test import APIClient

from apps.inventario.dtos import OperacionSalidaDTO
from apps.inventario.factoria import construir_movimiento_service
from dominio.inventario.excepciones import StockInsuficienteError
from dominio.usuarios.entidades import RolUsuario
from infraestructura.persistencia.usuarios_repositorios import RepositorioUsuariosDjango

PASS = "SeguridadWMS#2026!"


def _usuario(username: str, correo: str, rol: RolUsuario):
    User = get_user_model()
    return User.objects.create_user(
        username=username,
        correo=correo,
        nombres="Usuario",
        apellidos="Inventario",
        rol=rol,
        password=PASS,
    )


def _cliente(username: str) -> APIClient:
    c = APIClient()
    r = c.post("/api/v1/auth/token/", {"identificador": username, "password": PASS}, format="json")
    assert r.status_code == 200
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.json()['access']}")
    return c


def _setup_almacen(c: APIClient):
    alm = c.post(
        "/api/v1/almacenes/",
        {"nombre": "Almacen Inv", "codigo": "ALMINV", "num_pasillos": 2, "num_niveles": 3},
        format="json",
    ).json()
    pas = c.post(
        f"/api/v1/almacenes/{alm['id']}/pasillos/",
        {"codigo": "P01", "nombre": "Pasillo 1", "orden_secuencia": 1},
        format="json",
    ).json()
    u1 = c.post(
        "/api/v1/ubicaciones/",
        {"almacen_id": alm["id"], "pasillo_id": pas["id"], "estante": "E01", "nivel": 1},
        format="json",
    ).json()
    u2 = c.post(
        "/api/v1/ubicaciones/",
        {"almacen_id": alm["id"], "pasillo_id": pas["id"], "estante": "E02", "nivel": 1},
        format="json",
    ).json()
    return alm, pas, u1, u2


@pytest.mark.django_db
def test_productos_sku_duplicado_lotes_vencimientos_y_movimientos() -> None:
    admin = _usuario("adm_inv", "adm_inv@almacen.local", RolUsuario.ADMINISTRADOR)
    c = _cliente(admin.username)
    alm, pas, u1, u2 = _setup_almacen(c)

    cat = c.post(
        "/api/v1/inventario/categorias/",
        {"nombre": "Alimentos", "codigo": "ALIM", "descripcion": "Secos y perecederos"},
        format="json",
    )
    assert cat.status_code == 201
    cat_id = cat.json()["id"]

    # Crear producto con control de vencimiento
    p_resp = c.post(
        "/api/v1/inventario/productos/",
        {
            "sku": "ace-001",
            "nombre": "Aceite de Oliva 500ml",
            "categoria_id": cat_id,
            "unidad_medida": "UN",
            "peso_kg": "0.550",
            "stock_minimo": "20.000",
            "requiere_vencimiento": True,
            "ubicacion_principal_id": u1["id"],
        },
        format="json",
    )
    assert p_resp.status_code == 201
    prod = p_resp.json()
    assert prod["sku"] == "ACE-001"

    # SKU duplicado -> 409
    dup = c.post(
        "/api/v1/inventario/productos/",
        {"sku": "ACE-001", "nombre": "Duplicado", "categoria_id": cat_id},
        format="json",
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["codigo"] == "SKU_DUPLICADO"

    hoy = date.today()
    # Lote proximo a vencer (FEFO primero)
    lote1 = c.post(
        "/api/v1/inventario/lotes/",
        {
            "producto_id": prod["id"],
            "codigo_lote": "L-PRONTO",
            "fecha_ingreso": str(hoy - timedelta(days=2)),
            "fecha_vencimiento": str(hoy + timedelta(days=12)),
        },
        format="json",
    )
    assert lote1.status_code == 201

    lote2 = c.post(
        "/api/v1/inventario/lotes/",
        {
            "producto_id": prod["id"],
            "codigo_lote": "L-LARGO",
            "fecha_ingreso": str(hoy - timedelta(days=10)),
            "fecha_vencimiento": str(hoy + timedelta(days=120)),
        },
        format="json",
    )
    assert lote2.status_code == 201

    # Proximos a vencer detecta L-PRONTO
    prox = c.get("/api/v1/inventario/proximos-vencer/?dias=30")
    assert prox.status_code == 200
    assert any(l["codigo_lote"] == "L-PRONTO" for l in prox.json())

    # Entrada a u1 con lote1 (15 unidades -> stock bajo respecto a minimo 20)
    ent = c.post(
        "/api/v1/inventario/movimientos/entrada/",
        {
            "producto_id": prod["id"],
            "ubicacion_destino_id": u1["id"],
            "lote_id": lote1.json()["id"],
            "cantidad": "15.000",
            "motivo": "Recepcion proveedor",
            "referencia_documental": "OC-1001",
        },
        format="json",
    )
    assert ent.status_code == 201

    # Verificar alerta de stock bajo
    alertas = c.get("/api/v1/inventario/alertas/").json()
    assert any(a["sku"] == "ACE-001" and a["tipo_alerta"] == "STOCK_BAJO" for a in alertas)

    # Verificar mapa de ubicaciones refleja stock_bajo real
    mapa = c.get(f"/api/v1/inventario/mapa-ubicaciones/?almacen={alm['id']}").json()
    assert mapa[u1["id"]]["estado_inventario"] == "stock_bajo"

    # Bloquear desactivacion de ubicacion/pasillo/almacen con stock REAL en PostgreSQL
    assert c.post(f"/api/v1/ubicaciones/{u1['id']}/desactivar/").status_code == 422
    assert c.post(f"/api/v1/pasillos/{pas['id']}/desactivar/").status_code == 422
    assert c.post(f"/api/v1/almacenes/{alm['id']}/desactivar/").status_code == 422

    # Traslado atomico de 10 unidades de u1 -> u2
    tras = c.post(
        "/api/v1/inventario/movimientos/traslado/",
        {
            "producto_id": prod["id"],
            "ubicacion_origen_id": u1["id"],
            "ubicacion_destino_id": u2["id"],
            "lote_id": lote1.json()["id"],
            "cantidad": "10.000",
            "motivo": "Reubicacion picking rapido",
        },
        format="json",
    )
    assert tras.status_code == 201

    # Salida mayor al disponible (5 en u1) -> 422 stock insuficiente
    sal_fail = c.post(
        "/api/v1/inventario/movimientos/salida/",
        {
            "producto_id": prod["id"],
            "ubicacion_origen_id": u1["id"],
            "lote_id": lote1.json()["id"],
            "cantidad": "6.000",
            "motivo": "Despacho excedente",
        },
        format="json",
    )
    assert sal_fail.status_code == 422
    assert sal_fail.json()["error"]["codigo"] == "STOCK_INSUFICIENTE"

    # Ajuste positivo en u2 y entrada lote2
    assert (
        c.post(
            "/api/v1/inventario/movimientos/ajuste/",
            {
                "producto_id": prod["id"],
                "ubicacion_id": u2["id"],
                "lote_id": lote1.json()["id"],
                "tipo": "AJUSTE_POSITIVO",
                "cantidad": "12.000",
                "motivo": "Conteo ciclico",
            },
            format="json",
        ).status_code
        == 201
    )
    c.post(
        "/api/v1/inventario/movimientos/entrada/",
        {
            "producto_id": prod["id"],
            "ubicacion_destino_id": u2["id"],
            "lote_id": lote2.json()["id"],
            "cantidad": "30.000",
            "motivo": "Segunda recepcion",
        },
        format="json",
    )

    # FEFO debe sugerir L-PRONTO antes que L-LARGO
    cand = c.get(f"/api/v1/inventario/candidatos-picking/?producto={prod['id']}")
    assert cand.status_code == 200
    datos_cand = cand.json()
    assert len(datos_cand) >= 2
    assert datos_cand[0]["estrategia_sugerida"] == "FEFO"
    assert datos_cand[0]["codigo_lote"] == "L-PRONTO"

    # Dashboard operativo del administrador retorna metricas reales
    dash = c.get("/api/v1/dashboard/resumen/")
    assert dash.status_code == 200
    assert dash.json()["inventario"]["productos_activos"] == 1
    assert dash.json()["almacenes"]["ubicaciones_total"] == 2

    # Desactivar u2 y verificar bloqueo de entrada a ubicacion inactiva
    u3 = c.post(
        "/api/v1/ubicaciones/",
        {"almacen_id": alm["id"], "pasillo_id": pas["id"], "estante": "E03", "nivel": 1},
        format="json",
    ).json()
    assert c.post(f"/api/v1/ubicaciones/{u3['id']}/desactivar/").status_code == 200
    ent_inact = c.post(
        "/api/v1/inventario/movimientos/entrada/",
        {
            "producto_id": prod["id"],
            "ubicacion_destino_id": u3["id"],
            "lote_id": lote1.json()["id"],
            "cantidad": "1.000",
            "motivo": "Intento en inactiva",
        },
        format="json",
    )
    assert ent_inact.status_code == 422
    assert ent_inact.json()["error"]["codigo"] == "UBICACION_INACTIVA"


@pytest.mark.django_db
def test_permisos_inventario_por_rol() -> None:
    admin = _usuario("adm_p", "adm_p@almacen.local", RolUsuario.ADMINISTRADOR)
    sup = _usuario("sup_p", "sup_p@almacen.local", RolUsuario.SUPERVISOR)
    op = _usuario("op_p", "op_p@almacen.local", RolUsuario.OPERARIO)

    c_admin = _cliente(admin.username)
    c_sup = _cliente(sup.username)
    c_op = _cliente(op.username)

    assert c_admin.post(
        "/api/v1/inventario/categorias/",
        {"nombre": "General", "codigo": "GEN"},
        format="json",
    ).status_code == 201

    assert c_sup.get("/api/v1/inventario/productos/").status_code == 200
    assert c_sup.get("/api/v1/inventario/resumen/").status_code == 200
    assert c_sup.get("/api/v1/dashboard/resumen/").status_code == 200
    assert (
        c_sup.post(
            "/api/v1/inventario/categorias/",
            {"nombre": "No", "codigo": "NO"},
            format="json",
        ).status_code
        == 403
    )

    assert c_op.get("/api/v1/inventario/productos/").status_code == 403
    assert c_op.get("/api/v1/inventario/existencias/").status_code == 403
    assert c_op.get("/api/v1/dashboard/resumen/").status_code == 200
    assert APIClient().get("/api/v1/inventario/productos/").status_code == 401


@pytest.mark.django_db(transaction=True)
def test_concurrencia_salida_select_for_update_impide_negativos() -> None:
    from uuid import UUID

    admin = _usuario("adm_conc", "adm_conc@almacen.local", RolUsuario.ADMINISTRADOR)
    c = _cliente(admin.username)
    _, _, u1, _ = _setup_almacen(c)
    cat = c.post(
        "/api/v1/inventario/categorias/",
        {"nombre": "Conc", "codigo": "CONC"},
        format="json",
    ).json()
    prod = c.post(
        "/api/v1/inventario/productos/",
        {"sku": "CONC-01", "nombre": "Item Concurrente", "categoria_id": cat["id"]},
        format="json",
    ).json()
    c.post(
        "/api/v1/inventario/movimientos/entrada/",
        {
            "producto_id": prod["id"],
            "ubicacion_destino_id": u1["id"],
            "cantidad": "10.000",
            "motivo": "Saldo inicial concurrencia",
        },
        format="json",
    )

    actor_dom = RepositorioUsuariosDjango().obtener_por_id(admin.id)

    def _intentar_retiro(_idx: int) -> str:
        close_old_connections()
        try:
            construir_movimiento_service().registrar_salida(
                dto=OperacionSalidaDTO(
                    producto_id=UUID(prod["id"]),
                    ubicacion_origen_id=UUID(u1["id"]),
                    cantidad=Decimal("7.000"),
                    motivo="Retiro concurrente",
                ),
                actor=actor_dom,
            )
            return "OK"
        except StockInsuficienteError:
            return "INSUFICIENTE"
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        resultados = sorted(pool.map(_intentar_retiro, [1, 2]))

    assert resultados == ["INSUFICIENTE", "OK"]
    existencias = c.get(f"/api/v1/inventario/ubicaciones/{u1['id']}/existencias/").json()
    assert Decimal(existencias[0]["cantidad_disponible"]) == Decimal("3.000")
