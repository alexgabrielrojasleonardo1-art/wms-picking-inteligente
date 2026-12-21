"""Entidades puras de dominio para almacenes, pasillos y ubicaciones fisicas."""

from __future__ import annotations

from dataclasses import dataclass
import re
from uuid import UUID

from dominio.shared.entidades import EntidadBase
from dominio.shared.eventos import EventoDominio

from .excepciones import (
    InconsistenciaTopologiaError,
    ValidacionAlmacenError,
)

_REGEX_CODIGO_SEGMENTO = re.compile(r"^[A-Z0-9][A-Z0-9_-]*$")
_REGEX_CODIGO_UBICACION = re.compile(r"^[A-Z0-9][A-Z0-9_-]{1,79}$")


def normalizar_codigo_segmento(valor: str, campo: str, max_len: int) -> str:
    limpio = (valor or "").strip().upper()
    if not limpio or len(limpio) > max_len or not _REGEX_CODIGO_SEGMENTO.match(limpio):
        raise ValidacionAlmacenError(
            f"El campo {campo} debe tener entre 1 y {max_len} caracteres alfanumericos, guion o guion bajo."
        )
    return limpio


def normalizar_texto_obligatorio(valor: str, campo: str, min_len: int = 2, max_len: int = 120) -> str:
    limpio = " ".join((valor or "").strip().split())
    if len(limpio) < min_len or len(limpio) > max_len:
        raise ValidacionAlmacenError(
            f"El campo {campo} debe tener entre {min_len} y {max_len} caracteres."
        )
    return limpio


def normalizar_texto_opcional(valor: str | None, max_len: int = 500) -> str:
    if valor is None:
        return ""
    limpio = valor.strip()
    if len(limpio) > max_len:
        raise ValidacionAlmacenError(
            f"El texto no debe exceder {max_len} caracteres."
        )
    return limpio


def validar_entero_positivo(valor: int, campo: str, maximo: int = 1000) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValidacionAlmacenError(f"El campo {campo} debe ser un numero entero.")
    if valor < 1 or valor > maximo:
        raise ValidacionAlmacenError(
            f"El campo {campo} debe estar comprendido entre 1 y {maximo}."
        )
    return valor


def construir_codigo_ubicacion(
    codigo_almacen: str,
    codigo_pasillo: str,
    estante: str,
    nivel: int,
) -> str:
    """Genera el codigo estandarizado ALM01-P01-E01-N01."""
    alm = normalizar_codigo_segmento(codigo_almacen, "codigo_almacen", 30)
    pas = normalizar_codigo_segmento(codigo_pasillo, "codigo_pasillo", 20)
    est = normalizar_codigo_segmento(estante, "estante", 20)
    niv = validar_entero_positivo(nivel, "nivel", maximo=99)
    codigo = f"{alm}-{pas}-{est}-N{niv:02d}"
    if len(codigo) > 80:
        raise ValidacionAlmacenError(
            "El codigo de ubicacion generado excede la longitud maxima de 80 caracteres."
        )
    return codigo


def normalizar_codigo_ubicacion(codigo: str) -> str:
    limpio = (codigo or "").strip().upper()
    if not _REGEX_CODIGO_UBICACION.match(limpio):
        raise ValidacionAlmacenError(
            "El codigo de ubicacion debe tener entre 2 y 80 caracteres alfanumericos, guion o guion bajo."
        )
    return limpio


@dataclass(kw_only=True)
class Almacen(EntidadBase):
    """Entidad de dominio que representa un almacen o sede logistica."""

    nombre: str
    codigo: str
    num_pasillos: int
    num_niveles: int
    descripcion: str = ""
    direccion: str = ""
    responsable: str = ""
    observaciones: str = ""
    activo: bool = True

    def __post_init__(self) -> None:
        self.nombre = normalizar_texto_obligatorio(self.nombre, "nombre", 2, 120)
        self.codigo = normalizar_codigo_segmento(self.codigo, "codigo", 30)
        self.num_pasillos = validar_entero_positivo(self.num_pasillos, "num_pasillos")
        self.num_niveles = validar_entero_positivo(self.num_niveles, "num_niveles", maximo=99)
        self.descripcion = normalizar_texto_opcional(self.descripcion, 500)
        self.direccion = normalizar_texto_opcional(self.direccion, 255)
        self.responsable = normalizar_texto_opcional(self.responsable, 120)
        self.observaciones = normalizar_texto_opcional(self.observaciones, 500)

    def actualizar_datos(
        self,
        *,
        nombre: str | None = None,
        codigo: str | None = None,
        descripcion: str | None = None,
        direccion: str | None = None,
        responsable: str | None = None,
        observaciones: str | None = None,
        num_pasillos: int | None = None,
        num_niveles: int | None = None,
        actor_id: UUID | None = None,
    ) -> None:
        if nombre is not None:
            self.nombre = normalizar_texto_obligatorio(nombre, "nombre", 2, 120)
        if codigo is not None:
            self.codigo = normalizar_codigo_segmento(codigo, "codigo", 30)
        if descripcion is not None:
            self.descripcion = normalizar_texto_opcional(descripcion, 500)
        if direccion is not None:
            self.direccion = normalizar_texto_opcional(direccion, 255)
        if responsable is not None:
            self.responsable = normalizar_texto_opcional(responsable, 120)
        if observaciones is not None:
            self.observaciones = normalizar_texto_opcional(observaciones, 500)
        if num_pasillos is not None:
            self.num_pasillos = validar_entero_positivo(num_pasillos, "num_pasillos")
        if num_niveles is not None:
            self.num_niveles = validar_entero_positivo(num_niveles, "num_niveles", maximo=99)
        self.marcar_actualizacion(usuario_id=actor_id)
        self.registrar_evento(
            EventoDominio(
                nombre="almacen.actualizado",
                agregado_id=self.id,
                datos={"codigo": self.codigo, "nombre": self.nombre},
            )
        )

    def desactivar(self, actor_id: UUID) -> None:
        if not self.activo:
            raise ValidacionAlmacenError("El almacen ya se encuentra inactivo.")
        self.activo = False
        self.marcar_actualizacion(usuario_id=actor_id)
        self.registrar_evento(
            EventoDominio(
                nombre="almacen.desactivado",
                agregado_id=self.id,
                datos={"codigo": self.codigo, "actor_id": str(actor_id)},
            )
        )

    def activar(self, actor_id: UUID) -> None:
        if self.eliminado:
            raise ValidacionAlmacenError("No es posible activar un almacen eliminado.")
        if self.activo:
            raise ValidacionAlmacenError("El almacen ya se encuentra activo.")
        self.activo = True
        self.marcar_actualizacion(usuario_id=actor_id)
        self.registrar_evento(
            EventoDominio(
                nombre="almacen.activado",
                agregado_id=self.id,
                datos={"codigo": self.codigo, "actor_id": str(actor_id)},
            )
        )


@dataclass(kw_only=True)
class Pasillo(EntidadBase):
    """Entidad de dominio que representa un pasillo fisico dentro de un almacen."""

    almacen_id: UUID
    codigo: str
    nombre: str = ""
    orden_secuencia: int = 1
    activo: bool = True

    def __post_init__(self) -> None:
        self.codigo = normalizar_codigo_segmento(self.codigo, "codigo", 20)
        self.nombre = normalizar_texto_opcional(self.nombre, 120)
        self.orden_secuencia = validar_entero_positivo(
            self.orden_secuencia, "orden_secuencia", maximo=9999
        )

    def actualizar_datos(
        self,
        *,
        codigo: str | None = None,
        nombre: str | None = None,
        orden_secuencia: int | None = None,
        actor_id: UUID | None = None,
    ) -> None:
        if codigo is not None:
            self.codigo = normalizar_codigo_segmento(codigo, "codigo", 20)
        if nombre is not None:
            self.nombre = normalizar_texto_opcional(nombre, 120)
        if orden_secuencia is not None:
            self.orden_secuencia = validar_entero_positivo(
                orden_secuencia, "orden_secuencia", maximo=9999
            )
        self.marcar_actualizacion(usuario_id=actor_id)
        self.registrar_evento(
            EventoDominio(
                nombre="pasillo.actualizado",
                agregado_id=self.id,
                datos={"almacen_id": str(self.almacen_id), "codigo": self.codigo},
            )
        )

    def desactivar(self, actor_id: UUID) -> None:
        if not self.activo:
            raise ValidacionAlmacenError("El pasillo ya se encuentra inactivo.")
        self.activo = False
        self.marcar_actualizacion(usuario_id=actor_id)
        self.registrar_evento(
            EventoDominio(
                nombre="pasillo.desactivado",
                agregado_id=self.id,
                datos={"almacen_id": str(self.almacen_id), "codigo": self.codigo},
            )
        )

    def activar(self, actor_id: UUID) -> None:
        if self.eliminado:
            raise ValidacionAlmacenError("No es posible activar un pasillo eliminado.")
        if self.activo:
            raise ValidacionAlmacenError("El pasillo ya se encuentra activo.")
        self.activo = True
        self.marcar_actualizacion(usuario_id=actor_id)
        self.registrar_evento(
            EventoDominio(
                nombre="pasillo.activado",
                agregado_id=self.id,
                datos={"almacen_id": str(self.almacen_id), "codigo": self.codigo},
            )
        )


@dataclass(kw_only=True)
class Ubicacion(EntidadBase):
    """Entidad de dominio que representa una posicion fisica de almacenamiento."""

    almacen_id: UUID
    pasillo_id: UUID
    estante: str
    nivel: int
    codigo_ubicacion: str
    activo: bool = True
    zona_operativa_id: UUID | None = None
    zona_codigo: str | None = None

    def __post_init__(self) -> None:
        self.estante = normalizar_codigo_segmento(self.estante, "estante", 20)
        self.nivel = validar_entero_positivo(self.nivel, "nivel", maximo=99)
        self.codigo_ubicacion = normalizar_codigo_ubicacion(self.codigo_ubicacion)

    def validar_pertenencia(self, almacen: Almacen, pasillo: Pasillo) -> None:
        """Verifica coherencia referencial y dimensional contra almacen y pasillo."""
        if pasillo.almacen_id != almacen.id or self.almacen_id != almacen.id:
            raise InconsistenciaTopologiaError(
                "El pasillo seleccionado no pertenece al almacen indicado."
            )
        if self.pasillo_id != pasillo.id:
            raise InconsistenciaTopologiaError(
                "La referencia de pasillo de la ubicacion es inconsistente."
            )
        if self.nivel > almacen.num_niveles:
            raise InconsistenciaTopologiaError(
                f"El nivel {self.nivel} excede la capacidad configurada del almacen ({almacen.num_niveles} niveles)."
            )

    def actualizar_datos(
        self,
        *,
        pasillo_id: UUID | None = None,
        estante: str | None = None,
        nivel: int | None = None,
        codigo_ubicacion: str | None = None,
        actor_id: UUID | None = None,
    ) -> None:
        if pasillo_id is not None:
            self.pasillo_id = pasillo_id
        if estante is not None:
            self.estante = normalizar_codigo_segmento(estante, "estante", 20)
        if nivel is not None:
            self.nivel = validar_entero_positivo(nivel, "nivel", maximo=99)
        if codigo_ubicacion is not None:
            self.codigo_ubicacion = normalizar_codigo_ubicacion(codigo_ubicacion)
        self.marcar_actualizacion(usuario_id=actor_id)
        self.registrar_evento(
            EventoDominio(
                nombre="ubicacion.actualizada",
                agregado_id=self.id,
                datos={
                    "almacen_id": str(self.almacen_id),
                    "codigo_ubicacion": self.codigo_ubicacion,
                },
            )
        )

    def desactivar(self, actor_id: UUID) -> None:
        if not self.activo:
            raise ValidacionAlmacenError("La ubicacion ya se encuentra inactiva.")
        self.activo = False
        self.marcar_actualizacion(usuario_id=actor_id)
        self.registrar_evento(
            EventoDominio(
                nombre="ubicacion.desactivada",
                agregado_id=self.id,
                datos={"codigo_ubicacion": self.codigo_ubicacion},
            )
        )

    def activar(self, actor_id: UUID) -> None:
        if self.eliminado:
            raise ValidacionAlmacenError("No es posible activar una ubicacion eliminada.")
        if self.activo:
            raise ValidacionAlmacenError("La ubicacion ya se encuentra activa.")
        self.activo = True
        self.marcar_actualizacion(usuario_id=actor_id)
        self.registrar_evento(
            EventoDominio(
                nombre="ubicacion.activada",
                agregado_id=self.id,
                datos={"codigo_ubicacion": self.codigo_ubicacion},
            )
        )
