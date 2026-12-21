"""Adaptadores de persistencia ORM y verificacion de restricciones para almacenes."""

from __future__ import annotations

from uuid import UUID

from django.db.models import Count, Max, Q

from dominio.almacenes.entidades import Almacen, Pasillo, Ubicacion
from dominio.almacenes.puertos import (
    ConteoPorPasillo,
    FiltrosAlmacenes,
    FiltrosUbicaciones,
)
from dominio.shared.value_objects import Paginacion, ResultadoPaginado

from .almacenes_models import AlmacenORM, PasilloORM, UbicacionORM
from .repositorios_base import RepositorioORMBase


class RepositorioAlmacenesDjango(RepositorioORMBase[Almacen, AlmacenORM]):
    """Adaptador ORM de Almacen reutilizando RepositorioORMBase."""

    modelo_orm = AlmacenORM
    nombre_entidad_auditoria = "Almacen"

    def _a_dominio(self, modelo: AlmacenORM) -> Almacen:
        return Almacen(
            id=modelo.id,
            nombre=modelo.nombre,
            codigo=modelo.codigo,
            descripcion=modelo.descripcion,
            direccion=modelo.direccion,
            responsable=modelo.responsable,
            observaciones=modelo.observaciones,
            num_pasillos=modelo.num_pasillos,
            num_niveles=modelo.num_niveles,
            activo=modelo.activo,
            creado_en=modelo.creado_en,
            actualizado_en=modelo.actualizado_en,
            creado_por_id=modelo.creado_por_id,
            actualizado_por_id=modelo.actualizado_por_id,
            eliminado=modelo.eliminado,
            eliminado_en=modelo.eliminado_en,
            eliminado_por_id=modelo.eliminado_por_id,
        )

    def _aplicar_a_modelo(self, entidad: Almacen, modelo: AlmacenORM) -> AlmacenORM:
        modelo.nombre = entidad.nombre
        modelo.codigo = entidad.codigo
        modelo.descripcion = entidad.descripcion
        modelo.direccion = entidad.direccion
        modelo.responsable = entidad.responsable
        modelo.observaciones = entidad.observaciones
        modelo.num_pasillos = entidad.num_pasillos
        modelo.num_niveles = entidad.num_niveles
        modelo.activo = entidad.activo
        return modelo

    def guardar(self, entidad: Almacen) -> Almacen:
        instancia = self.modelo_orm.todos_los_registros.filter(id=entidad.id).first()
        if instancia is None:
            instancia = self.modelo_orm(id=entidad.id)
        instancia = self._aplicar_a_modelo(entidad, instancia)
        instancia.creado_por_id = entidad.creado_por_id
        instancia.actualizado_por_id = entidad.actualizado_por_id
        instancia.eliminado = entidad.eliminado
        instancia.eliminado_en = entidad.eliminado_en
        instancia.eliminado_por_id = entidad.eliminado_por_id
        instancia.save()
        return self._a_dominio(instancia)

    def obtener_por_codigo(
        self, codigo: str, incluir_eliminados: bool = False
    ) -> Almacen | None:
        manager = (
            AlmacenORM.todos_los_registros if incluir_eliminados else AlmacenORM.objects
        )
        instancia = manager.filter(codigo__iexact=codigo.strip()).first()
        return self._a_dominio(instancia) if instancia else None

    def listar_paginado(
        self, filtros: FiltrosAlmacenes, paginacion: Paginacion
    ) -> ResultadoPaginado[Almacen]:
        qs = AlmacenORM.objects.all()
        if filtros.busqueda:
            termino = filtros.busqueda.strip()
            qs = qs.filter(
                Q(nombre__icontains=termino)
                | Q(codigo__icontains=termino)
                | Q(direccion__icontains=termino)
                | Q(responsable__icontains=termino)
            )
        if filtros.activo is not None:
            qs = qs.filter(activo=filtros.activo)

        total = qs.count()
        filas = qs.order_by("codigo")[
            paginacion.desplazamiento : paginacion.desplazamiento
            + paginacion.tamano_pagina
        ]
        return ResultadoPaginado(
            items=tuple(self._a_dominio(fila) for fila in filas),
            total=total,
            pagina=paginacion.pagina,
            tamano_pagina=paginacion.tamano_pagina,
        )

    def existe_codigo(self, codigo: str, excluir_id: UUID | None = None) -> bool:
        qs = AlmacenORM.todos_los_registros.filter(codigo__iexact=codigo.strip())
        if excluir_id is not None:
            qs = qs.exclude(id=excluir_id)
        return qs.exists()

    def contar_pasillos(self, almacen_id: UUID, solo_activos: bool = False) -> int:
        qs = PasilloORM.objects.filter(almacen_id=almacen_id)
        if solo_activos:
            qs = qs.filter(activo=True)
        return qs.count()

    def contar_ubicaciones(self, almacen_id: UUID, solo_activas: bool = False) -> int:
        qs = UbicacionORM.objects.filter(almacen_id=almacen_id)
        if solo_activas:
            qs = qs.filter(activo=True)
        return qs.count()

    def contar_pasillos_por_almacenes(
        self, almacen_ids: tuple[UUID, ...]
    ) -> dict[UUID, int]:
        if not almacen_ids:
            return {}
        filas = (
            PasilloORM.objects.filter(almacen_id__in=almacen_ids)
            .values("almacen_id")
            .annotate(total=Count("id"))
        )
        return {fila["almacen_id"]: int(fila["total"]) for fila in filas}

    def contar_ubicaciones_por_almacenes(
        self, almacen_ids: tuple[UUID, ...]
    ) -> dict[UUID, int]:
        if not almacen_ids:
            return {}
        filas = (
            UbicacionORM.objects.filter(almacen_id__in=almacen_ids)
            .values("almacen_id")
            .annotate(total=Count("id"))
        )
        return {fila["almacen_id"]: int(fila["total"]) for fila in filas}

    def obtener_codigos_por_ids(
        self, almacen_ids: tuple[UUID, ...]
    ) -> dict[UUID, str]:
        if not almacen_ids:
            return {}
        return dict(
            AlmacenORM.todos_los_registros.filter(id__in=almacen_ids).values_list(
                "id", "codigo"
            )
        )

    def obtener_distribucion_pasillos(
        self, almacen_id: UUID
    ) -> tuple[ConteoPorPasillo, ...]:
        pasillos = (
            PasilloORM.objects.filter(almacen_id=almacen_id)
            .annotate(
                total_ubic=Count(
                    "ubicaciones", filter=Q(ubicaciones__eliminado=False)
                ),
                activas_ubic=Count(
                    "ubicaciones",
                    filter=Q(ubicaciones__eliminado=False, ubicaciones__activo=True),
                ),
                estantes_dist=Count(
                    "ubicaciones__estante",
                    filter=Q(ubicaciones__eliminado=False),
                    distinct=True,
                ),
            )
            .order_by("orden_secuencia", "codigo")
        )
        return tuple(
            ConteoPorPasillo(
                pasillo_id=p.id,
                codigo=p.codigo,
                nombre=p.nombre,
                orden_secuencia=p.orden_secuencia,
                activo=p.activo,
                ubicaciones_total=p.total_ubic,
                ubicaciones_activas=p.activas_ubic,
                estantes_distintos=p.estantes_dist,
            )
            for p in pasillos
        )

    def obtener_estantes_distintos(self, almacen_id: UUID) -> tuple[str, ...]:
        return tuple(
            UbicacionORM.objects.filter(almacen_id=almacen_id)
            .values_list("estante", flat=True)
            .distinct()
            .order_by("estante")
        )

    def obtener_niveles_distintos(self, almacen_id: UUID) -> tuple[int, ...]:
        return tuple(
            UbicacionORM.objects.filter(almacen_id=almacen_id)
            .values_list("nivel", flat=True)
            .distinct()
            .order_by("nivel")
        )


class RepositorioPasillosDjango(RepositorioORMBase[Pasillo, PasilloORM]):
    """Adaptador ORM de Pasillo reutilizando RepositorioORMBase."""

    modelo_orm = PasilloORM
    nombre_entidad_auditoria = "Pasillo"

    def _a_dominio(self, modelo: PasilloORM) -> Pasillo:
        return Pasillo(
            id=modelo.id,
            almacen_id=modelo.almacen_id,
            codigo=modelo.codigo,
            nombre=modelo.nombre,
            orden_secuencia=modelo.orden_secuencia,
            activo=modelo.activo,
            creado_en=modelo.creado_en,
            actualizado_en=modelo.actualizado_en,
            creado_por_id=modelo.creado_por_id,
            actualizado_por_id=modelo.actualizado_por_id,
            eliminado=modelo.eliminado,
            eliminado_en=modelo.eliminado_en,
            eliminado_por_id=modelo.eliminado_por_id,
        )

    def _aplicar_a_modelo(self, entidad: Pasillo, modelo: PasilloORM) -> PasilloORM:
        modelo.almacen_id = entidad.almacen_id
        modelo.codigo = entidad.codigo
        modelo.nombre = entidad.nombre
        modelo.orden_secuencia = entidad.orden_secuencia
        modelo.activo = entidad.activo
        return modelo

    def guardar(self, entidad: Pasillo) -> Pasillo:
        instancia = self.modelo_orm.todos_los_registros.filter(id=entidad.id).first()
        if instancia is None:
            instancia = self.modelo_orm(id=entidad.id)
        instancia = self._aplicar_a_modelo(entidad, instancia)
        instancia.creado_por_id = entidad.creado_por_id
        instancia.actualizado_por_id = entidad.actualizado_por_id
        instancia.eliminado = entidad.eliminado
        instancia.eliminado_en = entidad.eliminado_en
        instancia.eliminado_por_id = entidad.eliminado_por_id
        instancia.save()
        return self._a_dominio(instancia)

    def listar_por_almacen(
        self, almacen_id: UUID, solo_activos: bool | None = None
    ) -> tuple[Pasillo, ...]:
        qs = PasilloORM.objects.filter(almacen_id=almacen_id)
        if solo_activos is True:
            qs = qs.filter(activo=True)
        elif solo_activos is False:
            qs = qs.filter(activo=False)
        return tuple(self._a_dominio(p) for p in qs.order_by("orden_secuencia", "codigo"))

    def existe_codigo_en_almacen(
        self, almacen_id: UUID, codigo: str, excluir_id: UUID | None = None
    ) -> bool:
        qs = PasilloORM.objects.filter(
            almacen_id=almacen_id, codigo__iexact=codigo.strip()
        )
        if excluir_id is not None:
            qs = qs.exclude(id=excluir_id)
        return qs.exists()

    def contar_ubicaciones(self, pasillo_id: UUID, solo_activas: bool = False) -> int:
        qs = UbicacionORM.objects.filter(pasillo_id=pasillo_id)
        if solo_activas:
            qs = qs.filter(activo=True)
        return qs.count()

    def contar_ubicaciones_por_pasillos(
        self, pasillo_ids: tuple[UUID, ...]
    ) -> dict[UUID, int]:
        if not pasillo_ids:
            return {}
        filas = (
            UbicacionORM.objects.filter(pasillo_id__in=pasillo_ids)
            .values("pasillo_id")
            .annotate(total=Count("id"))
        )
        return {fila["pasillo_id"]: int(fila["total"]) for fila in filas}

    def obtener_codigos_por_ids(
        self, pasillo_ids: tuple[UUID, ...]
    ) -> dict[UUID, str]:
        if not pasillo_ids:
            return {}
        return dict(
            PasilloORM.todos_los_registros.filter(id__in=pasillo_ids).values_list(
                "id", "codigo"
            )
        )


class RepositorioUbicacionesDjango(RepositorioORMBase[Ubicacion, UbicacionORM]):
    """Adaptador ORM de Ubicacion reutilizando RepositorioORMBase."""

    modelo_orm = UbicacionORM
    nombre_entidad_auditoria = "Ubicacion"

    def _a_dominio(self, modelo: UbicacionORM) -> Ubicacion:
        return Ubicacion(
            id=modelo.id,
            almacen_id=modelo.almacen_id,
            pasillo_id=modelo.pasillo_id,
            estante=modelo.estante,
            nivel=modelo.nivel,
            codigo_ubicacion=modelo.codigo_ubicacion,
            activo=modelo.activo,
            zona_operativa_id=modelo.zona_operativa_id,
            zona_codigo=modelo.zona_operativa.codigo if modelo.zona_operativa_id else None,
            creado_en=modelo.creado_en,
            actualizado_en=modelo.actualizado_en,
            creado_por_id=modelo.creado_por_id,
            actualizado_por_id=modelo.actualizado_por_id,
            eliminado=modelo.eliminado,
            eliminado_en=modelo.eliminado_en,
            eliminado_por_id=modelo.eliminado_por_id,
        )

    def obtener_por_id(
        self, entidad_id: UUID, incluir_eliminados: bool = False
    ) -> Ubicacion | None:
        manager = (
            UbicacionORM.todos_los_registros
            if incluir_eliminados
            else UbicacionORM.objects
        )
        instancia = manager.select_related("zona_operativa").filter(id=entidad_id).first()
        return self._a_dominio(instancia) if instancia is not None else None

    def _aplicar_a_modelo(self, entidad: Ubicacion, modelo: UbicacionORM) -> UbicacionORM:
        modelo.almacen_id = entidad.almacen_id
        modelo.pasillo_id = entidad.pasillo_id
        modelo.estante = entidad.estante
        modelo.nivel = entidad.nivel
        modelo.codigo_ubicacion = entidad.codigo_ubicacion
        modelo.activo = entidad.activo
        return modelo

    def guardar(self, entidad: Ubicacion) -> Ubicacion:
        instancia = self.modelo_orm.todos_los_registros.filter(id=entidad.id).first()
        if instancia is None:
            instancia = self.modelo_orm(id=entidad.id)
        instancia = self._aplicar_a_modelo(entidad, instancia)
        instancia.creado_por_id = entidad.creado_por_id
        instancia.actualizado_por_id = entidad.actualizado_por_id
        instancia.eliminado = entidad.eliminado
        instancia.eliminado_en = entidad.eliminado_en
        instancia.eliminado_por_id = entidad.eliminado_por_id
        instancia.save()
        return self._a_dominio(instancia)

    def listar_paginado(
        self, filtros: FiltrosUbicaciones, paginacion: Paginacion
    ) -> ResultadoPaginado[Ubicacion]:
        qs = UbicacionORM.objects.select_related("almacen", "pasillo", "zona_operativa")
        if filtros.almacen_id is not None:
            qs = qs.filter(almacen_id=filtros.almacen_id)
        if filtros.pasillo_id is not None:
            qs = qs.filter(pasillo_id=filtros.pasillo_id)
        if filtros.estante:
            qs = qs.filter(estante__iexact=filtros.estante.strip())
        if filtros.nivel is not None:
            qs = qs.filter(nivel=filtros.nivel)
        if filtros.activo is not None:
            qs = qs.filter(activo=filtros.activo)
        if filtros.busqueda:
            termino = filtros.busqueda.strip()
            qs = qs.filter(
                Q(codigo_ubicacion__icontains=termino)
                | Q(estante__icontains=termino)
                | Q(pasillo__codigo__icontains=termino)
                | Q(almacen__codigo__icontains=termino)
            )

        total = qs.count()
        filas = qs.order_by("pasillo__orden_secuencia", "estante", "nivel", "codigo_ubicacion")[
            paginacion.desplazamiento : paginacion.desplazamiento
            + paginacion.tamano_pagina
        ]
        return ResultadoPaginado(
            items=tuple(self._a_dominio(fila) for fila in filas),
            total=total,
            pagina=paginacion.pagina,
            tamano_pagina=paginacion.tamano_pagina,
        )

    def buscar_por_codigo(
        self, codigo: str, almacen_id: UUID | None = None
    ) -> tuple[Ubicacion, ...]:
        qs = UbicacionORM.objects.select_related("zona_operativa").filter(codigo_ubicacion__icontains=codigo.strip())
        if almacen_id is not None:
            qs = qs.filter(almacen_id=almacen_id)
        return tuple(self._a_dominio(u) for u in qs.order_by("codigo_ubicacion")[:50])

    def existe_codigo_en_almacen(
        self, almacen_id: UUID, codigo_ubicacion: str, excluir_id: UUID | None = None
    ) -> bool:
        qs = UbicacionORM.objects.filter(
            almacen_id=almacen_id, codigo_ubicacion__iexact=codigo_ubicacion.strip()
        )
        if excluir_id is not None:
            qs = qs.exclude(id=excluir_id)
        return qs.exists()

    def obtener_max_nivel_activo(self, almacen_id: UUID) -> int:
        res = UbicacionORM.objects.filter(almacen_id=almacen_id).aggregate(
            max_nivel=Max("nivel")
        )
        return int(res["max_nivel"] or 0)

    def obtener_codigos_por_ids(
        self, ubicacion_ids: tuple[UUID, ...]
    ) -> dict[UUID, str]:
        if not ubicacion_ids:
            return {}
        return dict(
            UbicacionORM.todos_los_registros.filter(id__in=ubicacion_ids).values_list(
                "id", "codigo_ubicacion"
            )
        )


class VerificadorOperacionesFase03Adapter:
    """Adaptador honesto previo a la implementacion de inventario y picking.

    No simula existencias; sera sustituido en Fase 04/06 por consultas reales.
    """

    def tiene_operaciones_activas_almacen(self, almacen_id: UUID) -> tuple[bool, str]:
        return False, ""

    def tiene_stock_activo_pasillo(self, pasillo_id: UUID) -> tuple[bool, str]:
        return False, ""

    def tiene_stock_activo_ubicacion(self, ubicacion_id: UUID) -> tuple[bool, str]:
        return False, ""
