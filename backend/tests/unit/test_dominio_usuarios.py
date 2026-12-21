"""Pruebas unitarias puras de dominio para usuarios, roles y autorizacion (sin BD)."""

from uuid import uuid4

import pytest

from dominio.usuarios.entidades import Rol, RolUsuario, Usuario
from dominio.usuarios.excepciones import (
    AutoOperacionNoPermitidaError,
    EscalamientoPrivilegiosError,
    UsuarioInactivoError,
    ValidacionUsuarioError,
)
from dominio.usuarios.permisos import (
    MAPA_DEFINICIONES_ROLES,
    actor_puede_acceder_recurso_operario,
    actor_puede_consultar_usuario,
    actor_puede_gestionar_usuarios,
)


def _crear_rol(codigo: RolUsuario) -> Rol:
    definicion = MAPA_DEFINICIONES_ROLES[codigo.value]
    return Rol(
        codigo=codigo,
        nombre=definicion.nombre,
        descripcion=definicion.descripcion,
        permisos=definicion.permisos,
    )


def _crear_usuario(
    username: str = "usuario.demo",
    correo: str = "usuario@almacen.local",
    rol_codigo: RolUsuario = RolUsuario.OPERARIO,
    activo: bool = True,
) -> Usuario:
    return Usuario(
        username=username,
        nombres="Ana Maria",
        apellidos="Lopez Perez",
        correo=correo,
        telefono="+57 300 123 4567",
        rol=_crear_rol(rol_codigo),
        activo=activo,
    )


def test_usuario_normaliza_datos_y_valida_invariantes() -> None:
    usuario = _crear_usuario(username="  JPerez ", correo="  JPEREZ@Almacen.LOCAL ")
    assert usuario.username == "jperez"
    assert usuario.correo == "jperez@almacen.local"
    assert usuario.nombre_completo == "Ana Maria Lopez Perez"

    with pytest.raises(ValidacionUsuarioError):
        _crear_usuario(username="ab")

    with pytest.raises(ValidacionUsuarioError):
        _crear_usuario(correo="correo-invalido")


def test_usuario_inactivo_no_puede_iniciar_sesion() -> None:
    usuario = _crear_usuario(activo=False)
    with pytest.raises(UsuarioInactivoError):
        usuario.validar_inicio_sesion()


def test_desactivar_y_activar_impiden_auto_desactivacion() -> None:
    admin = _crear_usuario(username="admin1", rol_codigo=RolUsuario.ADMINISTRADOR)
    operario = _crear_usuario(username="oper1", correo="op1@almacen.local")

    with pytest.raises(AutoOperacionNoPermitidaError):
        admin.desactivar(actor_id=admin.id)

    operario.desactivar(actor_id=admin.id)
    assert operario.activo is False
    eventos_des = operario.extraer_eventos()
    assert any(ev.nombre == "usuario.desactivado" for ev in eventos_des)

    operario.activar(actor_id=admin.id)
    assert operario.activo is True
    eventos_act = operario.extraer_eventos()
    assert any(ev.nombre == "usuario.activado" for ev in eventos_act)


def test_asignar_rol_impide_escalamiento_y_auto_modificacion() -> None:
    admin = _crear_usuario(username="admin1", rol_codigo=RolUsuario.ADMINISTRADOR)
    supervisor = _crear_usuario(
        username="sup1", correo="sup1@almacen.local", rol_codigo=RolUsuario.SUPERVISOR
    )
    operario = _crear_usuario(
        username="op1", correo="op1@almacen.local", rol_codigo=RolUsuario.OPERARIO
    )
    rol_admin = _crear_rol(RolUsuario.ADMINISTRADOR)
    rol_supervisor = _crear_rol(RolUsuario.SUPERVISOR)

    with pytest.raises(EscalamientoPrivilegiosError):
        operario.asignar_rol(
            nuevo_rol=rol_admin,
            rol_actor=supervisor.rol_codigo,
            actor_id=supervisor.id,
        )

    with pytest.raises(EscalamientoPrivilegiosError):
        operario.asignar_rol(
            nuevo_rol=rol_admin,
            rol_actor=operario.rol_codigo,
            actor_id=operario.id,
        )

    with pytest.raises(AutoOperacionNoPermitidaError):
        admin.asignar_rol(
            nuevo_rol=rol_supervisor,
            rol_actor=admin.rol_codigo,
            actor_id=admin.id,
        )

    anterior = operario.asignar_rol(
        nuevo_rol=rol_supervisor,
        rol_actor=admin.rol_codigo,
        actor_id=admin.id,
    )
    assert anterior == RolUsuario.OPERARIO
    assert operario.rol_codigo == RolUsuario.SUPERVISOR


def test_reglas_aislamiento_entre_operarios_y_permisos_por_rol() -> None:
    op1_id = uuid4()
    op2_id = uuid4()
    admin_id = uuid4()

    assert actor_puede_gestionar_usuarios(RolUsuario.ADMINISTRADOR) is True
    assert actor_puede_gestionar_usuarios(RolUsuario.SUPERVISOR) is False
    assert actor_puede_gestionar_usuarios(RolUsuario.OPERARIO) is False

    assert actor_puede_consultar_usuario(RolUsuario.ADMINISTRADOR, admin_id, op1_id) is True
    assert actor_puede_consultar_usuario(RolUsuario.OPERARIO, op1_id, op1_id) is True
    assert actor_puede_consultar_usuario(RolUsuario.OPERARIO, op1_id, op2_id) is False
    assert actor_puede_consultar_usuario(RolUsuario.SUPERVISOR, uuid4(), op1_id) is False

    assert actor_puede_acceder_recurso_operario(RolUsuario.ADMINISTRADOR, admin_id, op1_id) is True
    assert actor_puede_acceder_recurso_operario(RolUsuario.SUPERVISOR, uuid4(), op1_id) is True
    assert actor_puede_acceder_recurso_operario(RolUsuario.OPERARIO, op1_id, op1_id) is True
    assert actor_puede_acceder_recurso_operario(RolUsuario.OPERARIO, op1_id, op2_id) is False
