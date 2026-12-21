"""Repositorio base generico sobre Django ORM."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar
from uuid import UUID

from dominio.shared.entidades import EntidadBase

from .modelos_base import ModeloBaseHexagonal, RegistroAuditoriaORM

TEntidad = TypeVar("TEntidad", bound=EntidadBase)
TModelo = TypeVar("TModelo", bound=ModeloBaseHexagonal)


class RepositorioORMBase(ABC, Generic[TEntidad, TModelo]):
    """Adaptador base que traduce entre modelos ORM y entidades puras de dominio."""

    modelo_orm: type[TModelo]
    nombre_entidad_auditoria: str

    @abstractmethod
    def _a_dominio(self, modelo: TModelo) -> TEntidad:
        """Convierte una instancia ORM a una entidad pura de dominio."""

    @abstractmethod
    def _aplicar_a_modelo(self, entidad: TEntidad, modelo: TModelo) -> TModelo:
        """Copia los atributos de dominio al modelo ORM antes de persistir."""

    def obtener_por_id(
        self, entidad_id: UUID, incluir_eliminados: bool = False
    ) -> TEntidad | None:
        manager = (
            self.modelo_orm.todos_los_registros
            if incluir_eliminados
            else self.modelo_orm.objects
        )
        instancia = manager.filter(id=entidad_id).first()
        if instancia is None:
            return None
        return self._a_dominio(instancia)

    def guardar(self, entidad: TEntidad) -> TEntidad:
        instancia = self.modelo_orm.todos_los_registros.filter(id=entidad.id).first()
        es_creacion = instancia is None
        if instancia is None:
            instancia = self.modelo_orm(id=entidad.id)

        instancia = self._aplicar_a_modelo(entidad, instancia)
        instancia.creado_por_id = entidad.creado_por_id
        instancia.actualizado_por_id = entidad.actualizado_por_id
        instancia.eliminado = entidad.eliminado
        instancia.eliminado_en = entidad.eliminado_en
        instancia.eliminado_por_id = entidad.eliminado_por_id
        instancia.save()

        RegistroAuditoriaORM.registrar(
            entidad=self.nombre_entidad_auditoria,
            entidad_id=instancia.id,
            accion=(
                RegistroAuditoriaORM.Accion.CREACION
                if es_creacion
                else RegistroAuditoriaORM.Accion.ACTUALIZACION
            ),
            actor_id=entidad.actualizado_por_id or entidad.creado_por_id,
        )
        return self._a_dominio(instancia)

    def eliminar_logico(
        self, entidad_id: UUID, usuario_id: UUID | None = None
    ) -> bool:
        instancia = self.modelo_orm.objects.filter(id=entidad_id).first()
        if instancia is None:
            return False
        instancia.marcar_eliminado(usuario_id=usuario_id)
        RegistroAuditoriaORM.registrar(
            entidad=self.nombre_entidad_auditoria,
            entidad_id=instancia.id,
            accion=RegistroAuditoriaORM.Accion.ELIMINACION_LOGICA,
            actor_id=usuario_id,
        )
        return True
