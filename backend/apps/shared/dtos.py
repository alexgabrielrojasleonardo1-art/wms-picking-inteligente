"""DTOs transversales para servicios de aplicacion."""

from __future__ import annotations

from dataclasses import dataclass

from dominio.shared.salud import EstadoServicio


@dataclass(frozen=True)
class EstadoDependenciaDTO:
    """Resultado de verificacion de una dependencia de infraestructura."""

    nombre: str
    estado: EstadoServicio
    critico: bool
    detalle: str


@dataclass(frozen=True)
class SaludSistemaDTO:
    """Diagnostico consolidado de estado tecnico del sistema."""

    aplicacion: str
    version: str
    entorno: str
    estado: EstadoServicio
    marca_tiempo: str
    dependencias: tuple[EstadoDependenciaDTO, ...]


@dataclass(frozen=True)
class ModuloSistemaDTO:
    """Metadata factual de un modulo funcional registrado en la arquitectura."""

    clave: str
    nombre: str
    descripcion: str
    estado_implementacion: str
    ruta_api: str
    ruta_frontend: str
