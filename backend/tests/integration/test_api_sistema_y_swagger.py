"""Pruebas de integracion para API REST, PostgreSQL, Swagger, JWT y auditoria."""

from unittest.mock import MagicMock, patch
from uuid import uuid4

from django.contrib.auth import get_user_model
import pytest
from rest_framework.test import APIClient

from dominio.shared.excepciones import EntidadNoEncontradaError, ReglaNegocioError
from dominio.shared.salud import EstadoServicio
from infraestructura.persistencia.modelos_base import RegistroAuditoriaORM
from interfaces.api.excepciones import manejador_excepciones_api


@pytest.mark.django_db
def test_endpoint_salud_sistema_responde_con_dependencias() -> None:
    cliente = APIClient()
    with (
        patch(
            "interfaces.api.v1.sistema.views.VerificadorRedisAdapter.verificar",
            return_value=(EstadoServicio.OPERATIVO, "PING PONG correcto"),
        ),
        patch(
            "interfaces.api.v1.sistema.views.VerificadorCeleryAdapter.verificar",
            return_value=(EstadoServicio.OPERATIVO, "1 worker(s) activo(s)"),
        ),
    ):
        respuesta = cliente.get("/api/v1/sistema/salud/")

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "operativo"
    nombres = {dep["nombre"]: dep["estado"] for dep in cuerpo["dependencias"]}
    assert nombres["postgresql"] == "operativo"
    assert nombres["redis"] == "operativo"
    assert nombres["celery_worker"] == "operativo"


def test_endpoint_modulos_retorna_ocho_modulos_base() -> None:
    cliente = APIClient()
    respuesta = cliente.get("/api/v1/sistema/modulos/")

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["total"] == 8
    claves = [mod["clave"] for mod in cuerpo["modulos"]]
    assert claves == [
        "usuarios",
        "almacenes",
        "inventario",
        "ordenes",
        "picking",
        "operarios",
        "indicadores",
        "reportes",
    ]


@pytest.mark.django_db
def test_swagger_y_esquema_openapi_disponibles() -> None:
    cliente = APIClient()
    esquema = cliente.get("/api/schema/")
    docs = cliente.get("/api/docs/")

    assert esquema.status_code == 200
    assert docs.status_code == 200


@pytest.mark.django_db
def test_autenticacion_simplejwt_emite_y_verifica_tokens() -> None:
    from dominio.usuarios.entidades import RolUsuario

    User = get_user_model()
    usuario = User.objects.create_user(
        username="admin_pruebas",
        correo="admin@almacen.local",
        nombres="Admin",
        apellidos="Pruebas",
        rol=RolUsuario.ADMINISTRADOR,
        password="ClaveSeguraPruebas2026!",
    )
    assert usuario.is_active

    cliente = APIClient()
    login_resp = cliente.post(
        "/api/v1/auth/token/",
        {"username": "admin_pruebas", "password": "ClaveSeguraPruebas2026!"},
        format="json",
    )
    assert login_resp.status_code == 200
    tokens = login_resp.json()
    assert "access" in tokens
    assert "refresh" in tokens

    verify_resp = cliente.post(
        "/api/v1/auth/token/verify/",
        {"token": tokens["access"]},
        format="json",
    )
    assert verify_resp.status_code == 200
    assert verify_resp.json()["valido"] is True


@pytest.mark.django_db
def test_registro_auditoria_orm_persiste_traza() -> None:
    entidad_id = uuid4()
    actor_id = uuid4()
    registro = RegistroAuditoriaORM.registrar(
        entidad="Almacen",
        entidad_id=entidad_id,
        accion=RegistroAuditoriaORM.Accion.CREACION,
        actor_id=actor_id,
        datos_nuevos={"codigo": "ALM-01"},
    )
    assert RegistroAuditoriaORM.objects.filter(id=registro.id, entidad="Almacen").exists()


def test_manejador_excepciones_traduce_errores_de_dominio() -> None:
    resp_404 = manejador_excepciones_api(
        EntidadNoEncontradaError("No existe la orden."), MagicMock()
    )
    assert resp_404 is not None
    assert resp_404.status_code == 404
    assert resp_404.data["error"]["codigo"] == "ENTIDAD_NO_ENCONTRADA"

    resp_422 = manejador_excepciones_api(
        ReglaNegocioError("Stock insuficiente."), MagicMock()
    )
    assert resp_422 is not None
    assert resp_422.status_code == 422
    assert resp_422.data["error"]["codigo"] == "REGLA_NEGOCIO"
