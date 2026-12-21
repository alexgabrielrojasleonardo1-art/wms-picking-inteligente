"""DTOs de la capa de aplicacion del modulo de almacenes y topologia fisica."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from dominio.almacenes.entidades import Almacen, Pasillo, Ubicacion
from dominio.almacenes.puertos import ConteoPorPasillo


@dataclass(frozen=True)
class AlmacenDTO:
    id: str
    codigo: str
    nombre: str
    descripcion: str
    direccion: str
    responsable: str
    observaciones: str
    num_pasillos: int
    num_niveles: int
    activo: bool
    total_pasillos: int
    total_ubicaciones: int
    creado_en: str
    actualizado_en: str
    creado_por_id: str | None

    @classmethod
    def desde_entidad(
        cls,
        almacen: Almacen,
        *,
        total_pasillos: int = 0,
        total_ubicaciones: int = 0,
    ) -> AlmacenDTO:
        return cls(
            id=str(almacen.id),
            codigo=almacen.codigo,
            nombre=almacen.nombre,
            descripcion=almacen.descripcion,
            direccion=almacen.direccion,
            responsable=almacen.responsable,
            observaciones=almacen.observaciones,
            num_pasillos=almacen.num_pasillos,
            num_niveles=almacen.num_niveles,
            activo=almacen.activo,
            total_pasillos=total_pasillos,
            total_ubicaciones=total_ubicaciones,
            creado_en=almacen.creado_en.isoformat(),
            actualizado_en=almacen.actualizado_en.isoformat(),
            creado_por_id=str(almacen.creado_por_id) if almacen.creado_por_id else None,
        )


@dataclass(frozen=True)
class PasilloDTO:
    id: str
    almacen_id: str
    almacen_codigo: str
    codigo: str
    nombre: str
    orden_secuencia: int
    activo: bool
    total_ubicaciones: int
    creado_en: str
    actualizado_en: str

    @classmethod
    def desde_entidad(
        cls,
        pasillo: Pasillo,
        *,
        almacen_codigo: str = "",
        total_ubicaciones: int = 0,
    ) -> PasilloDTO:
        return cls(
            id=str(pasillo.id),
            almacen_id=str(pasillo.almacen_id),
            almacen_codigo=almacen_codigo,
            codigo=pasillo.codigo,
            nombre=pasillo.nombre,
            orden_secuencia=pasillo.orden_secuencia,
            activo=pasillo.activo,
            total_ubicaciones=total_ubicaciones,
            creado_en=pasillo.creado_en.isoformat(),
            actualizado_en=pasillo.actualizado_en.isoformat(),
        )


@dataclass(frozen=True)
class UbicacionDTO:
    id: str
    almacen_id: str
    almacen_codigo: str
    pasillo_id: str
    pasillo_codigo: str
    estante: str
    nivel: int
    codigo_ubicacion: str
    activo: bool
    estado_inventario: str
    creado_en: str
    actualizado_en: str
    creado_por_id: str | None
    zona_id: str | None = None
    zona_codigo: str | None = None

    @classmethod
    def desde_entidad(
        cls,
        ubicacion: Ubicacion,
        *,
        almacen_codigo: str = "",
        pasillo_codigo: str = "",
    ) -> UbicacionDTO:
        return cls(
            id=str(ubicacion.id),
            almacen_id=str(ubicacion.almacen_id),
            almacen_codigo=almacen_codigo,
            pasillo_id=str(ubicacion.pasillo_id),
            pasillo_codigo=pasillo_codigo,
            estante=ubicacion.estante,
            nivel=ubicacion.nivel,
            codigo_ubicacion=ubicacion.codigo_ubicacion,
            activo=ubicacion.activo,
            estado_inventario="no_determinado",
            creado_en=ubicacion.creado_en.isoformat(),
            actualizado_en=ubicacion.actualizado_en.isoformat(),
            creado_por_id=str(ubicacion.creado_por_id) if ubicacion.creado_por_id else None,
            zona_id=str(ubicacion.zona_operativa_id) if ubicacion.zona_operativa_id else None,
            zona_codigo=ubicacion.zona_codigo,
        )


@dataclass(frozen=True)
class DistribucionPasilloDTO:
    pasillo_id: str
    codigo: str
    nombre: str
    orden_secuencia: int
    activo: bool
    ubicaciones_total: int
    ubicaciones_activas: int
    estantes_distintos: int

    @classmethod
    def desde_conteo(cls, c: ConteoPorPasillo) -> DistribucionPasilloDTO:
        return cls(
            pasillo_id=str(c.pasillo_id),
            codigo=c.codigo,
            nombre=c.nombre,
            orden_secuencia=c.orden_secuencia,
            activo=c.activo,
            ubicaciones_total=c.ubicaciones_total,
            ubicaciones_activas=c.ubicaciones_activas,
            estantes_distintos=c.estantes_distintos,
        )


@dataclass(frozen=True)
class ResumenAlmacenDTO:
    almacen: AlmacenDTO
    pasillos_total: int
    pasillos_activos: int
    ubicaciones_total: int
    ubicaciones_activas: int
    ubicaciones_inactivas: int
    estantes: tuple[str, ...]
    niveles: tuple[int, ...]
    distribucion_pasillos: tuple[DistribucionPasilloDTO, ...]
    estado_inventario: str


@dataclass(frozen=True)
class CrearAlmacenDTO:
    nombre: str
    codigo: str
    num_pasillos: int
    num_niveles: int
    descripcion: str = ""
    direccion: str = ""
    responsable: str = ""
    observaciones: str = ""
    activo: bool = True


@dataclass(frozen=True)
class ActualizarAlmacenDTO:
    nombre: str | None = None
    codigo: str | None = None
    descripcion: str | None = None
    direccion: str | None = None
    responsable: str | None = None
    observaciones: str | None = None
    num_pasillos: int | None = None
    num_niveles: int | None = None


@dataclass(frozen=True)
class CrearPasilloDTO:
    almacen_id: UUID
    codigo: str
    nombre: str = ""
    orden_secuencia: int = 1
    activo: bool = True


@dataclass(frozen=True)
class ActualizarPasilloDTO:
    codigo: str | None = None
    nombre: str | None = None
    orden_secuencia: int | None = None


@dataclass(frozen=True)
class CrearUbicacionDTO:
    almacen_id: UUID
    pasillo_id: UUID
    estante: str
    nivel: int
    codigo_ubicacion: str | None = None
    activo: bool = True


@dataclass(frozen=True)
class ActualizarUbicacionDTO:
    pasillo_id: UUID | None = None
    estante: str | None = None
    nivel: int | None = None
    codigo_ubicacion: str | None = None
