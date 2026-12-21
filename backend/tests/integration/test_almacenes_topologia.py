"""Pruebas de integracion obligatorias de Fase 03 (almacenes, pasillos y ubicaciones)."""

from uuid import UUID

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.almacenes.servicios import UbicacionService
from dominio.almacenes.excepciones import RestriccionDesactivacionError
from dominio.usuarios.entidades import RolUsuario
from infraestructura.persistencia.almacenes_models import (
    AlmacenORM,
    PasilloORM,
    UbicacionORM,
)
from infraestructura.persistencia.almacenes_repositorios import (
    RepositorioAlmacenesDjango,
    RepositorioPasillosDjango,
    RepositorioUbicacionesDjango,
)
from infraestructura.persistencia.modelos_base import RegistroAuditoriaORM
from infraestructura.persistencia.usuarios_repositorios import RepositorioUsuariosDjango

PASSWORD_VALIDA = "SeguridadWMS#2026!"


def _crear_cuenta(username: str, correo: str, rol: RolUsuario):
    User = get_user_model()
    return User.objects.create_user(
        username=username,
        correo=correo,
        nombres="Usuario",
        apellidos="Pruebas",
        rol=rol,
        password=PASSWORD_VALIDA,
    )


def _cliente_autenticado(username: str) -> APIClient:
    cliente = APIClient()
    resp = cliente.post(
        "/api/v1/auth/token/",
        {"identificador": username, "password": PASSWORD_VALIDA},
        format="json",
    )
    assert resp.status_code == 200
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.json()['access']}")
    return cliente


@pytest.mark.django_db
def test_01_a_04_crud_almacen_duplicado_nombre_y_dimensiones() -> None:
    admin = _crear_cuenta("adm_alm1", "adm_alm1@almacen.local", RolUsuario.ADMINISTRADOR)
    cliente = _cliente_autenticado(admin.username)

    # 1. Crear almacen correctamente
    resp = cliente.post(
        "/api/v1/almacenes/",
        {
            "nombre": "Almacen Principal",
            "codigo": "alm01",
            "descripcion": "Centro de distribucion principal",
            "direccion": "Zona Industrial Km 4",
            "responsable": "Coordinacion Logistica",
            "num_pasillos": 5,
            "num_niveles": 4,
        },
        format="json",
    )
    assert resp.status_code == 201
    alm = resp.json()
    assert alm["codigo"] == "ALM01"
    assert alm["activo"] is True
    assert alm["num_pasillos"] == 5
    assert alm["num_niveles"] == 4

    # 2. Rechazar codigo duplicado (case-insensitive)
    resp_dup = cliente.post(
        "/api/v1/almacenes/",
        {
            "nombre": "Otro Almacen",
            "codigo": "ALM01",
            "num_pasillos": 3,
            "num_niveles": 2,
        },
        format="json",
    )
    assert resp_dup.status_code == 409
    assert resp_dup.json()["error"]["codigo"] == "ALMACEN_DUPLICADO"

    # 3. Rechazar nombre vacio
    resp_nom = cliente.post(
        "/api/v1/almacenes/",
        {
            "nombre": "   ",
            "codigo": "ALM02",
            "num_pasillos": 3,
            "num_niveles": 2,
        },
        format="json",
    )
    assert resp_nom.status_code == 400

    # 4. Rechazar dimensiones invalidas
    resp_dim = cliente.post(
        "/api/v1/almacenes/",
        {
            "nombre": "Almacen Invalido",
            "codigo": "ALM03",
            "num_pasillos": 0,
            "num_niveles": 2,
        },
        format="json",
    )
    assert resp_dim.status_code == 400

    resp_dim2 = cliente.post(
        "/api/v1/almacenes/",
        {
            "nombre": "Almacen Invalido",
            "codigo": "ALM04",
            "num_pasillos": 2,
            "num_niveles": 0,
        },
        format="json",
    )
    assert resp_dim2.status_code == 400


@pytest.mark.django_db
def test_05_y_06_crear_pasillo_y_rechazar_duplicado_en_mismo_almacen() -> None:
    admin = _crear_cuenta("adm_pas1", "adm_pas1@almacen.local", RolUsuario.ADMINISTRADOR)
    cliente = _cliente_autenticado(admin.username)

    alm1 = cliente.post(
        "/api/v1/almacenes/",
        {"nombre": "Sede A", "codigo": "ALM01", "num_pasillos": 4, "num_niveles": 3},
        format="json",
    ).json()
    alm2 = cliente.post(
        "/api/v1/almacenes/",
        {"nombre": "Sede B", "codigo": "ALM02", "num_pasillos": 4, "num_niveles": 3},
        format="json",
    ).json()

    resp_p1 = cliente.post(
        f"/api/v1/almacenes/{alm1['id']}/pasillos/",
        {"codigo": "p01", "nombre": "Pasillo Abarrotes", "orden_secuencia": 1},
        format="json",
    )
    assert resp_p1.status_code == 201
    assert resp_p1.json()["codigo"] == "P01"

    # Duplicado en el mismo almacen -> 409
    resp_dup = cliente.post(
        f"/api/v1/almacenes/{alm1['id']}/pasillos/",
        {"codigo": "P01", "nombre": "Duplicado", "orden_secuencia": 2},
        format="json",
    )
    assert resp_dup.status_code == 409
    assert resp_dup.json()["error"]["codigo"] == "PASILLO_DUPLICADO"

    # Mismo codigo en otro almacen SI esta permitido
    resp_otro = cliente.post(
        f"/api/v1/almacenes/{alm2['id']}/pasillos/",
        {"codigo": "P01", "nombre": "Pasillo Sede B", "orden_secuencia": 1},
        format="json",
    )
    assert resp_otro.status_code == 201


@pytest.mark.django_db
def test_07_a_11_ubicaciones_pertenencia_busqueda_y_filtros() -> None:
    admin = _crear_cuenta("adm_ubi1", "adm_ubi1@almacen.local", RolUsuario.ADMINISTRADOR)
    cliente = _cliente_autenticado(admin.username)

    alm1 = cliente.post(
        "/api/v1/almacenes/",
        {"nombre": "Almacen 1", "codigo": "ALM01", "num_pasillos": 4, "num_niveles": 3},
        format="json",
    ).json()
    alm2 = cliente.post(
        "/api/v1/almacenes/",
        {"nombre": "Almacen 2", "codigo": "ALM02", "num_pasillos": 4, "num_niveles": 3},
        format="json",
    ).json()

    pas1 = cliente.post(
        f"/api/v1/almacenes/{alm1['id']}/pasillos/",
        {"codigo": "P01", "nombre": "Pasillo 1", "orden_secuencia": 1},
        format="json",
    ).json()
    pas_alm2 = cliente.post(
        f"/api/v1/almacenes/{alm2['id']}/pasillos/",
        {"codigo": "P01", "nombre": "Pasillo 1 Alm2", "orden_secuencia": 1},
        format="json",
    ).json()

    # 7. Crear ubicacion con codigo autogenerado ALM01-P01-E01-N01
    resp_u1 = cliente.post(
        "/api/v1/ubicaciones/",
        {
            "almacen_id": alm1["id"],
            "pasillo_id": pas1["id"],
            "estante": "e01",
            "nivel": 1,
        },
        format="json",
    )
    assert resp_u1.status_code == 201
    u1 = resp_u1.json()
    assert u1["codigo_ubicacion"] == "ALM01-P01-E01-N01"
    assert u1["estado_inventario"] == "no_determinado"

    # Crear segunda ubicacion en estante E02 nivel 2
    resp_u2 = cliente.post(
        "/api/v1/ubicaciones/",
        {
            "almacen_id": alm1["id"],
            "pasillo_id": pas1["id"],
            "estante": "E02",
            "nivel": 2,
        },
        format="json",
    )
    assert resp_u2.status_code == 201

    # 8. Rechazar codigo duplicado
    resp_dup = cliente.post(
        "/api/v1/ubicaciones/",
        {
            "almacen_id": alm1["id"],
            "pasillo_id": pas1["id"],
            "estante": "E01",
            "nivel": 1,
        },
        format="json",
    )
    assert resp_dup.status_code == 409
    assert resp_dup.json()["error"]["codigo"] == "UBICACION_DUPLICADA"

    # 9. Impedir que ubicacion use pasillo de otro almacen
    resp_cross = cliente.post(
        "/api/v1/ubicaciones/",
        {
            "almacen_id": alm1["id"],
            "pasillo_id": pas_alm2["id"],
            "estante": "E03",
            "nivel": 1,
        },
        format="json",
    )
    assert resp_cross.status_code == 422
    assert resp_cross.json()["error"]["codigo"] == "INCONSISTENCIA_TOPOLOGIA"

    # Nivel excede num_niveles del almacen -> 422
    resp_niv = cliente.post(
        "/api/v1/ubicaciones/",
        {
            "almacen_id": alm1["id"],
            "pasillo_id": pas1["id"],
            "estante": "E01",
            "nivel": 5,
        },
        format="json",
    )
    assert resp_niv.status_code == 422

    # 10. Consultar ubicaciones por almacen y resumen
    resp_por_alm = cliente.get(f"/api/v1/almacenes/{alm1['id']}/ubicaciones/")
    assert resp_por_alm.status_code == 200
    assert resp_por_alm.json()["total"] == 2

    resp_resumen = cliente.get(f"/api/v1/almacenes/{alm1['id']}/resumen/")
    assert resp_resumen.status_code == 200
    assert resp_resumen.json()["ubicaciones_total"] == 2
    assert resp_resumen.json()["pasillos_total"] == 1
    assert resp_resumen.json()["estantes"] == ["E01", "E02"]
    assert resp_resumen.json()["niveles"] == [1, 2]

    # 11. Filtrar por pasillo, estante y nivel + buscar por codigo
    resp_filtro = cliente.get(
        f"/api/v1/ubicaciones/?almacen={alm1['id']}&pasillo={pas1['id']}&estante=E02&nivel=2"
    )
    assert resp_filtro.status_code == 200
    assert resp_filtro.json()["total"] == 1
    assert resp_filtro.json()["resultados"][0]["codigo_ubicacion"] == "ALM01-P01-E02-N02"

    resp_buscar = cliente.get("/api/v1/ubicaciones/buscar/?codigo=E01-N01")
    assert resp_buscar.status_code == 200
    assert len(resp_buscar.json()) == 1
    assert resp_buscar.json()[0]["codigo_ubicacion"] == "ALM01-P01-E01-N01"


@pytest.mark.django_db
def test_12_a_14_y_18_restricciones_desactivacion_auditoria_y_soft_delete() -> None:
    admin = _crear_cuenta("adm_res1", "adm_res1@almacen.local", RolUsuario.ADMINISTRADOR)
    cliente = _cliente_autenticado(admin.username)

    alm = cliente.post(
        "/api/v1/almacenes/",
        {"nombre": "Almacen Rest", "codigo": "ALM99", "num_pasillos": 2, "num_niveles": 2},
        format="json",
    ).json()
    pas = cliente.post(
        f"/api/v1/almacenes/{alm['id']}/pasillos/",
        {"codigo": "P01", "nombre": "Principal", "orden_secuencia": 1},
        format="json",
    ).json()
    ubic = cliente.post(
        "/api/v1/ubicaciones/",
        {"almacen_id": alm["id"], "pasillo_id": pas["id"], "estante": "E01", "nivel": 1},
        format="json",
    ).json()

    # 12. No desactivar almacen con pasillos/ubicaciones activas
    resp_des_alm = cliente.post(f"/api/v1/almacenes/{alm['id']}/desactivar/")
    assert resp_des_alm.status_code == 422
    assert resp_des_alm.json()["error"]["codigo"] == "RESTRICCION_DESACTIVACION"

    # 13. No desactivar pasillo con ubicaciones activas
    resp_des_pas = cliente.post(f"/api/v1/pasillos/{pas['id']}/desactivar/")
    assert resp_des_pas.status_code == 422
    assert resp_des_pas.json()["error"]["codigo"] == "RESTRICCION_DESACTIVACION"

    # 14. Contrato de puerto: impedir desactivar ubicacion con stock activo (Fase 04 hook)
    class _VerificadorConStock:
        def tiene_operaciones_activas_almacen(self, almacen_id):
            return True, "Operaciones activas simuladas en prueba."

        def tiene_stock_activo_pasillo(self, pasillo_id):
            return True, "Stock activo en pasillo simulado en prueba."

        def tiene_stock_activo_ubicacion(self, ubicacion_id):
            return True, "La ubicacion tiene stock activo."

    actor_dom = RepositorioUsuariosDjango().obtener_por_id(admin.id)
    servicio_ubic = UbicacionService(
        repo_ubicaciones=RepositorioUbicacionesDjango(),
        repo_almacenes=RepositorioAlmacenesDjango(),
        repo_pasillos=RepositorioPasillosDjango(),
        verificador_operaciones=_VerificadorConStock(),
    )
    with pytest.raises(RestriccionDesactivacionError):
        servicio_ubic.desactivar_ubicacion(
            ubicacion_id=UUID(ubic["id"]),
            actor=actor_dom,
        )

    # Desactivacion en orden correcto (ubicacion -> pasillo -> almacen) conserva historial
    assert cliente.post(f"/api/v1/ubicaciones/{ubic['id']}/desactivar/").status_code == 200
    assert cliente.post(f"/api/v1/pasillos/{pas['id']}/desactivar/").status_code == 200
    assert cliente.post(f"/api/v1/almacenes/{alm['id']}/desactivar/").status_code == 200

    # 18. Verificar auditoria y soft delete (registros preservados en PostgreSQL)
    assert AlmacenORM.todos_los_registros.filter(id=alm["id"], activo=False).exists()
    assert PasilloORM.todos_los_registros.filter(id=pas["id"], activo=False).exists()
    assert UbicacionORM.todos_los_registros.filter(id=ubic["id"], activo=False).exists()
    assert RegistroAuditoriaORM.objects.filter(
        entidad="Almacen",
        entidad_id=alm["id"],
        accion=RegistroAuditoriaORM.Accion.DESACTIVACION,
    ).exists()

    # Soft delete en repositorio
    repo_ubic = RepositorioUbicacionesDjango()
    assert repo_ubic.eliminar_logico(UUID(ubic["id"]), usuario_id=admin.id) is True
    assert repo_ubic.obtener_por_id(UUID(ubic["id"])) is None
    assert repo_ubic.obtener_por_id(UUID(ubic["id"]), incluir_eliminados=True) is not None


@pytest.mark.django_db
def test_15_a_17_permisos_admin_supervisor_y_operario() -> None:
    admin = _crear_cuenta("adm_perm", "adm_perm@almacen.local", RolUsuario.ADMINISTRADOR)
    sup = _crear_cuenta("sup_perm", "sup_perm@almacen.local", RolUsuario.SUPERVISOR)
    op = _crear_cuenta("op_perm", "op_perm@almacen.local", RolUsuario.OPERARIO)

    c_admin = _cliente_autenticado(admin.username)
    c_sup = _cliente_autenticado(sup.username)
    c_op = _cliente_autenticado(op.username)

    # 15. Admin crea y gestiona
    alm = c_admin.post(
        "/api/v1/almacenes/",
        {"nombre": "Sede Central", "codigo": "ALM10", "num_pasillos": 2, "num_niveles": 2},
        format="json",
    ).json()
    assert alm["codigo"] == "ALM10"

    # 16. Supervisor puede consultar, pero NO crear/editar/desactivar sin permiso explicito
    assert c_sup.get("/api/v1/almacenes/").status_code == 200
    assert c_sup.get(f"/api/v1/almacenes/{alm['id']}/pasillos/").status_code == 200
    assert c_sup.get("/api/v1/ubicaciones/").status_code == 200
    assert c_sup.get(f"/api/v1/almacenes/{alm['id']}/resumen/").status_code == 200
    assert (
        c_sup.post(
            "/api/v1/almacenes/",
            {"nombre": "No permitido", "codigo": "ALM11", "num_pasillos": 1, "num_niveles": 1},
            format="json",
        ).status_code
        == 403
    )
    assert (
        c_sup.patch(
            f"/api/v1/almacenes/{alm['id']}/",
            {"nombre": "Cambio no permitido"},
            format="json",
        ).status_code
        == 403
    )
    assert c_sup.post(f"/api/v1/almacenes/{alm['id']}/desactivar/").status_code == 403

    # 17. Operario no puede consultar ni administrar almacenes, pasillos ni ubicaciones
    assert c_op.get("/api/v1/almacenes/").status_code == 403
    assert c_op.get(f"/api/v1/almacenes/{alm['id']}/pasillos/").status_code == 403
    assert c_op.get("/api/v1/ubicaciones/").status_code == 403
    assert (
        c_op.post(
            "/api/v1/almacenes/",
            {"nombre": "Op", "codigo": "ALM12", "num_pasillos": 1, "num_niveles": 1},
            format="json",
        ).status_code
        == 403
    )
    # Anonimo -> 401
    assert APIClient().get("/api/v1/almacenes/").status_code == 401
