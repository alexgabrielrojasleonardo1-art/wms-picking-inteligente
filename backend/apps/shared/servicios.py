"""Servicios base de aplicacion y diagnostico del sistema."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

from dominio.shared.entidades import EntidadBase
from dominio.shared.eventos import PublicadorEventosPort
from dominio.shared.salud import EstadoServicio, VerificadorDependenciaPort
from dominio.shared.unidad_trabajo import UnidadTrabajoPort

from .dtos import EstadoDependenciaDTO, ModuloSistemaDTO, SaludSistemaDTO


class ServicioAplicacionBase:
    """Clase base para coordinar casos de uso, transacciones y eventos de dominio."""

    def __init__(
        self,
        unidad_trabajo: UnidadTrabajoPort | None = None,
        publicador_eventos: PublicadorEventosPort | None = None,
    ) -> None:
        self._unidad_trabajo = unidad_trabajo
        self._publicador_eventos = publicador_eventos

    def _publicar_eventos_entidad(self, entidad: EntidadBase) -> None:
        """Extrae y publica los eventos pendientes acumulados en la entidad."""
        if self._publicador_eventos is None:
            return
        eventos = entidad.extraer_eventos()
        if eventos:
            self._publicador_eventos.publicar_lote(eventos)


class VerificarSaludSistemaService:
    """Caso de uso para inspeccionar conectividad de infraestructura sin exponer detalles internos."""

    def __init__(
        self,
        verificadores: Sequence[VerificadorDependenciaPort],
        nombre_aplicacion: str,
        version: str,
        entorno: str,
    ) -> None:
        self._verificadores = verificadores
        self._nombre_aplicacion = nombre_aplicacion
        self._version = version
        self._entorno = entorno

    def ejecutar(self) -> SaludSistemaDTO:
        resultados: list[EstadoDependenciaDTO] = []
        estado_global = EstadoServicio.OPERATIVO

        for verificador in self._verificadores:
            estado, detalle = verificador.verificar()
            resultados.append(
                EstadoDependenciaDTO(
                    nombre=verificador.nombre,
                    estado=estado,
                    critico=verificador.critico,
                    detalle=detalle,
                )
            )
            if estado == EstadoServicio.NO_DISPONIBLE and verificador.critico:
                estado_global = EstadoServicio.NO_DISPONIBLE
            elif estado != EstadoServicio.OPERATIVO and estado_global == EstadoServicio.OPERATIVO:
                estado_global = EstadoServicio.DEGRADADO

        return SaludSistemaDTO(
            aplicacion=self._nombre_aplicacion,
            version=self._version,
            entorno=self._entorno,
            estado=estado_global,
            marca_tiempo=datetime.now(UTC).isoformat(),
            dependencias=tuple(resultados),
        )


CATALOGO_MODULOS_ARQUITECTURA: tuple[ModuloSistemaDTO, ...] = (
    ModuloSistemaDTO(
        clave="usuarios",
        nombre="Usuarios y Perfiles",
        descripcion="Gestion de cuentas, roles (Administrador, Supervisor, Operario) y permisos.",
        estado_implementacion="implementado",
        ruta_api="/api/v1/usuarios/",
        ruta_frontend="/usuarios",
    ),
    ModuloSistemaDTO(
        clave="almacenes",
        nombre="Almacenes y Topologia",
        descripcion="Estructura fisica de sedes, zonas, pasillos, racks y ubicaciones.",
        estado_implementacion="implementado",
        ruta_api="/api/v1/almacenes/",
        ruta_frontend="/almacenes",
    ),
    ModuloSistemaDTO(
        clave="inventario",
        nombre="Inventario",
        descripcion="Catalogo SKU, lotes, stock disponible, reservado y trazabilidad.",
        estado_implementacion="implementado",
        ruta_api="/api/v1/inventario/",
        ruta_frontend="/inventario",
    ),
    ModuloSistemaDTO(
        clave="ordenes",
        nombre="Ordenes de Pedido",
        descripcion="Recepcion, validacion y priorizacion de ordenes de alistamiento.",
        estado_implementacion="base_configurada",
        ruta_api="/api/v1/ordenes/",
        ruta_frontend="/ordenes",
    ),
    ModuloSistemaDTO(
        clave="picking",
        nombre="Picking Inteligente",
        descripcion="Oleadas, generacion de rutas optimizadas y confirmacion de alistamiento.",
        estado_implementacion="base_configurada",
        ruta_api="/api/v1/picking/",
        ruta_frontend="/picking",
    ),
    ModuloSistemaDTO(
        clave="operarios",
        nombre="Operarios y Turnos",
        descripcion="Disponibilidad operativa, asignacion de tareas y seguimiento en piso.",
        estado_implementacion="base_configurada",
        ruta_api="/api/v1/operarios/",
        ruta_frontend="/operarios",
    ),
    ModuloSistemaDTO(
        clave="indicadores",
        nombre="Indicadores de Desempeno",
        descripcion="Calculo de productividad, cumplimiento de SLA y tiempos de recorrido.",
        estado_implementacion="base_configurada",
        ruta_api="/api/v1/indicadores/",
        ruta_frontend="/indicadores",
    ),
    ModuloSistemaDTO(
        clave="reportes",
        nombre="Reportes Operativos",
        descripcion="Generacion asincrona y exportacion documental mediante Celery.",
        estado_implementacion="base_configurada",
        ruta_api="/api/v1/reportes/",
        ruta_frontend="/reportes",
    ),
)


class ConsultarModulosSistemaService:
    """Retorna la definicion estructural de los modulos configurados en la arquitectura."""

    def ejecutar(self) -> tuple[ModuloSistemaDTO, ...]:
        return CATALOGO_MODULOS_ARQUITECTURA
