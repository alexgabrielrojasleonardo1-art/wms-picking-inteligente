"""Adaptadores de repositorio y auditoria ORM para usuarios y roles."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from django.db.models import Q
from django.utils import timezone

from dominio.shared.value_objects import Paginacion, ResultadoPaginado
from dominio.usuarios.entidades import Rol, RolUsuario, Usuario
from dominio.usuarios.puertos import FiltrosUsuarios

from .modelos_base import RegistroAuditoriaORM
from .usuarios_models import RolORM, UsuarioORM


def _mapear_rol_a_dominio(modelo: RolORM) -> Rol:
    return Rol(
        id=modelo.id,
        codigo=RolUsuario(modelo.codigo),
        nombre=modelo.nombre,
        descripcion=modelo.descripcion,
        permisos=tuple(modelo.permisos or ()),
        activo=modelo.activo,
        creado_en=modelo.creado_en,
        actualizado_en=modelo.actualizado_en,
        creado_por_id=modelo.creado_por_id,
        actualizado_por_id=modelo.actualizado_por_id,
        eliminado=modelo.eliminado,
        eliminado_en=modelo.eliminado_en,
        eliminado_por_id=modelo.eliminado_por_id,
    )


def _mapear_usuario_a_dominio(modelo: UsuarioORM) -> Usuario:
    return Usuario(
        id=modelo.id,
        username=modelo.username,
        nombres=modelo.nombres,
        apellidos=modelo.apellidos,
        correo=modelo.correo,
        telefono=modelo.telefono,
        rol=_mapear_rol_a_dominio(modelo.rol),
        activo=modelo.is_active,
        es_superusuario=modelo.is_superuser,
        ultimo_acceso=modelo.last_login,
        creado_en=modelo.creado_en,
        actualizado_en=modelo.actualizado_en,
        creado_por_id=modelo.creado_por_id,
        actualizado_por_id=modelo.actualizado_por_id,
        eliminado=modelo.eliminado,
        eliminado_en=modelo.eliminado_en,
        eliminado_por_id=modelo.eliminado_por_id,
    )


class RepositorioRolesDjango:
    """Implementacion Django ORM de RepositorioRolesPort."""

    def obtener_por_id(self, rol_id: UUID) -> Rol | None:
        instancia = RolORM.objects.filter(id=rol_id).first()
        return _mapear_rol_a_dominio(instancia) if instancia else None

    def obtener_por_codigo(self, codigo: RolUsuario) -> Rol | None:
        instancia = RolORM.objects.filter(codigo=codigo.value).first()
        return _mapear_rol_a_dominio(instancia) if instancia else None

    def listar(self) -> tuple[Rol, ...]:
        roles = RolORM.objects.order_by("codigo")
        return tuple(_mapear_rol_a_dominio(rol) for rol in roles)


class RepositorioUsuariosDjango:
    """Implementacion Django ORM de RepositorioUsuariosPort."""

    def _base_qs(self, incluir_eliminados: bool = False):
        manager = (
            UsuarioORM.todos_los_registros if incluir_eliminados else UsuarioORM.objects
        )
        return manager.select_related("rol")

    def obtener_por_id(
        self, usuario_id: UUID, incluir_eliminados: bool = False
    ) -> Usuario | None:
        instancia = self._base_qs(incluir_eliminados).filter(id=usuario_id).first()
        return _mapear_usuario_a_dominio(instancia) if instancia else None

    def obtener_por_username(
        self, username: str, incluir_eliminados: bool = False
    ) -> Usuario | None:
        instancia = (
            self._base_qs(incluir_eliminados)
            .filter(username__iexact=username.strip())
            .first()
        )
        return _mapear_usuario_a_dominio(instancia) if instancia else None

    def obtener_por_correo(
        self, correo: str, incluir_eliminados: bool = False
    ) -> Usuario | None:
        instancia = (
            self._base_qs(incluir_eliminados)
            .filter(correo__iexact=correo.strip())
            .first()
        )
        return _mapear_usuario_a_dominio(instancia) if instancia else None

    def obtener_por_identificador(
        self, identificador: str, incluir_eliminados: bool = False
    ) -> Usuario | None:
        valor = identificador.strip()
        instancia = (
            self._base_qs(incluir_eliminados)
            .filter(Q(username__iexact=valor) | Q(correo__iexact=valor))
            .first()
        )
        return _mapear_usuario_a_dominio(instancia) if instancia else None

    def listar_paginado(
        self, filtros: FiltrosUsuarios, paginacion: Paginacion
    ) -> ResultadoPaginado[Usuario]:
        qs = self._base_qs(incluir_eliminados=filtros.incluir_eliminados)

        if filtros.busqueda:
            termino = filtros.busqueda.strip()
            qs = qs.filter(
                Q(username__icontains=termino)
                | Q(nombres__icontains=termino)
                | Q(apellidos__icontains=termino)
                | Q(correo__icontains=termino)
            )
        if filtros.nombre:
            termino_nombre = filtros.nombre.strip()
            qs = qs.filter(
                Q(nombres__icontains=termino_nombre)
                | Q(apellidos__icontains=termino_nombre)
                | Q(username__icontains=termino_nombre)
            )
        if filtros.correo:
            qs = qs.filter(correo__icontains=filtros.correo.strip())
        if filtros.rol_codigo is not None:
            qs = qs.filter(rol__codigo=filtros.rol_codigo.value)
        if filtros.activo is not None:
            qs = qs.filter(is_active=filtros.activo)

        total = qs.count()
        filas = qs.order_by("-creado_en")[
            paginacion.desplazamiento : paginacion.desplazamiento
            + paginacion.tamano_pagina
        ]
        items = tuple(_mapear_usuario_a_dominio(fila) for fila in filas)
        return ResultadoPaginado(
            items=items,
            total=total,
            pagina=paginacion.pagina,
            tamano_pagina=paginacion.tamano_pagina,
        )

    def existe_username(
        self, username: str, excluir_id: UUID | None = None
    ) -> bool:
        qs = UsuarioORM.todos_los_registros.filter(username__iexact=username.strip())
        if excluir_id is not None:
            qs = qs.exclude(id=excluir_id)
        return qs.exists()

    def existe_correo(
        self, correo: str, excluir_id: UUID | None = None
    ) -> bool:
        qs = UsuarioORM.todos_los_registros.filter(correo__iexact=correo.strip())
        if excluir_id is not None:
            qs = qs.exclude(id=excluir_id)
        return qs.exists()

    def contar_administradores_activos(self) -> int:
        return UsuarioORM.objects.filter(
            rol__codigo=RolUsuario.ADMINISTRADOR.value,
            is_active=True,
        ).count()

    def guardar(
        self, usuario: Usuario, password_plana: str | None = None
    ) -> Usuario:
        instancia = (
            UsuarioORM.todos_los_registros.select_related("rol")
            .filter(id=usuario.id)
            .first()
        )
        if instancia is None:
            instancia = UsuarioORM(id=usuario.id)

        rol_orm = RolORM.objects.get(id=usuario.rol.id)
        instancia.username = usuario.username
        instancia.nombres = usuario.nombres
        instancia.apellidos = usuario.apellidos
        instancia.correo = usuario.correo
        instancia.telefono = usuario.telefono
        instancia.rol = rol_orm
        instancia.is_active = usuario.activo
        instancia.is_superuser = usuario.es_superusuario
        instancia.is_staff = usuario.es_superusuario or (
            usuario.rol.codigo == RolUsuario.ADMINISTRADOR and instancia.is_staff
        )
        instancia.creado_por_id = usuario.creado_por_id
        instancia.actualizado_por_id = usuario.actualizado_por_id
        instancia.eliminado = usuario.eliminado
        instancia.eliminado_en = usuario.eliminado_en
        instancia.eliminado_por_id = usuario.eliminado_por_id

        if password_plana is not None:
            instancia.set_password(password_plana)

        instancia.save()
        return _mapear_usuario_a_dominio(instancia)

    def actualizar_ultimo_acceso(self, usuario_id: UUID) -> None:
        UsuarioORM.objects.filter(id=usuario_id).update(last_login=timezone.now())


class RegistradorAuditoriaDjango:
    """Adaptador ORM para persistir eventos de auditoria sin datos sensibles."""

    def registrar(
        self,
        *,
        entidad: str,
        entidad_id: UUID,
        accion: str,
        actor_id: UUID | None = None,
        datos_anteriores: dict[str, Any] | None = None,
        datos_nuevos: dict[str, Any] | None = None,
        ip_origen: str | None = None,
    ) -> None:
        RegistroAuditoriaORM.registrar(
            entidad=entidad,
            entidad_id=entidad_id,
            accion=accion,
            actor_id=actor_id,
            datos_anteriores=datos_anteriores or {},
            datos_nuevos=datos_nuevos or {},
            ip_origen=ip_origen,
        )
