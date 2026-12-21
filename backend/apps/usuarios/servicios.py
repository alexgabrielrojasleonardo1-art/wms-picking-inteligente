"""Servicios de aplicacion del modulo de usuarios, roles y autenticacion."""

from __future__ import annotations

from uuid import UUID

from apps.shared.servicios import ServicioAplicacionBase
from dominio.shared.eventos import EventoDominio, PublicadorEventosPort
from dominio.shared.unidad_trabajo import UnidadTrabajoPort
from dominio.shared.value_objects import Paginacion, ResultadoPaginado
from dominio.usuarios.entidades import (
    RolUsuario,
    Usuario,
    normalizar_correo,
    normalizar_username,
)
from dominio.usuarios.excepciones import (
    CredencialesInvalidasError,
    EscalamientoPrivilegiosError,
    RolNoEncontradoError,
    UltimoAdministradorError,
    UsuarioDuplicadoError,
    UsuarioNoEncontradoError,
    ValidacionUsuarioError,
)
from dominio.usuarios.permisos import (
    actor_puede_consultar_usuario,
    actor_puede_gestionar_usuarios,
)
from dominio.usuarios.puertos import (
    FiltrosUsuarios,
    ProveedorTokensPort,
    RegistradorAuditoriaPort,
    RepositorioRolesPort,
    RepositorioUsuariosPort,
    VerificadorCredencialesPort,
)

from .dtos import (
    ActualizarUsuarioDTO,
    CrearUsuarioDTO,
    ResultadoLoginDTO,
    ResultadoRenovacionDTO,
    RolDTO,
    UsuarioDTO,
    _NO_SUMINISTRADO,
)


def _exigir_administrador(actor: Usuario) -> None:
    if not actor_puede_gestionar_usuarios(actor.rol_codigo):
        raise EscalamientoPrivilegiosError(
            "No cuentas con permisos de administrador para realizar esta operacion."
        )


def _snapshot_usuario(usuario: Usuario) -> dict[str, object]:
    """Instantanea segura para auditoria (sin contrasenas ni hashes)."""
    return {
        "username": usuario.username,
        "nombres": usuario.nombres,
        "apellidos": usuario.apellidos,
        "correo": usuario.correo,
        "telefono": usuario.telefono,
        "rol": usuario.rol.codigo.value,
        "activo": usuario.activo,
    }


class RolService(ServicioAplicacionBase):
    """Casos de uso de consulta y asignacion controlada de roles."""

    def __init__(
        self,
        *,
        repo_roles: RepositorioRolesPort,
        repo_usuarios: RepositorioUsuariosPort,
        registrador_auditoria: RegistradorAuditoriaPort | None = None,
        unidad_trabajo: UnidadTrabajoPort | None = None,
        publicador_eventos: PublicadorEventosPort | None = None,
    ) -> None:
        super().__init__(
            unidad_trabajo=unidad_trabajo,
            publicador_eventos=publicador_eventos,
        )
        self._repo_roles = repo_roles
        self._repo_usuarios = repo_usuarios
        self._auditoria = registrador_auditoria

    def listar_roles(self, *, actor: Usuario) -> tuple[RolDTO, ...]:
        _exigir_administrador(actor)
        return tuple(RolDTO.desde_entidad(rol) for rol in self._repo_roles.listar())

    def obtener_rol(self, *, rol_id: UUID, actor: Usuario) -> RolDTO:
        _exigir_administrador(actor)
        rol = self._repo_roles.obtener_por_id(rol_id)
        if rol is None:
            raise RolNoEncontradoError("El rol solicitado no existe.")
        return RolDTO.desde_entidad(rol)

    def asignar_rol(
        self,
        *,
        usuario_id: UUID,
        actor: Usuario,
        rol_id: UUID | None = None,
        rol_codigo: RolUsuario | None = None,
        ip_origen: str | None = None,
    ) -> UsuarioDTO:
        _exigir_administrador(actor)
        if rol_id is None and rol_codigo is None:
            raise ValidacionUsuarioError(
                "Debes especificar el rol por rol_id o rol_codigo."
            )

        usuario = self._repo_usuarios.obtener_por_id(usuario_id)
        if usuario is None:
            raise UsuarioNoEncontradoError("El usuario solicitado no existe.")

        nuevo_rol = (
            self._repo_roles.obtener_por_id(rol_id)
            if rol_id is not None
            else self._repo_roles.obtener_por_codigo(rol_codigo)  # type: ignore[arg-type]
        )
        if nuevo_rol is None:
            raise RolNoEncontradoError("El rol especificado no existe.")

        if (
            usuario.rol_codigo == RolUsuario.ADMINISTRADOR
            and nuevo_rol.codigo != RolUsuario.ADMINISTRADOR
            and usuario.activo
            and self._repo_usuarios.contar_administradores_activos() <= 1
        ):
            raise UltimoAdministradorError(
                "No es posible retirar el rol de administrador al unico administrador activo."
            )

        anterior = _snapshot_usuario(usuario)
        usuario.asignar_rol(
            nuevo_rol=nuevo_rol,
            rol_actor=actor.rol_codigo,
            actor_id=actor.id,
        )

        def _persistir() -> Usuario:
            guardado = self._repo_usuarios.guardar(usuario)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Usuario",
                    entidad_id=guardado.id,
                    accion="CAMBIO_ROL",
                    actor_id=actor.id,
                    datos_anteriores=anterior,
                    datos_nuevos=_snapshot_usuario(guardado),
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _persistir()
        else:
            guardado = _persistir()

        self._publicar_eventos_entidad(usuario)
        return UsuarioDTO.desde_entidad(guardado)


class UsuarioService(ServicioAplicacionBase):
    """Casos de uso de gestion administrativa y consulta controlada de usuarios."""

    def __init__(
        self,
        *,
        repo_usuarios: RepositorioUsuariosPort,
        repo_roles: RepositorioRolesPort,
        verificador_credenciales: VerificadorCredencialesPort,
        registrador_auditoria: RegistradorAuditoriaPort | None = None,
        unidad_trabajo: UnidadTrabajoPort | None = None,
        publicador_eventos: PublicadorEventosPort | None = None,
    ) -> None:
        super().__init__(
            unidad_trabajo=unidad_trabajo,
            publicador_eventos=publicador_eventos,
        )
        self._repo_usuarios = repo_usuarios
        self._repo_roles = repo_roles
        self._credenciales = verificador_credenciales
        self._auditoria = registrador_auditoria

    def listar_usuarios(
        self,
        *,
        filtros: FiltrosUsuarios,
        paginacion: Paginacion,
        actor: Usuario,
    ) -> ResultadoPaginado[UsuarioDTO]:
        _exigir_administrador(actor)
        resultado = self._repo_usuarios.listar_paginado(filtros, paginacion)
        return ResultadoPaginado(
            items=tuple(UsuarioDTO.desde_entidad(u) for u in resultado.items),
            total=resultado.total,
            pagina=resultado.pagina,
            tamano_pagina=resultado.tamano_pagina,
        )

    def obtener_usuario(self, *, usuario_id: UUID, actor: Usuario) -> UsuarioDTO:
        if not actor_puede_consultar_usuario(actor.rol_codigo, actor.id, usuario_id):
            raise EscalamientoPrivilegiosError(
                "No tienes permisos para consultar la informacion de otro usuario."
            )
        usuario = self._repo_usuarios.obtener_por_id(usuario_id)
        if usuario is None:
            raise UsuarioNoEncontradoError("El usuario solicitado no existe.")
        return UsuarioDTO.desde_entidad(usuario)

    def _crear_interno(
        self,
        *,
        dto: CrearUsuarioDTO,
        actor_id: UUID | None,
        es_superusuario: bool = False,
        ip_origen: str | None = None,
    ) -> UsuarioDTO:
        username = normalizar_username(dto.username)
        correo = normalizar_correo(dto.correo)

        if self._repo_usuarios.existe_username(username):
            raise UsuarioDuplicadoError(
                mensaje="El nombre de usuario ya se encuentra registrado.",
                codigo="USERNAME_DUPLICADO",
                detalles={"username": username},
            )
        if self._repo_usuarios.existe_correo(correo):
            raise UsuarioDuplicadoError(
                mensaje="El correo electronico ya se encuentra registrado.",
                codigo="CORREO_DUPLICADO",
                detalles={"correo": correo},
            )

        if dto.rol_id is not None:
            rol = self._repo_roles.obtener_por_id(dto.rol_id)
        elif dto.rol_codigo is not None:
            rol = self._repo_roles.obtener_por_codigo(dto.rol_codigo)
        else:
            rol = self._repo_roles.obtener_por_codigo(RolUsuario.OPERARIO)

        if rol is None:
            raise RolNoEncontradoError("El rol especificado no existe.")

        nuevo_usuario = Usuario(
            username=username,
            nombres=dto.nombres,
            apellidos=dto.apellidos,
            correo=correo,
            telefono=dto.telefono,
            rol=rol,
            activo=dto.activo,
            es_superusuario=es_superusuario,
            creado_por_id=actor_id,
            actualizado_por_id=actor_id,
        )
        self._credenciales.validar_fortaleza_password(
            dto.password, usuario_contexto=nuevo_usuario
        )
        nuevo_usuario.registrar_evento(
            EventoDominio(
                nombre="usuario.creado",
                agregado_id=nuevo_usuario.id,
                datos={"username": nuevo_usuario.username, "rol": rol.codigo.value},
            )
        )

        def _persistir() -> Usuario:
            guardado = self._repo_usuarios.guardar(
                nuevo_usuario, password_plana=dto.password
            )
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Usuario",
                    entidad_id=guardado.id,
                    accion="CREACION",
                    actor_id=actor_id,
                    datos_nuevos=_snapshot_usuario(guardado),
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _persistir()
        else:
            guardado = _persistir()

        self._publicar_eventos_entidad(nuevo_usuario)
        return UsuarioDTO.desde_entidad(guardado)

    def crear_usuario(
        self,
        *,
        dto: CrearUsuarioDTO,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> UsuarioDTO:
        _exigir_administrador(actor)
        return self._crear_interno(
            dto=dto,
            actor_id=actor.id,
            es_superusuario=False,
            ip_origen=ip_origen,
        )

    def crear_usuario_bootstrap(self, dto: CrearUsuarioDTO) -> UsuarioDTO:
        """Creacion controlada exclusivamente para comando CLI de arranque inicial."""
        return self._crear_interno(
            dto=dto,
            actor_id=None,
            es_superusuario=True,
            ip_origen=None,
        )

    def actualizar_usuario(
        self,
        *,
        usuario_id: UUID,
        dto: ActualizarUsuarioDTO,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> UsuarioDTO:
        _exigir_administrador(actor)
        usuario = self._repo_usuarios.obtener_por_id(usuario_id)
        if usuario is None:
            raise UsuarioNoEncontradoError("El usuario solicitado no existe.")

        if dto.correo is not None:
            correo_normalizado = normalizar_correo(dto.correo)
            if self._repo_usuarios.existe_correo(
                correo_normalizado, excluir_id=usuario.id
            ):
                raise UsuarioDuplicadoError(
                    mensaje="El correo electronico ya pertenece a otro usuario.",
                    codigo="CORREO_DUPLICADO",
                    detalles={"correo": correo_normalizado},
                )

        anterior = _snapshot_usuario(usuario)
        telefono_param = (
            ... if dto.telefono is _NO_SUMINISTRADO else dto.telefono
        )
        usuario.actualizar_datos(
            nombres=dto.nombres,
            apellidos=dto.apellidos,
            correo=dto.correo,
            telefono=telefono_param,  # type: ignore[arg-type]
            actor_id=actor.id,
        )

        def _persistir() -> Usuario:
            guardado = self._repo_usuarios.guardar(usuario)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Usuario",
                    entidad_id=guardado.id,
                    accion="ACTUALIZACION",
                    actor_id=actor.id,
                    datos_anteriores=anterior,
                    datos_nuevos=_snapshot_usuario(guardado),
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _persistir()
        else:
            guardado = _persistir()

        self._publicar_eventos_entidad(usuario)
        return UsuarioDTO.desde_entidad(guardado)

    def desactivar_usuario(
        self,
        *,
        usuario_id: UUID,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> UsuarioDTO:
        _exigir_administrador(actor)
        usuario = self._repo_usuarios.obtener_por_id(usuario_id)
        if usuario is None:
            raise UsuarioNoEncontradoError("El usuario solicitado no existe.")

        if (
            usuario.rol_codigo == RolUsuario.ADMINISTRADOR
            and usuario.activo
            and self._repo_usuarios.contar_administradores_activos() <= 1
        ):
            raise UltimoAdministradorError(
                "No es posible desactivar al unico administrador activo del sistema."
            )

        anterior = _snapshot_usuario(usuario)
        usuario.desactivar(actor_id=actor.id)

        def _persistir() -> Usuario:
            guardado = self._repo_usuarios.guardar(usuario)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Usuario",
                    entidad_id=guardado.id,
                    accion="DESACTIVACION",
                    actor_id=actor.id,
                    datos_anteriores=anterior,
                    datos_nuevos=_snapshot_usuario(guardado),
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _persistir()
        else:
            guardado = _persistir()

        self._publicar_eventos_entidad(usuario)
        return UsuarioDTO.desde_entidad(guardado)

    def activar_usuario(
        self,
        *,
        usuario_id: UUID,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> UsuarioDTO:
        _exigir_administrador(actor)
        usuario = self._repo_usuarios.obtener_por_id(usuario_id)
        if usuario is None:
            raise UsuarioNoEncontradoError("El usuario solicitado no existe.")

        anterior = _snapshot_usuario(usuario)
        usuario.activar(actor_id=actor.id)

        def _persistir() -> Usuario:
            guardado = self._repo_usuarios.guardar(usuario)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Usuario",
                    entidad_id=guardado.id,
                    accion="ACTIVACION",
                    actor_id=actor.id,
                    datos_anteriores=anterior,
                    datos_nuevos=_snapshot_usuario(guardado),
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _persistir()
        else:
            guardado = _persistir()

        self._publicar_eventos_entidad(usuario)
        return UsuarioDTO.desde_entidad(guardado)


class AutenticacionService(ServicioAplicacionBase):
    """Casos de uso de inicio de sesion, renovacion, verificacion, logout y perfil."""

    def __init__(
        self,
        *,
        repo_usuarios: RepositorioUsuariosPort,
        verificador_credenciales: VerificadorCredencialesPort,
        proveedor_tokens: ProveedorTokensPort,
        registrador_auditoria: RegistradorAuditoriaPort | None = None,
        publicador_eventos: PublicadorEventosPort | None = None,
    ) -> None:
        super().__init__(publicador_eventos=publicador_eventos)
        self._repo_usuarios = repo_usuarios
        self._credenciales = verificador_credenciales
        self._tokens = proveedor_tokens
        self._auditoria = registrador_auditoria

    def iniciar_sesion(
        self,
        *,
        identificador: str,
        password: str,
        ip_origen: str | None = None,
    ) -> ResultadoLoginDTO:
        identificador_limpio = (identificador or "").strip()
        if not identificador_limpio or not password:
            raise CredencialesInvalidasError(
                "Debes proporcionar usuario o correo y contrasena."
            )

        usuario = self._credenciales.verificar_credenciales(
            identificador_limpio, password
        )
        if usuario is None:
            existente = self._repo_usuarios.obtener_por_identificador(
                identificador_limpio, incluir_eliminados=True
            )
            if existente is not None and self._auditoria:
                self._auditoria.registrar(
                    entidad="Usuario",
                    entidad_id=existente.id,
                    accion="INTENTO_FALLIDO",
                    actor_id=existente.id,
                    datos_nuevos={"motivo": "credenciales_invalidas"},
                    ip_origen=ip_origen,
                )
            raise CredencialesInvalidasError(
                "Las credenciales proporcionadas son incorrectas."
            )

        usuario.validar_inicio_sesion()

        tokens = self._tokens.emitir_tokens(usuario.id)
        self._repo_usuarios.actualizar_ultimo_acceso(usuario.id)
        usuario_actualizado = self._repo_usuarios.obtener_por_id(usuario.id) or usuario

        if self._auditoria:
            self._auditoria.registrar(
                entidad="Usuario",
                entidad_id=usuario.id,
                accion="INICIO_SESION",
                actor_id=usuario.id,
                datos_nuevos={"rol": usuario.rol.codigo.value},
                ip_origen=ip_origen,
            )

        if self._publicador_eventos is not None:
            self._publicador_eventos.publicar(
                EventoDominio(
                    nombre="usuario.sesion_iniciada",
                    agregado_id=usuario.id,
                    datos={"username": usuario.username, "rol": usuario.rol.codigo.value},
                )
            )

        return ResultadoLoginDTO(
            access=tokens.access,
            refresh=tokens.refresh,
            usuario=UsuarioDTO.desde_entidad(usuario_actualizado),
        )

    def renovar_sesion(self, *, refresh_token: str) -> ResultadoRenovacionDTO:
        nuevos_tokens, _ = self._tokens.renovar_tokens(refresh_token)
        return ResultadoRenovacionDTO(
            access=nuevos_tokens.access,
            refresh=nuevos_tokens.refresh,
        )

    def verificar_token(self, *, token: str) -> bool:
        return self._tokens.verificar_token(token)

    def cerrar_sesion(
        self,
        *,
        refresh_token: str | None,
        actor_id: UUID | None = None,
        ip_origen: str | None = None,
    ) -> None:
        id_desde_token: UUID | None = None
        if refresh_token:
            id_desde_token = self._tokens.revocar_refresh_token(refresh_token)

        id_auditoria = actor_id or id_desde_token
        if id_auditoria is not None and self._auditoria:
            self._auditoria.registrar(
                entidad="Usuario",
                entidad_id=id_auditoria,
                accion="CIERRE_SESION",
                actor_id=id_auditoria,
                ip_origen=ip_origen,
            )

    def obtener_perfil_actual(self, *, usuario_id: UUID) -> UsuarioDTO:
        usuario = self._repo_usuarios.obtener_por_id(usuario_id)
        if usuario is None:
            raise UsuarioNoEncontradoError("El usuario autenticado no existe.")
        usuario.validar_inicio_sesion()
        return UsuarioDTO.desde_entidad(usuario)


ServicioUsuarios = UsuarioService
