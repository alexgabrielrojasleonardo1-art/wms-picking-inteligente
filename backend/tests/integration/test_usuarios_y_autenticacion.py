"""Pruebas de integracion obligatorias de Fase 02 (usuarios, roles, JWT y permisos)."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from dominio.usuarios.entidades import RolUsuario
from infraestructura.persistencia.modelos_base import RegistroAuditoriaORM
from infraestructura.persistencia.usuarios_models import RolORM
from interfaces.api.permisos import EsPropietarioOperarioOSupervisor

PASSWORD_VALIDA = "SeguridadWMS#2026!"


def _crear_cuenta(
    *,
    username: str,
    correo: str,
    rol: RolUsuario,
    nombres: str = "Carlos",
    apellidos: str = "Mendoza",
    activo: bool = True,
    password: str = PASSWORD_VALIDA,
):
    User = get_user_model()
    return User.objects.create_user(
        username=username,
        correo=correo,
        nombres=nombres,
        apellidos=apellidos,
        rol=rol,
        password=password,
        is_active=activo,
    )


def _autenticar(cliente: APIClient, identificador: str, password: str = PASSWORD_VALIDA) -> dict:
    resp = cliente.post(
        "/api/v1/auth/token/",
        {"identificador": identificador, "password": password},
        format="json",
    )
    assert resp.status_code == 200, resp.content
    tokens = resp.json()
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    return tokens


@pytest.mark.django_db
def test_01_admin_crea_usuario_correctamente_y_no_expone_password() -> None:
    admin = _crear_cuenta(
        username="admin_cfg",
        correo="admin_cfg@almacen.local",
        rol=RolUsuario.ADMINISTRADOR,
    )
    cliente = APIClient()
    _autenticar(cliente, admin.username)

    resp = cliente.post(
        "/api/v1/usuarios/",
        {
            "username": "nuevo.op",
            "nombres": "Laura",
            "apellidos": "Gomez",
            "correo": "laura.gomez@almacen.local",
            "telefono": "+57 301 555 0101",
            "rol_codigo": "OPERARIO",
            "password": PASSWORD_VALIDA,
        },
        format="json",
    )
    assert resp.status_code == 201
    cuerpo = resp.json()
    assert cuerpo["username"] == "nuevo.op"
    assert cuerpo["correo"] == "laura.gomez@almacen.local"
    assert cuerpo["rol"]["codigo"] == "OPERARIO"
    assert cuerpo["activo"] is True
    assert "password" not in cuerpo
    assert RegistroAuditoriaORM.objects.filter(
        entidad="Usuario",
        entidad_id=cuerpo["id"],
        accion=RegistroAuditoriaORM.Accion.CREACION,
    ).exists()


@pytest.mark.django_db
def test_02_impedir_correos_duplicados() -> None:
    admin = _crear_cuenta(
        username="admin_dup1",
        correo="admin_dup1@almacen.local",
        rol=RolUsuario.ADMINISTRADOR,
    )
    _crear_cuenta(
        username="existente1",
        correo="duplicado@almacen.local",
        rol=RolUsuario.OPERARIO,
    )
    cliente = APIClient()
    _autenticar(cliente, admin.username)

    resp = cliente.post(
        "/api/v1/usuarios/",
        {
            "username": "otro_user",
            "nombres": "Mario",
            "apellidos": "Ruiz",
            "correo": "DUPLICADO@almacen.local",
            "rol_codigo": "OPERARIO",
            "password": PASSWORD_VALIDA,
        },
        format="json",
    )
    assert resp.status_code == 409
    assert resp.json()["error"]["codigo"] == "CORREO_DUPLICADO"


@pytest.mark.django_db
def test_03_impedir_nombres_de_usuario_duplicados() -> None:
    admin = _crear_cuenta(
        username="admin_dup2",
        correo="admin_dup2@almacen.local",
        rol=RolUsuario.ADMINISTRADOR,
    )
    _crear_cuenta(
        username="operario_unico",
        correo="unico@almacen.local",
        rol=RolUsuario.OPERARIO,
    )
    cliente = APIClient()
    _autenticar(cliente, admin.username)

    resp = cliente.post(
        "/api/v1/usuarios/",
        {
            "username": "OPERARIO_UNICO",
            "nombres": "Mario",
            "apellidos": "Ruiz",
            "correo": "otro@almacen.local",
            "rol_codigo": "OPERARIO",
            "password": PASSWORD_VALIDA,
        },
        format="json",
    )
    assert resp.status_code == 409
    assert resp.json()["error"]["codigo"] == "USERNAME_DUPLICADO"


@pytest.mark.django_db
def test_04_inicio_sesion_correcto_por_usuario_y_correo_con_cookie_httponly() -> None:
    _crear_cuenta(
        username="sup_login",
        correo="sup_login@almacen.local",
        rol=RolUsuario.SUPERVISOR,
    )
    cliente = APIClient()

    # Modo cookie (como lo usa el navegador React): no expone refresh en JSON
    resp_cookie = cliente.post(
        "/api/v1/auth/token/",
        {"identificador": "sup_login@almacen.local", "password": PASSWORD_VALIDA},
        format="json",
        HTTP_X_AUTH_TRANSPORT="cookie",
    )
    assert resp_cookie.status_code == 200
    datos_cookie = resp_cookie.json()
    assert "access" in datos_cookie
    assert "refresh" not in datos_cookie
    assert "picking_refresh_token" in resp_cookie.cookies
    assert resp_cookie.cookies["picking_refresh_token"]["httponly"] is True
    assert datos_cookie["usuario"]["rol"]["codigo"] == "SUPERVISOR"


@pytest.mark.django_db
def test_05_inicio_sesion_contrasena_incorrecta() -> None:
    _crear_cuenta(
        username="user_badpass",
        correo="badpass@almacen.local",
        rol=RolUsuario.OPERARIO,
    )
    cliente = APIClient()
    resp = cliente.post(
        "/api/v1/auth/token/",
        {"identificador": "user_badpass", "password": "IncorrectaPassword123!"},
        format="json",
    )
    assert resp.status_code == 401
    assert resp.json()["error"]["codigo"] == "CREDENCIALES_INVALIDAS"


@pytest.mark.django_db
def test_06_bloqueo_usuarios_inactivos_login_y_refresh() -> None:
    admin = _crear_cuenta(
        username="admin_inact",
        correo="admin_inact@almacen.local",
        rol=RolUsuario.ADMINISTRADOR,
    )
    operario = _crear_cuenta(
        username="op_inact",
        correo="op_inact@almacen.local",
        rol=RolUsuario.OPERARIO,
        activo=True,
    )
    cliente_op = APIClient()
    tokens_op = _autenticar(cliente_op, operario.username)

    cliente_admin = APIClient()
    _autenticar(cliente_admin, admin.username)
    resp_desactivar = cliente_admin.post(f"/api/v1/usuarios/{operario.id}/desactivar/")
    assert resp_desactivar.status_code == 200
    assert resp_desactivar.json()["activo"] is False

    # Login bloqueado
    resp_login = APIClient().post(
        "/api/v1/auth/token/",
        {"identificador": operario.username, "password": PASSWORD_VALIDA},
        format="json",
    )
    assert resp_login.status_code == 403
    assert resp_login.json()["error"]["codigo"] == "USUARIO_INACTIVO"

    # Refresh bloqueado para cuenta desactivada
    resp_refresh = APIClient().post(
        "/api/v1/auth/token/refresh/",
        {"refresh": tokens_op["refresh"]},
        format="json",
    )
    assert resp_refresh.status_code == 401

    # Reactivar restaura acceso
    resp_activar = cliente_admin.post(f"/api/v1/usuarios/{operario.id}/activar/")
    assert resp_activar.status_code == 200
    assert resp_activar.json()["activo"] is True
    resp_login2 = APIClient().post(
        "/api/v1/auth/token/",
        {"identificador": operario.username, "password": PASSWORD_VALIDA},
        format="json",
    )
    assert resp_login2.status_code == 200


@pytest.mark.django_db
def test_07_y_08_renovacion_rotacion_y_cierre_sesion_blacklist() -> None:
    _crear_cuenta(
        username="op_tokens",
        correo="op_tokens@almacen.local",
        rol=RolUsuario.OPERARIO,
    )
    cliente = APIClient()
    tokens = _autenticar(cliente, "op_tokens")
    refresh_inicial = tokens["refresh"]

    # Renovacion emite nuevo par y revoca el anterior
    resp_refresh = cliente.post(
        "/api/v1/auth/token/refresh/",
        {"refresh": refresh_inicial},
        format="json",
    )
    assert resp_refresh.status_code == 200
    refresh_rotado = resp_refresh.json()["refresh"]
    assert refresh_rotado != refresh_inicial

    # Reutilizar refresh anterior debe fallar (blacklist)
    resp_reuso = cliente.post(
        "/api/v1/auth/token/refresh/",
        {"refresh": refresh_inicial},
        format="json",
    )
    assert resp_reuso.status_code == 401

    # Logout revoca refresh rotado y limpia cookie
    resp_logout = cliente.post(
        "/api/v1/auth/logout/",
        {"refresh": refresh_rotado},
        format="json",
    )
    assert resp_logout.status_code == 200

    # Intentar renovar despues de logout debe fallar
    resp_post_logout = cliente.post(
        "/api/v1/auth/token/refresh/",
        {"refresh": refresh_rotado},
        format="json",
    )
    assert resp_post_logout.status_code == 401


@pytest.mark.django_db
def test_09_acceso_autorizado_administrador_filtros_y_roles() -> None:
    admin = _crear_cuenta(
        username="admin_full",
        correo="admin_full@almacen.local",
        rol=RolUsuario.ADMINISTRADOR,
    )
    sup = _crear_cuenta(
        username="sup_filtro",
        correo="sup_filtro@almacen.local",
        nombres="Beatriz",
        apellidos="Salazar",
        rol=RolUsuario.SUPERVISOR,
    )
    _crear_cuenta(
        username="op_filtro",
        correo="op_filtro@almacen.local",
        rol=RolUsuario.OPERARIO,
    )

    cliente = APIClient()
    _autenticar(cliente, admin.username)

    resp_me = cliente.get("/api/v1/auth/me/")
    assert resp_me.status_code == 200
    assert resp_me.json()["rol"]["codigo"] == "ADMINISTRADOR"

    resp_list = cliente.get("/api/v1/usuarios/?rol=SUPERVISOR&estado=activo")
    assert resp_list.status_code == 200
    assert resp_list.json()["total"] == 1
    assert resp_list.json()["resultados"][0]["username"] == sup.username

    resp_patch = cliente.patch(
        f"/api/v1/usuarios/{sup.id}/",
        {"nombres": "Beatriz Elena", "telefono": "+57 320 000 1122"},
        format="json",
    )
    assert resp_patch.status_code == 200
    assert resp_patch.json()["nombres"] == "Beatriz Elena"

    resp_roles = cliente.get("/api/v1/roles/")
    assert resp_roles.status_code == 200
    assert {r["codigo"] for r in resp_roles.json()} == {
        "ADMINISTRADOR",
        "SUPERVISOR",
        "OPERARIO",
    }

    rol_op = RolORM.objects.get(codigo=RolUsuario.OPERARIO.value)
    resp_rol_det = cliente.get(f"/api/v1/roles/{rol_op.id}/")
    assert resp_rol_det.status_code == 200
    assert resp_rol_det.json()["codigo"] == "OPERARIO"


@pytest.mark.django_db
def test_10_restricciones_del_supervisor() -> None:
    sup = _crear_cuenta(
        username="sup_rest",
        correo="sup_rest@almacen.local",
        rol=RolUsuario.SUPERVISOR,
    )
    admin = _crear_cuenta(
        username="admin_obj",
        correo="admin_obj@almacen.local",
        rol=RolUsuario.ADMINISTRADOR,
    )
    cliente = APIClient()
    _autenticar(cliente, sup.username)

    assert cliente.get("/api/v1/auth/me/").status_code == 200
    assert cliente.get(f"/api/v1/usuarios/{sup.id}/").status_code == 200
    assert cliente.get("/api/v1/usuarios/").status_code == 403
    assert cliente.get("/api/v1/roles/").status_code == 403
    assert cliente.get(f"/api/v1/usuarios/{admin.id}/").status_code == 403
    assert (
        cliente.post(
            "/api/v1/usuarios/",
            {
                "username": "no_admin",
                "nombres": "Intento",
                "apellidos": "Supervisor",
                "correo": "noadmin@almacen.local",
                "rol_codigo": "ADMINISTRADOR",
                "password": PASSWORD_VALIDA,
            },
            format="json",
        ).status_code
        == 403
    )
    assert (
        cliente.patch(
            f"/api/v1/usuarios/{admin.id}/rol/",
            {"rol_codigo": "OPERARIO"},
            format="json",
        ).status_code
        == 403
    )


@pytest.mark.django_db
def test_11_y_14_restricciones_operario_y_aislamiento_entre_operarios() -> None:
    op1 = _crear_cuenta(
        username="op_uno",
        correo="op_uno@almacen.local",
        rol=RolUsuario.OPERARIO,
    )
    op2 = _crear_cuenta(
        username="op_dos",
        correo="op_dos@almacen.local",
        rol=RolUsuario.OPERARIO,
    )
    cliente = APIClient()
    _autenticar(cliente, op1.username)

    assert cliente.get("/api/v1/auth/me/").status_code == 200
    assert cliente.get(f"/api/v1/usuarios/{op1.id}/").status_code == 200
    # Aislamiento estricto: no puede consultar otro operario ni listados
    assert cliente.get(f"/api/v1/usuarios/{op2.id}/").status_code == 403
    assert cliente.get("/api/v1/usuarios/").status_code == 403
    assert cliente.get("/api/v1/roles/").status_code == 403
    assert cliente.post(f"/api/v1/usuarios/{op2.id}/desactivar/").status_code == 403

    # Permiso reutilizable para futuros recursos de picking por operario
    permiso = EsPropietarioOperarioOSupervisor()
    req_op1 = SimpleNamespace(user=op1)
    assert permiso.has_object_permission(req_op1, MagicMock(), SimpleNamespace(operario_id=op1.id)) is True
    assert permiso.has_object_permission(req_op1, MagicMock(), SimpleNamespace(operario_id=op2.id)) is False


@pytest.mark.django_db
def test_12_proteccion_endpoints_sin_autenticacion() -> None:
    anon = APIClient()
    assert anon.get("/api/v1/auth/me/").status_code == 401
    assert anon.get("/api/v1/usuarios/").status_code == 401
    assert anon.post("/api/v1/usuarios/", {}, format="json").status_code == 401
    assert anon.get("/api/v1/roles/").status_code == 401


@pytest.mark.django_db
def test_13_prevencion_escalamiento_privilegios_y_ultimo_admin() -> None:
    admin = _crear_cuenta(
        username="unico_admin",
        correo="unico_admin@almacen.local",
        rol=RolUsuario.ADMINISTRADOR,
    )
    op = _crear_cuenta(
        username="op_escala",
        correo="op_escala@almacen.local",
        rol=RolUsuario.OPERARIO,
    )

    # Operario intenta auto-asignarse rol ADMINISTRADOR
    cliente_op = APIClient()
    _autenticar(cliente_op, op.username)
    assert (
        cliente_op.patch(
            f"/api/v1/usuarios/{op.id}/rol/",
            {"rol_codigo": "ADMINISTRADOR"},
            format="json",
        ).status_code
        == 403
    )

    # Administrador no puede cambiar rol via PATCH /usuarios/{id}/
    cliente_admin = APIClient()
    _autenticar(cliente_admin, admin.username)
    resp_bypass = cliente_admin.patch(
        f"/api/v1/usuarios/{op.id}/",
        {"rol_codigo": "ADMINISTRADOR"},
        format="json",
    )
    assert resp_bypass.status_code == 400

    # Administrador no puede desactivarse ni cambiarse el propio rol
    assert cliente_admin.post(f"/api/v1/usuarios/{admin.id}/desactivar/").status_code == 422
    assert (
        cliente_admin.patch(
            f"/api/v1/usuarios/{admin.id}/rol/",
            {"rol_codigo": "OPERARIO"},
            format="json",
        ).status_code
        == 422
    )

    # Cambio de rol legitimo a otro usuario si se audita
    resp_ok = cliente_admin.patch(
        f"/api/v1/usuarios/{op.id}/rol/",
        {"rol_codigo": "SUPERVISOR"},
        format="json",
    )
    assert resp_ok.status_code == 200
    assert resp_ok.json()["rol"]["codigo"] == "SUPERVISOR"
    assert RegistroAuditoriaORM.objects.filter(
        entidad="Usuario",
        entidad_id=op.id,
        accion=RegistroAuditoriaORM.Accion.CAMBIO_ROL,
    ).exists()
