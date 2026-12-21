"""Servicios de aplicacion del modulo de almacenes, pasillos y ubicaciones."""

from __future__ import annotations

from uuid import UUID

from apps.shared.servicios import ServicioAplicacionBase
from dominio.almacenes.entidades import (
    Almacen,
    Pasillo,
    Ubicacion,
    construir_codigo_ubicacion,
    normalizar_codigo_segmento,
    normalizar_codigo_ubicacion,
)
from dominio.almacenes.excepciones import (
    AlmacenDuplicadoError,
    AlmacenNoEncontradoError,
    InconsistenciaTopologiaError,
    PasilloDuplicadoError,
    PasilloNoEncontradoError,
    RestriccionDesactivacionError,
    UbicacionDuplicadaError,
    UbicacionNoEncontradaError,
    ValidacionAlmacenError,
)
from dominio.almacenes.puertos import (
    FiltrosAlmacenes,
    FiltrosUbicaciones,
    RepositorioAlmacenesPort,
    RepositorioPasillosPort,
    RepositorioUbicacionesPort,
    VerificadorOperacionesAlmacenPort,
)
from dominio.shared.eventos import EventoDominio, PublicadorEventosPort
from dominio.shared.excepciones import PermisoDenegadoError
from dominio.shared.unidad_trabajo import UnidadTrabajoPort
from dominio.shared.value_objects import Paginacion, ResultadoPaginado
from dominio.usuarios.entidades import Usuario
from dominio.usuarios.puertos import RegistradorAuditoriaPort

from .dtos import (
    ActualizarAlmacenDTO,
    ActualizarPasilloDTO,
    ActualizarUbicacionDTO,
    AlmacenDTO,
    CrearAlmacenDTO,
    CrearPasilloDTO,
    CrearUbicacionDTO,
    DistribucionPasilloDTO,
    PasilloDTO,
    ResumenAlmacenDTO,
    UbicacionDTO,
)


def _exigir_permiso(actor: Usuario, permiso: str) -> None:
    if not actor.tiene_permiso(permiso):
        raise PermisoDenegadoError(
            mensaje="No cuentas con permisos suficientes para esta operacion de almacenes.",
            detalles={"permiso_requerido": permiso},
        )


def _snapshot_almacen(a: Almacen) -> dict[str, object]:
    return {
        "codigo": a.codigo,
        "nombre": a.nombre,
        "direccion": a.direccion,
        "responsable": a.responsable,
        "num_pasillos": a.num_pasillos,
        "num_niveles": a.num_niveles,
        "activo": a.activo,
    }


def _snapshot_pasillo(p: Pasillo) -> dict[str, object]:
    return {
        "almacen_id": str(p.almacen_id),
        "codigo": p.codigo,
        "nombre": p.nombre,
        "orden_secuencia": p.orden_secuencia,
        "activo": p.activo,
    }


def _snapshot_ubicacion(u: Ubicacion) -> dict[str, object]:
    return {
        "almacen_id": str(u.almacen_id),
        "pasillo_id": str(u.pasillo_id),
        "estante": u.estante,
        "nivel": u.nivel,
        "codigo_ubicacion": u.codigo_ubicacion,
        "activo": u.activo,
    }


class AlmacenService(ServicioAplicacionBase):
    """Casos de uso de administracion y resumen topologico de almacenes."""

    def __init__(
        self,
        *,
        repo_almacenes: RepositorioAlmacenesPort,
        repo_ubicaciones: RepositorioUbicacionesPort,
        verificador_operaciones: VerificadorOperacionesAlmacenPort,
        registrador_auditoria: RegistradorAuditoriaPort | None = None,
        unidad_trabajo: UnidadTrabajoPort | None = None,
        publicador_eventos: PublicadorEventosPort | None = None,
    ) -> None:
        super().__init__(
            unidad_trabajo=unidad_trabajo,
            publicador_eventos=publicador_eventos,
        )
        self._repo = repo_almacenes
        self._repo_ubicaciones = repo_ubicaciones
        self._verificador = verificador_operaciones
        self._auditoria = registrador_auditoria

    def _a_dto(self, almacen: Almacen) -> AlmacenDTO:
        return AlmacenDTO.desde_entidad(
            almacen,
            total_pasillos=self._repo.contar_pasillos(almacen.id),
            total_ubicaciones=self._repo.contar_ubicaciones(almacen.id),
        )

    def listar_almacenes(
        self,
        *,
        filtros: FiltrosAlmacenes,
        paginacion: Paginacion,
        actor: Usuario,
    ) -> ResultadoPaginado[AlmacenDTO]:
        _exigir_permiso(actor, "almacenes.ver")
        res = self._repo.listar_paginado(filtros, paginacion)
        ids = tuple(item.id for item in res.items)
        conteos_pasillos = self._repo.contar_pasillos_por_almacenes(ids)
        conteos_ubicaciones = self._repo.contar_ubicaciones_por_almacenes(ids)
        return ResultadoPaginado(
            items=tuple(
                AlmacenDTO.desde_entidad(
                    item,
                    total_pasillos=conteos_pasillos.get(item.id, 0),
                    total_ubicaciones=conteos_ubicaciones.get(item.id, 0),
                )
                for item in res.items
            ),
            total=res.total,
            pagina=res.pagina,
            tamano_pagina=res.tamano_pagina,
        )

    def obtener_almacen(self, *, almacen_id: UUID, actor: Usuario) -> AlmacenDTO:
        _exigir_permiso(actor, "almacenes.ver")
        almacen = self._repo.obtener_por_id(almacen_id)
        if almacen is None:
            raise AlmacenNoEncontradoError("El almacen solicitado no existe.")
        return self._a_dto(almacen)

    def crear_almacen(
        self,
        *,
        dto: CrearAlmacenDTO,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> AlmacenDTO:
        _exigir_permiso(actor, "almacenes.gestionar")
        codigo = normalizar_codigo_segmento(dto.codigo, "codigo", 30)
        if self._repo.existe_codigo(codigo):
            raise AlmacenDuplicadoError(
                mensaje="Ya existe un almacen registrado con ese codigo.",
                detalles={"codigo": codigo},
            )

        almacen = Almacen(
            nombre=dto.nombre,
            codigo=codigo,
            num_pasillos=dto.num_pasillos,
            num_niveles=dto.num_niveles,
            descripcion=dto.descripcion,
            direccion=dto.direccion,
            responsable=dto.responsable,
            observaciones=dto.observaciones,
            activo=dto.activo,
            creado_por_id=actor.id,
            actualizado_por_id=actor.id,
        )
        almacen.registrar_evento(
            EventoDominio(
                nombre="almacen.creado",
                agregado_id=almacen.id,
                datos={"codigo": almacen.codigo, "nombre": almacen.nombre},
            )
        )

        def _persistir() -> Almacen:
            guardado = self._repo.guardar(almacen)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Almacen",
                    entidad_id=guardado.id,
                    accion="CREACION",
                    actor_id=actor.id,
                    datos_nuevos=_snapshot_almacen(guardado),
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _persistir()
        else:
            guardado = _persistir()

        self._publicar_eventos_entidad(almacen)
        return self._a_dto(guardado)

    def actualizar_almacen(
        self,
        *,
        almacen_id: UUID,
        dto: ActualizarAlmacenDTO,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> AlmacenDTO:
        _exigir_permiso(actor, "almacenes.gestionar")
        almacen = self._repo.obtener_por_id(almacen_id)
        if almacen is None:
            raise AlmacenNoEncontradoError("El almacen solicitado no existe.")

        if dto.codigo is not None:
            codigo = normalizar_codigo_segmento(dto.codigo, "codigo", 30)
            if self._repo.existe_codigo(codigo, excluir_id=almacen.id):
                raise AlmacenDuplicadoError(
                    mensaje="Ya existe otro almacen registrado con ese codigo.",
                    detalles={"codigo": codigo},
                )

        if dto.num_niveles is not None:
            max_nivel_existente = self._repo_ubicaciones.obtener_max_nivel_activo(
                almacen.id
            )
            if dto.num_niveles < max_nivel_existente:
                raise InconsistenciaTopologiaError(
                    f"No puedes reducir num_niveles a {dto.num_niveles} porque existen "
                    f"ubicaciones registradas en el nivel {max_nivel_existente}."
                )

        anterior = _snapshot_almacen(almacen)
        almacen.actualizar_datos(
            nombre=dto.nombre,
            codigo=dto.codigo,
            descripcion=dto.descripcion,
            direccion=dto.direccion,
            responsable=dto.responsable,
            observaciones=dto.observaciones,
            num_pasillos=dto.num_pasillos,
            num_niveles=dto.num_niveles,
            actor_id=actor.id,
        )

        def _persistir() -> Almacen:
            guardado = self._repo.guardar(almacen)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Almacen",
                    entidad_id=guardado.id,
                    accion="ACTUALIZACION",
                    actor_id=actor.id,
                    datos_anteriores=anterior,
                    datos_nuevos=_snapshot_almacen(guardado),
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _persistir()
        else:
            guardado = _persistir()

        self._publicar_eventos_entidad(almacen)
        return self._a_dto(guardado)

    def desactivar_almacen(
        self,
        *,
        almacen_id: UUID,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> AlmacenDTO:
        _exigir_permiso(actor, "almacenes.gestionar")
        almacen = self._repo.obtener_por_id(almacen_id)
        if almacen is None:
            raise AlmacenNoEncontradoError("El almacen solicitado no existe.")

        bloqueado, motivo = self._verificador.tiene_operaciones_activas_almacen(
            almacen.id
        )
        if bloqueado:
            raise RestriccionDesactivacionError(
                motivo or "No se puede desactivar un almacen con operaciones activas."
            )

        ubicaciones_activas = self._repo.contar_ubicaciones(
            almacen.id, solo_activas=True
        )
        if ubicaciones_activas > 0:
            raise RestriccionDesactivacionError(
                f"No se puede desactivar el almacen mientras tenga {ubicaciones_activas} "
                "ubicacion(es) activa(s). Desactivalas primero."
            )

        pasillos_activos = self._repo.contar_pasillos(almacen.id, solo_activos=True)
        if pasillos_activos > 0:
            raise RestriccionDesactivacionError(
                f"No se puede desactivar el almacen mientras tenga {pasillos_activos} "
                "pasillo(s) activo(s). Desactivalos primero."
            )

        anterior = _snapshot_almacen(almacen)
        almacen.desactivar(actor_id=actor.id)

        def _persistir() -> Almacen:
            guardado = self._repo.guardar(almacen)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Almacen",
                    entidad_id=guardado.id,
                    accion="DESACTIVACION",
                    actor_id=actor.id,
                    datos_anteriores=anterior,
                    datos_nuevos=_snapshot_almacen(guardado),
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _persistir()
        else:
            guardado = _persistir()

        self._publicar_eventos_entidad(almacen)
        return self._a_dto(guardado)

    def activar_almacen(
        self,
        *,
        almacen_id: UUID,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> AlmacenDTO:
        _exigir_permiso(actor, "almacenes.gestionar")
        almacen = self._repo.obtener_por_id(almacen_id)
        if almacen is None:
            raise AlmacenNoEncontradoError("El almacen solicitado no existe.")

        anterior = _snapshot_almacen(almacen)
        almacen.activar(actor_id=actor.id)

        def _persistir() -> Almacen:
            guardado = self._repo.guardar(almacen)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Almacen",
                    entidad_id=guardado.id,
                    accion="ACTIVACION",
                    actor_id=actor.id,
                    datos_anteriores=anterior,
                    datos_nuevos=_snapshot_almacen(guardado),
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _persistir()
        else:
            guardado = _persistir()

        self._publicar_eventos_entidad(almacen)
        return self._a_dto(guardado)

    def obtener_resumen_almacen(
        self, *, almacen_id: UUID, actor: Usuario
    ) -> ResumenAlmacenDTO:
        _exigir_permiso(actor, "almacenes.ver")
        almacen = self._repo.obtener_por_id(almacen_id)
        if almacen is None:
            raise AlmacenNoEncontradoError("El almacen solicitado no existe.")

        pasillos_total = self._repo.contar_pasillos(almacen.id)
        pasillos_activos = self._repo.contar_pasillos(almacen.id, solo_activos=True)
        ubic_total = self._repo.contar_ubicaciones(almacen.id)
        ubic_activas = self._repo.contar_ubicaciones(almacen.id, solo_activas=True)
        distribucion = self._repo.obtener_distribucion_pasillos(almacen.id)

        return ResumenAlmacenDTO(
            almacen=AlmacenDTO.desde_entidad(
                almacen,
                total_pasillos=pasillos_total,
                total_ubicaciones=ubic_total,
            ),
            pasillos_total=pasillos_total,
            pasillos_activos=pasillos_activos,
            ubicaciones_total=ubic_total,
            ubicaciones_activas=ubic_activas,
            ubicaciones_inactivas=max(0, ubic_total - ubic_activas),
            estantes=self._repo.obtener_estantes_distintos(almacen.id),
            niveles=self._repo.obtener_niveles_distintos(almacen.id),
            distribucion_pasillos=tuple(
                DistribucionPasilloDTO.desde_conteo(item) for item in distribucion
            ),
            estado_inventario="no_determinado",
        )


class PasilloService(ServicioAplicacionBase):
    """Casos de uso de administracion de pasillos dentro de un almacen."""

    def __init__(
        self,
        *,
        repo_pasillos: RepositorioPasillosPort,
        repo_almacenes: RepositorioAlmacenesPort,
        verificador_operaciones: VerificadorOperacionesAlmacenPort,
        registrador_auditoria: RegistradorAuditoriaPort | None = None,
        unidad_trabajo: UnidadTrabajoPort | None = None,
        publicador_eventos: PublicadorEventosPort | None = None,
    ) -> None:
        super().__init__(
            unidad_trabajo=unidad_trabajo,
            publicador_eventos=publicador_eventos,
        )
        self._repo = repo_pasillos
        self._repo_almacenes = repo_almacenes
        self._verificador = verificador_operaciones
        self._auditoria = registrador_auditoria

    def _a_dto(self, pasillo: Pasillo, almacen_codigo: str = "") -> PasilloDTO:
        codigo_alm = almacen_codigo
        if not codigo_alm:
            almacen = self._repo_almacenes.obtener_por_id(pasillo.almacen_id)
            codigo_alm = almacen.codigo if almacen else ""
        return PasilloDTO.desde_entidad(
            pasillo,
            almacen_codigo=codigo_alm,
            total_ubicaciones=self._repo.contar_ubicaciones(pasillo.id),
        )

    def listar_pasillos(
        self,
        *,
        almacen_id: UUID,
        actor: Usuario,
        solo_activos: bool | None = None,
    ) -> tuple[PasilloDTO, ...]:
        _exigir_permiso(actor, "almacenes.ver")
        almacen = self._repo_almacenes.obtener_por_id(almacen_id)
        if almacen is None:
            raise AlmacenNoEncontradoError("El almacen solicitado no existe.")
        pasillos = self._repo.listar_por_almacen(almacen_id, solo_activos=solo_activos)
        conteos = self._repo.contar_ubicaciones_por_pasillos(
            tuple(p.id for p in pasillos)
        )
        return tuple(
            PasilloDTO.desde_entidad(
                p,
                almacen_codigo=almacen.codigo,
                total_ubicaciones=conteos.get(p.id, 0),
            )
            for p in pasillos
        )

    def obtener_pasillo(self, *, pasillo_id: UUID, actor: Usuario) -> PasilloDTO:
        _exigir_permiso(actor, "almacenes.ver")
        pasillo = self._repo.obtener_por_id(pasillo_id)
        if pasillo is None:
            raise PasilloNoEncontradoError("El pasillo solicitado no existe.")
        return self._a_dto(pasillo)

    def crear_pasillo(
        self,
        *,
        dto: CrearPasilloDTO,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> PasilloDTO:
        _exigir_permiso(actor, "almacenes.gestionar")
        almacen = self._repo_almacenes.obtener_por_id(dto.almacen_id)
        if almacen is None:
            raise AlmacenNoEncontradoError("El almacen especificado no existe.")

        codigo = normalizar_codigo_segmento(dto.codigo, "codigo", 20)
        if self._repo.existe_codigo_en_almacen(almacen.id, codigo):
            raise PasilloDuplicadoError(
                mensaje="Ya existe un pasillo con ese codigo dentro del almacen.",
                detalles={"almacen": almacen.codigo, "codigo": codigo},
            )

        pasillo = Pasillo(
            almacen_id=almacen.id,
            codigo=codigo,
            nombre=dto.nombre,
            orden_secuencia=dto.orden_secuencia,
            activo=dto.activo,
            creado_por_id=actor.id,
            actualizado_por_id=actor.id,
        )
        pasillo.registrar_evento(
            EventoDominio(
                nombre="pasillo.creado",
                agregado_id=pasillo.id,
                datos={"almacen_id": str(almacen.id), "codigo": pasillo.codigo},
            )
        )

        def _persistir() -> Pasillo:
            guardado = self._repo.guardar(pasillo)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Pasillo",
                    entidad_id=guardado.id,
                    accion="CREACION",
                    actor_id=actor.id,
                    datos_nuevos=_snapshot_pasillo(guardado),
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _persistir()
        else:
            guardado = _persistir()

        self._publicar_eventos_entidad(pasillo)
        return self._a_dto(guardado, almacen.codigo)

    def actualizar_pasillo(
        self,
        *,
        pasillo_id: UUID,
        dto: ActualizarPasilloDTO,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> PasilloDTO:
        _exigir_permiso(actor, "almacenes.gestionar")
        pasillo = self._repo.obtener_por_id(pasillo_id)
        if pasillo is None:
            raise PasilloNoEncontradoError("El pasillo solicitado no existe.")

        if dto.codigo is not None:
            codigo = normalizar_codigo_segmento(dto.codigo, "codigo", 20)
            if self._repo.existe_codigo_en_almacen(
                pasillo.almacen_id, codigo, excluir_id=pasillo.id
            ):
                raise PasilloDuplicadoError(
                    mensaje="Ya existe otro pasillo con ese codigo dentro del almacen.",
                    detalles={"codigo": codigo},
                )

        anterior = _snapshot_pasillo(pasillo)
        pasillo.actualizar_datos(
            codigo=dto.codigo,
            nombre=dto.nombre,
            orden_secuencia=dto.orden_secuencia,
            actor_id=actor.id,
        )

        def _persistir() -> Pasillo:
            guardado = self._repo.guardar(pasillo)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Pasillo",
                    entidad_id=guardado.id,
                    accion="ACTUALIZACION",
                    actor_id=actor.id,
                    datos_anteriores=anterior,
                    datos_nuevos=_snapshot_pasillo(guardado),
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _persistir()
        else:
            guardado = _persistir()

        self._publicar_eventos_entidad(pasillo)
        return self._a_dto(guardado)

    def desactivar_pasillo(
        self,
        *,
        pasillo_id: UUID,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> PasilloDTO:
        _exigir_permiso(actor, "almacenes.gestionar")
        pasillo = self._repo.obtener_por_id(pasillo_id)
        if pasillo is None:
            raise PasilloNoEncontradoError("El pasillo solicitado no existe.")

        bloqueado, motivo = self._verificador.tiene_stock_activo_pasillo(pasillo.id)
        if bloqueado:
            raise RestriccionDesactivacionError(
                motivo or "No se puede desactivar un pasillo con ubicaciones con stock activo."
            )

        ubicaciones_activas = self._repo.contar_ubicaciones(
            pasillo.id, solo_activas=True
        )
        if ubicaciones_activas > 0:
            raise RestriccionDesactivacionError(
                f"No se puede desactivar el pasillo mientras tenga {ubicaciones_activas} "
                "ubicacion(es) activa(s). Desactivalas primero."
            )

        anterior = _snapshot_pasillo(pasillo)
        pasillo.desactivar(actor_id=actor.id)

        def _persistir() -> Pasillo:
            guardado = self._repo.guardar(pasillo)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Pasillo",
                    entidad_id=guardado.id,
                    accion="DESACTIVACION",
                    actor_id=actor.id,
                    datos_anteriores=anterior,
                    datos_nuevos=_snapshot_pasillo(guardado),
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _persistir()
        else:
            guardado = _persistir()

        self._publicar_eventos_entidad(pasillo)
        return self._a_dto(guardado)

    def activar_pasillo(
        self,
        *,
        pasillo_id: UUID,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> PasilloDTO:
        _exigir_permiso(actor, "almacenes.gestionar")
        pasillo = self._repo.obtener_por_id(pasillo_id)
        if pasillo is None:
            raise PasilloNoEncontradoError("El pasillo solicitado no existe.")

        anterior = _snapshot_pasillo(pasillo)
        pasillo.activar(actor_id=actor.id)

        def _persistir() -> Pasillo:
            guardado = self._repo.guardar(pasillo)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Pasillo",
                    entidad_id=guardado.id,
                    accion="ACTIVACION",
                    actor_id=actor.id,
                    datos_anteriores=anterior,
                    datos_nuevos=_snapshot_pasillo(guardado),
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _persistir()
        else:
            guardado = _persistir()

        self._publicar_eventos_entidad(pasillo)
        return self._a_dto(guardado)


class UbicacionService(ServicioAplicacionBase):
    """Casos de uso de ubicaciones fisicas, busqueda y validacion topologica."""

    def __init__(
        self,
        *,
        repo_ubicaciones: RepositorioUbicacionesPort,
        repo_almacenes: RepositorioAlmacenesPort,
        repo_pasillos: RepositorioPasillosPort,
        verificador_operaciones: VerificadorOperacionesAlmacenPort,
        registrador_auditoria: RegistradorAuditoriaPort | None = None,
        unidad_trabajo: UnidadTrabajoPort | None = None,
        publicador_eventos: PublicadorEventosPort | None = None,
    ) -> None:
        super().__init__(
            unidad_trabajo=unidad_trabajo,
            publicador_eventos=publicador_eventos,
        )
        self._repo = repo_ubicaciones
        self._repo_almacenes = repo_almacenes
        self._repo_pasillos = repo_pasillos
        self._verificador = verificador_operaciones
        self._auditoria = registrador_auditoria

    def _a_dto(
        self,
        ubicacion: Ubicacion,
        *,
        almacen_codigo: str = "",
        pasillo_codigo: str = "",
    ) -> UbicacionDTO:
        alm_cod = almacen_codigo
        pas_cod = pasillo_codigo
        if not alm_cod:
            alm = self._repo_almacenes.obtener_por_id(ubicacion.almacen_id)
            alm_cod = alm.codigo if alm else ""
        if not pas_cod:
            pas = self._repo_pasillos.obtener_por_id(ubicacion.pasillo_id)
            pas_cod = pas.codigo if pas else ""
        return UbicacionDTO.desde_entidad(
            ubicacion,
            almacen_codigo=alm_cod,
            pasillo_codigo=pas_cod,
        )

    def listar_ubicaciones(
        self,
        *,
        filtros: FiltrosUbicaciones,
        paginacion: Paginacion,
        actor: Usuario,
    ) -> ResultadoPaginado[UbicacionDTO]:
        _exigir_permiso(actor, "almacenes.ver")
        res = self._repo.listar_paginado(filtros, paginacion)
        alm_ids = tuple({u.almacen_id for u in res.items})
        pas_ids = tuple({u.pasillo_id for u in res.items})
        codigos_alm = self._repo_almacenes.obtener_codigos_por_ids(alm_ids)
        codigos_pas = self._repo_pasillos.obtener_codigos_por_ids(pas_ids)
        return ResultadoPaginado(
            items=tuple(
                UbicacionDTO.desde_entidad(
                    u,
                    almacen_codigo=codigos_alm.get(u.almacen_id, ""),
                    pasillo_codigo=codigos_pas.get(u.pasillo_id, ""),
                )
                for u in res.items
            ),
            total=res.total,
            pagina=res.pagina,
            tamano_pagina=res.tamano_pagina,
        )

    def obtener_ubicacion(self, *, ubicacion_id: UUID, actor: Usuario) -> UbicacionDTO:
        _exigir_permiso(actor, "almacenes.ver")
        ubicacion = self._repo.obtener_por_id(ubicacion_id)
        if ubicacion is None:
            raise UbicacionNoEncontradaError("La ubicacion solicitada no existe.")
        return self._a_dto(ubicacion)

    def buscar_por_codigo(
        self,
        *,
        codigo: str,
        actor: Usuario,
        almacen_id: UUID | None = None,
    ) -> tuple[UbicacionDTO, ...]:
        _exigir_permiso(actor, "almacenes.ver")
        termino = (codigo or "").strip()
        if not termino:
            raise ValidacionAlmacenError("Debes indicar un codigo para realizar la busqueda.")
        resultados = self._repo.buscar_por_codigo(termino, almacen_id=almacen_id)
        codigos_alm = self._repo_almacenes.obtener_codigos_por_ids(
            tuple({u.almacen_id for u in resultados})
        )
        codigos_pas = self._repo_pasillos.obtener_codigos_por_ids(
            tuple({u.pasillo_id for u in resultados})
        )
        return tuple(
            UbicacionDTO.desde_entidad(
                u,
                almacen_codigo=codigos_alm.get(u.almacen_id, ""),
                pasillo_codigo=codigos_pas.get(u.pasillo_id, ""),
            )
            for u in resultados
        )

    def crear_ubicacion(
        self,
        *,
        dto: CrearUbicacionDTO,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> UbicacionDTO:
        _exigir_permiso(actor, "almacenes.gestionar")
        almacen = self._repo_almacenes.obtener_por_id(dto.almacen_id)
        if almacen is None:
            raise AlmacenNoEncontradoError("El almacen especificado no existe.")

        pasillo = self._repo_pasillos.obtener_por_id(dto.pasillo_id)
        if pasillo is None:
            raise PasilloNoEncontradoError("El pasillo especificado no existe.")

        if pasillo.almacen_id != almacen.id:
            raise InconsistenciaTopologiaError(
                "El pasillo seleccionado no pertenece al almacen indicado."
            )

        codigo_generado = (
            normalizar_codigo_ubicacion(dto.codigo_ubicacion)
            if dto.codigo_ubicacion and dto.codigo_ubicacion.strip()
            else construir_codigo_ubicacion(
                almacen.codigo, pasillo.codigo, dto.estante, dto.nivel
            )
        )

        ubicacion = Ubicacion(
            almacen_id=almacen.id,
            pasillo_id=pasillo.id,
            estante=dto.estante,
            nivel=dto.nivel,
            codigo_ubicacion=codigo_generado,
            activo=dto.activo,
            creado_por_id=actor.id,
            actualizado_por_id=actor.id,
        )
        ubicacion.validar_pertenencia(almacen, pasillo)

        if self._repo.existe_codigo_en_almacen(almacen.id, ubicacion.codigo_ubicacion):
            raise UbicacionDuplicadaError(
                mensaje="Ya existe una ubicacion con ese codigo dentro del almacen.",
                detalles={"codigo_ubicacion": ubicacion.codigo_ubicacion},
            )

        ubicacion.registrar_evento(
            EventoDominio(
                nombre="ubicacion.creada",
                agregado_id=ubicacion.id,
                datos={
                    "almacen_id": str(almacen.id),
                    "codigo_ubicacion": ubicacion.codigo_ubicacion,
                },
            )
        )

        def _persistir() -> Ubicacion:
            guardada = self._repo.guardar(ubicacion)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Ubicacion",
                    entidad_id=guardada.id,
                    accion="CREACION",
                    actor_id=actor.id,
                    datos_nuevos=_snapshot_ubicacion(guardada),
                    ip_origen=ip_origen,
                )
            return guardada

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardada = _persistir()
        else:
            guardada = _persistir()

        self._publicar_eventos_entidad(ubicacion)
        return self._a_dto(
            guardada, almacen_codigo=almacen.codigo, pasillo_codigo=pasillo.codigo
        )

    def actualizar_ubicacion(
        self,
        *,
        ubicacion_id: UUID,
        dto: ActualizarUbicacionDTO,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> UbicacionDTO:
        _exigir_permiso(actor, "almacenes.gestionar")
        ubicacion = self._repo.obtener_por_id(ubicacion_id)
        if ubicacion is None:
            raise UbicacionNoEncontradaError("La ubicacion solicitada no existe.")

        almacen = self._repo_almacenes.obtener_por_id(ubicacion.almacen_id)
        if almacen is None:
            raise AlmacenNoEncontradoError("El almacen asociado no existe.")

        pasillo_id_obj = dto.pasillo_id if dto.pasillo_id is not None else ubicacion.pasillo_id
        pasillo = self._repo_pasillos.obtener_por_id(pasillo_id_obj)
        if pasillo is None:
            raise PasilloNoEncontradoError("El pasillo especificado no existe.")

        if pasillo.almacen_id != almacen.id:
            raise InconsistenciaTopologiaError(
                "El pasillo seleccionado no pertenece al almacen de la ubicacion."
            )

        anterior = _snapshot_ubicacion(ubicacion)
        estante_final = dto.estante if dto.estante is not None else ubicacion.estante
        nivel_final = dto.nivel if dto.nivel is not None else ubicacion.nivel
        codigo_final = (
            normalizar_codigo_ubicacion(dto.codigo_ubicacion)
            if dto.codigo_ubicacion is not None
            else ubicacion.codigo_ubicacion
        )

        if self._repo.existe_codigo_en_almacen(
            almacen.id, codigo_final, excluir_id=ubicacion.id
        ):
            raise UbicacionDuplicadaError(
                mensaje="Ya existe otra ubicacion con ese codigo dentro del almacen.",
                detalles={"codigo_ubicacion": codigo_final},
            )

        ubicacion.actualizar_datos(
            pasillo_id=pasillo.id,
            estante=estante_final,
            nivel=nivel_final,
            codigo_ubicacion=codigo_final,
            actor_id=actor.id,
        )
        ubicacion.validar_pertenencia(almacen, pasillo)

        def _persistir() -> Ubicacion:
            guardada = self._repo.guardar(ubicacion)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Ubicacion",
                    entidad_id=guardada.id,
                    accion="ACTUALIZACION",
                    actor_id=actor.id,
                    datos_anteriores=anterior,
                    datos_nuevos=_snapshot_ubicacion(guardada),
                    ip_origen=ip_origen,
                )
            return guardada

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardada = _persistir()
        else:
            guardada = _persistir()

        self._publicar_eventos_entidad(ubicacion)
        return self._a_dto(
            guardada, almacen_codigo=almacen.codigo, pasillo_codigo=pasillo.codigo
        )

    def desactivar_ubicacion(
        self,
        *,
        ubicacion_id: UUID,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> UbicacionDTO:
        _exigir_permiso(actor, "almacenes.gestionar")
        ubicacion = self._repo.obtener_por_id(ubicacion_id)
        if ubicacion is None:
            raise UbicacionNoEncontradaError("La ubicacion solicitada no existe.")

        bloqueado, motivo = self._verificador.tiene_stock_activo_ubicacion(ubicacion.id)
        if bloqueado:
            raise RestriccionDesactivacionError(
                motivo or "No se puede desactivar una ubicacion con stock activo."
            )

        anterior = _snapshot_ubicacion(ubicacion)
        ubicacion.desactivar(actor_id=actor.id)

        def _persistir() -> Ubicacion:
            guardada = self._repo.guardar(ubicacion)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Ubicacion",
                    entidad_id=guardada.id,
                    accion="DESACTIVACION",
                    actor_id=actor.id,
                    datos_anteriores=anterior,
                    datos_nuevos=_snapshot_ubicacion(guardada),
                    ip_origen=ip_origen,
                )
            return guardada

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardada = _persistir()
        else:
            guardada = _persistir()

        self._publicar_eventos_entidad(ubicacion)
        return self._a_dto(guardada)

    def activar_ubicacion(
        self,
        *,
        ubicacion_id: UUID,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> UbicacionDTO:
        _exigir_permiso(actor, "almacenes.gestionar")
        ubicacion = self._repo.obtener_por_id(ubicacion_id)
        if ubicacion is None:
            raise UbicacionNoEncontradaError("La ubicacion solicitada no existe.")

        anterior = _snapshot_ubicacion(ubicacion)
        ubicacion.activar(actor_id=actor.id)

        def _persistir() -> Ubicacion:
            guardada = self._repo.guardar(ubicacion)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="Ubicacion",
                    entidad_id=guardada.id,
                    accion="ACTIVACION",
                    actor_id=actor.id,
                    datos_anteriores=anterior,
                    datos_nuevos=_snapshot_ubicacion(guardada),
                    ip_origen=ip_origen,
                )
            return guardada

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardada = _persistir()
        else:
            guardada = _persistir()

        self._publicar_eventos_entidad(ubicacion)
        return self._a_dto(guardada)


ServicioAlmacenes = AlmacenService
