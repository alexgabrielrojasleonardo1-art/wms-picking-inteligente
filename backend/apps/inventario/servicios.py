"""Servicios de aplicacion independientes del modulo de inventario."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from apps.shared.servicios import ServicioAplicacionBase
from dominio.almacenes.excepciones import UbicacionNoEncontradaError
from dominio.almacenes.puertos import RepositorioUbicacionesPort
from dominio.inventario.entidades import (
    Categoria,
    EstadoLote,
    Lote,
    MovimientoInventario,
    Producto,
    TipoMovimiento,
    normalizar_codigo_inv,
)
from dominio.inventario.excepciones import (
    CategoriaDuplicadaError,
    CategoriaNoEncontradaError,
    LoteDuplicadoError,
    LoteNoEncontradoError,
    LoteNoOperableError,
    MovimientoNoEncontradoError,
    ProductoInactivoError,
    ProductoNoEncontradoError,
    RestriccionInventarioError,
    SkuDuplicadoError,
    UbicacionInactivaError,
    ValidacionInventarioError,
)
from dominio.inventario.puertos import (
    ConsultaInventarioPickingPort,
    FiltrosCategorias,
    FiltrosLotes,
    FiltrosMovimientos,
    FiltrosProductos,
    FiltrosStock,
    RepositorioCategoriasPort,
    RepositorioLotesPort,
    RepositorioMovimientosPort,
    RepositorioProductosPort,
    RepositorioStockPort,
)
from dominio.shared.eventos import EventoDominio, PublicadorEventosPort
from dominio.shared.excepciones import ConflictoEstadoError, PermisoDenegadoError
from dominio.shared.unidad_trabajo import UnidadTrabajoPort
from dominio.shared.value_objects import Paginacion, ResultadoPaginado
from dominio.usuarios.entidades import Usuario
from dominio.usuarios.puertos import RegistradorAuditoriaPort

from .dtos import (
    ActualizarCategoriaDTO,
    ActualizarLoteDTO,
    ActualizarProductoDTO,
    AlertaStockDTO,
    CandidatoPickingDTO,
    CategoriaDTO,
    CrearCategoriaDTO,
    CrearLoteDTO,
    CrearProductoDTO,
    LoteDTO,
    MovimientoDTO,
    OperacionAjusteDTO,
    OperacionEntradaDTO,
    OperacionSalidaDTO,
    OperacionTrasladoDTO,
    ProductoDTO,
    ResumenInventarioDTO,
    StockDetalladoDTO,
    _NO_SUMINISTRADO,
)

CERO = Decimal("0.000")


def _exigir_permiso(actor: Usuario, permiso: str) -> None:
    if not actor.tiene_permiso(permiso):
        raise PermisoDenegadoError(
            mensaje="No cuentas con permisos suficientes para esta operacion de inventario.",
            detalles={"permiso_requerido": permiso},
        )


class CategoriaService(ServicioAplicacionBase):
    def __init__(
        self,
        *,
        repo_categorias: RepositorioCategoriasPort,
        registrador_auditoria: RegistradorAuditoriaPort | None = None,
        unidad_trabajo: UnidadTrabajoPort | None = None,
    ) -> None:
        super().__init__(unidad_trabajo=unidad_trabajo)
        self._repo = repo_categorias
        self._auditoria = registrador_auditoria

    def _a_dto(self, cat: Categoria) -> CategoriaDTO:
        return CategoriaDTO.desde_entidad(
            cat, productos_activos=self._repo.contar_productos_activos(cat.id)
        )

    def listar(
        self, *, filtros: FiltrosCategorias, paginacion: Paginacion, actor: Usuario
    ) -> ResultadoPaginado[CategoriaDTO]:
        _exigir_permiso(actor, "inventario.ver")
        res = self._repo.listar_paginado(filtros, paginacion)
        ids = tuple(i.id for i in res.items)
        conteos = self._repo.contar_productos_activos_por_categorias(ids)
        return ResultadoPaginado(
            items=tuple(
                CategoriaDTO.desde_entidad(
                    i, productos_activos=conteos.get(i.id, 0)
                )
                for i in res.items
            ),
            total=res.total,
            pagina=res.pagina,
            tamano_pagina=res.tamano_pagina,
        )

    def obtener(self, *, categoria_id: UUID, actor: Usuario) -> CategoriaDTO:
        _exigir_permiso(actor, "inventario.ver")
        cat = self._repo.obtener_por_id(categoria_id)
        if cat is None:
            raise CategoriaNoEncontradaError("La categoria solicitada no existe.")
        return self._a_dto(cat)

    def crear(
        self, *, dto: CrearCategoriaDTO, actor: Usuario, ip_origen: str | None = None
    ) -> CategoriaDTO:
        _exigir_permiso(actor, "inventario.gestionar")
        codigo = normalizar_codigo_inv(dto.codigo, "codigo", 30)
        if self._repo.existe_codigo(codigo):
            raise CategoriaDuplicadaError("Ya existe una categoria con ese codigo.")
        cat = Categoria(
            nombre=dto.nombre,
            codigo=codigo,
            descripcion=dto.descripcion,
            activo=dto.activo,
            creado_por_id=actor.id,
            actualizado_por_id=actor.id,
        )
        guardada = self._repo.guardar(cat)
        if self._auditoria:
            self._auditoria.registrar(
                entidad="Categoria",
                entidad_id=guardada.id,
                accion="CREACION",
                actor_id=actor.id,
                datos_nuevos={"codigo": guardada.codigo, "nombre": guardada.nombre},
                ip_origen=ip_origen,
            )
        return self._a_dto(guardada)

    def actualizar(
        self,
        *,
        categoria_id: UUID,
        dto: ActualizarCategoriaDTO,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> CategoriaDTO:
        _exigir_permiso(actor, "inventario.gestionar")
        cat = self._repo.obtener_por_id(categoria_id)
        if cat is None:
            raise CategoriaNoEncontradaError("La categoria solicitada no existe.")
        if dto.codigo is not None:
            codigo = normalizar_codigo_inv(dto.codigo, "codigo", 30)
            if self._repo.existe_codigo(codigo, excluir_id=cat.id):
                raise CategoriaDuplicadaError("Ya existe otra categoria con ese codigo.")
        cat.actualizar_datos(
            nombre=dto.nombre,
            codigo=dto.codigo,
            descripcion=dto.descripcion,
            actor_id=actor.id,
        )
        guardada = self._repo.guardar(cat)
        if self._auditoria:
            self._auditoria.registrar(
                entidad="Categoria",
                entidad_id=guardada.id,
                accion="ACTUALIZACION",
                actor_id=actor.id,
                datos_nuevos={"codigo": guardada.codigo, "nombre": guardada.nombre},
                ip_origen=ip_origen,
            )
        return self._a_dto(guardada)

    def activar(
        self, *, categoria_id: UUID, actor: Usuario, ip_origen: str | None = None
    ) -> CategoriaDTO:
        _exigir_permiso(actor, "inventario.gestionar")
        cat = self._repo.obtener_por_id(categoria_id)
        if cat is None:
            raise CategoriaNoEncontradaError("La categoria solicitada no existe.")
        cat.activar(actor.id)
        guardada = self._repo.guardar(cat)
        if self._auditoria:
            self._auditoria.registrar(
                entidad="Categoria",
                entidad_id=guardada.id,
                accion="ACTIVACION",
                actor_id=actor.id,
                ip_origen=ip_origen,
            )
        return self._a_dto(guardada)

    def desactivar(
        self, *, categoria_id: UUID, actor: Usuario, ip_origen: str | None = None
    ) -> CategoriaDTO:
        _exigir_permiso(actor, "inventario.gestionar")
        cat = self._repo.obtener_por_id(categoria_id)
        if cat is None:
            raise CategoriaNoEncontradaError("La categoria solicitada no existe.")
        activos = self._repo.contar_productos_activos(cat.id)
        if activos > 0:
            raise RestriccionInventarioError(
                f"No se puede desactivar la categoria mientras tenga {activos} producto(s) activo(s)."
            )
        cat.desactivar(actor.id)
        guardada = self._repo.guardar(cat)
        if self._auditoria:
            self._auditoria.registrar(
                entidad="Categoria",
                entidad_id=guardada.id,
                accion="DESACTIVACION",
                actor_id=actor.id,
                ip_origen=ip_origen,
            )
        return self._a_dto(guardada)


class ProductoService(ServicioAplicacionBase):
    def __init__(
        self,
        *,
        repo_productos: RepositorioProductosPort,
        repo_categorias: RepositorioCategoriasPort,
        repo_ubicaciones: RepositorioUbicacionesPort,
        repo_stock: RepositorioStockPort,
        registrador_auditoria: RegistradorAuditoriaPort | None = None,
        unidad_trabajo: UnidadTrabajoPort | None = None,
    ) -> None:
        super().__init__(unidad_trabajo=unidad_trabajo)
        self._repo = repo_productos
        self._repo_categorias = repo_categorias
        self._repo_ubicaciones = repo_ubicaciones
        self._repo_stock = repo_stock
        self._auditoria = registrador_auditoria

    def _enriquecer_lista(self, productos: tuple[Producto, ...]) -> tuple[ProductoDTO, ...]:
        if not productos:
            return ()
        ids = tuple(p.id for p in productos)
        totales = self._repo.obtener_totales_por_producto(ids)
        cat_ids = tuple({p.categoria_id for p in productos})
        ubi_ids = tuple({p.ubicacion_principal_id for p in productos if p.ubicacion_principal_id})
        nombres_cat = self._repo_categorias.obtener_nombres_por_ids(cat_ids)
        codigos_ubi = self._repo_ubicaciones.obtener_codigos_por_ids(ubi_ids)
        resultado: list[ProductoDTO] = []
        for p in productos:
            disp, res, bloq = totales.get(p.id, (CERO, CERO, CERO))
            resultado.append(
                ProductoDTO.desde_entidad(
                    p,
                    categoria_nombre=nombres_cat.get(p.categoria_id, ""),
                    ubicacion_principal_codigo=(
                        codigos_ubi.get(p.ubicacion_principal_id)
                        if p.ubicacion_principal_id
                        else None
                    ),
                    disp=disp,
                    res=res,
                    bloq=bloq,
                )
            )
        return tuple(resultado)

    def listar(
        self, *, filtros: FiltrosProductos, paginacion: Paginacion, actor: Usuario
    ) -> ResultadoPaginado[ProductoDTO]:
        _exigir_permiso(actor, "inventario.ver")
        res = self._repo.listar_paginado(filtros, paginacion)
        return ResultadoPaginado(
            items=self._enriquecer_lista(res.items),
            total=res.total,
            pagina=res.pagina,
            tamano_pagina=res.tamano_pagina,
        )

    def obtener(self, *, producto_id: UUID, actor: Usuario) -> ProductoDTO:
        _exigir_permiso(actor, "inventario.ver")
        p = self._repo.obtener_por_id(producto_id)
        if p is None:
            raise ProductoNoEncontradoError("El producto solicitado no existe.")
        return self._enriquecer_lista((p,))[0]

    def crear(
        self, *, dto: CrearProductoDTO, actor: Usuario, ip_origen: str | None = None
    ) -> ProductoDTO:
        _exigir_permiso(actor, "inventario.gestionar")
        sku = normalizar_codigo_inv(dto.sku, "sku", 50)
        if self._repo.existe_sku(sku):
            raise SkuDuplicadoError(
                mensaje="Ya existe un producto registrado con ese SKU.",
                detalles={"sku": sku},
            )
        cat = self._repo_categorias.obtener_por_id(dto.categoria_id)
        if cat is None:
            raise CategoriaNoEncontradaError("La categoria seleccionada no existe.")
        if not cat.activo:
            raise RestriccionInventarioError("No se puede asignar una categoria inactiva.")

        if dto.ubicacion_principal_id is not None:
            ubi = self._repo_ubicaciones.obtener_por_id(dto.ubicacion_principal_id)
            if ubi is None:
                raise UbicacionNoEncontradaError("La ubicacion principal no existe.")

        producto = Producto(
            sku=sku,
            nombre=dto.nombre,
            categoria_id=cat.id,
            unidad_medida=dto.unidad_medida,
            peso_kg=dto.peso_kg,
            codigo_barras=dto.codigo_barras,
            ubicacion_principal_id=dto.ubicacion_principal_id,
            stock_minimo=dto.stock_minimo,
            requiere_vencimiento=dto.requiere_vencimiento,
            activo=dto.activo,
            creado_por_id=actor.id,
            actualizado_por_id=actor.id,
        )
        guardado = self._repo.guardar(producto)
        if self._auditoria:
            self._auditoria.registrar(
                entidad="Producto",
                entidad_id=guardado.id,
                accion="CREACION",
                actor_id=actor.id,
                datos_nuevos={"sku": guardado.sku, "nombre": guardado.nombre},
                ip_origen=ip_origen,
            )
        return self._enriquecer_lista((guardado,))[0]

    def actualizar(
        self,
        *,
        producto_id: UUID,
        dto: ActualizarProductoDTO,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> ProductoDTO:
        _exigir_permiso(actor, "inventario.gestionar")
        producto = self._repo.obtener_por_id(producto_id)
        if producto is None:
            raise ProductoNoEncontradoError("El producto solicitado no existe.")
        if dto.sku is not None:
            sku = normalizar_codigo_inv(dto.sku, "sku", 50)
            if self._repo.existe_sku(sku, excluir_id=producto.id):
                raise SkuDuplicadoError("Ya existe otro producto con ese SKU.")
        if dto.categoria_id is not None:
            cat = self._repo_categorias.obtener_por_id(dto.categoria_id)
            if cat is None:
                raise CategoriaNoEncontradaError("La categoria seleccionada no existe.")
        if dto.ubicacion_principal_id not in (_NO_SUMINISTRADO, None):
            ubi = self._repo_ubicaciones.obtener_por_id(dto.ubicacion_principal_id)  # type: ignore[arg-type]
            if ubi is None:
                raise UbicacionNoEncontradaError("La ubicacion principal no existe.")

        ubi_param = ... if dto.ubicacion_principal_id is _NO_SUMINISTRADO else dto.ubicacion_principal_id
        cb_param = ... if dto.codigo_barras is _NO_SUMINISTRADO else dto.codigo_barras
        producto.actualizar_datos(
            sku=dto.sku,
            nombre=dto.nombre,
            categoria_id=dto.categoria_id,
            unidad_medida=dto.unidad_medida,
            peso_kg=dto.peso_kg,
            codigo_barras=cb_param,  # type: ignore[arg-type]
            ubicacion_principal_id=ubi_param,  # type: ignore[arg-type]
            stock_minimo=dto.stock_minimo,
            requiere_vencimiento=dto.requiere_vencimiento,
            actor_id=actor.id,
        )
        guardado = self._repo.guardar(producto)
        if self._auditoria:
            self._auditoria.registrar(
                entidad="Producto",
                entidad_id=guardado.id,
                accion="ACTUALIZACION",
                actor_id=actor.id,
                datos_nuevos={"sku": guardado.sku, "nombre": guardado.nombre},
                ip_origen=ip_origen,
            )
        return self._enriquecer_lista((guardado,))[0]

    def activar(
        self, *, producto_id: UUID, actor: Usuario, ip_origen: str | None = None
    ) -> ProductoDTO:
        _exigir_permiso(actor, "inventario.gestionar")
        producto = self._repo.obtener_por_id(producto_id)
        if producto is None:
            raise ProductoNoEncontradoError("El producto solicitado no existe.")
        producto.activar(actor.id)
        guardado = self._repo.guardar(producto)
        if self._auditoria:
            self._auditoria.registrar(
                entidad="Producto",
                entidad_id=guardado.id,
                accion="ACTIVACION",
                actor_id=actor.id,
                ip_origen=ip_origen,
            )
        return self._enriquecer_lista((guardado,))[0]

    def desactivar(
        self, *, producto_id: UUID, actor: Usuario, ip_origen: str | None = None
    ) -> ProductoDTO:
        _exigir_permiso(actor, "inventario.gestionar")
        producto = self._repo.obtener_por_id(producto_id)
        if producto is None:
            raise ProductoNoEncontradoError("El producto solicitado no existe.")
        totales = self._repo.obtener_totales_por_producto((producto.id,))
        disp, res, bloq = totales.get(producto.id, (CERO, CERO, CERO))
        if disp + res + bloq > CERO:
            raise RestriccionInventarioError(
                "No se puede desactivar un producto que aun tiene existencias registradas en almacen."
            )
        producto.desactivar(actor.id)
        guardado = self._repo.guardar(producto)
        if self._auditoria:
            self._auditoria.registrar(
                entidad="Producto",
                entidad_id=guardado.id,
                accion="DESACTIVACION",
                actor_id=actor.id,
                ip_origen=ip_origen,
            )
        return self._enriquecer_lista((guardado,))[0]

    def consultar_existencias(
        self, *, producto_id: UUID, actor: Usuario
    ) -> tuple[StockDetalladoDTO, ...]:
        _exigir_permiso(actor, "inventario.ver")
        if self._repo.obtener_por_id(producto_id) is None:
            raise ProductoNoEncontradoError("El producto solicitado no existe.")
        return tuple(
            StockDetalladoDTO.desde_detalle(d)
            for d in self._repo_stock.listar_por_producto(producto_id)
        )


class LoteService(ServicioAplicacionBase):
    def __init__(
        self,
        *,
        repo_lotes: RepositorioLotesPort,
        repo_productos: RepositorioProductosPort,
        registrador_auditoria: RegistradorAuditoriaPort | None = None,
    ) -> None:
        super().__init__()
        self._repo = repo_lotes
        self._repo_productos = repo_productos
        self._auditoria = registrador_auditoria

    def _enriquecer(self, lotes: tuple[Lote, ...], dias_umbral: int = 30) -> tuple[LoteDTO, ...]:
        if not lotes:
            return ()
        prod_ids = tuple({lote.producto_id for lote in lotes})
        resumen_prods = self._repo_productos.obtener_resumen_basico_por_ids(prod_ids)
        salida: list[LoteDTO] = []
        for lote in lotes:
            sku, nombre = resumen_prods.get(lote.producto_id, ("", ""))
            salida.append(
                LoteDTO.desde_entidad(
                    lote,
                    producto_sku=sku,
                    producto_nombre=nombre,
                    dias_umbral=dias_umbral,
                )
            )
        return tuple(salida)

    def listar(
        self, *, filtros: FiltrosLotes, paginacion: Paginacion, actor: Usuario
    ) -> ResultadoPaginado[LoteDTO]:
        _exigir_permiso(actor, "inventario.ver")
        res = self._repo.listar_paginado(filtros, paginacion)
        return ResultadoPaginado(
            items=self._enriquecer(res.items),
            total=res.total,
            pagina=res.pagina,
            tamano_pagina=res.tamano_pagina,
        )

    def obtener(self, *, lote_id: UUID, actor: Usuario) -> LoteDTO:
        _exigir_permiso(actor, "inventario.ver")
        lote = self._repo.obtener_por_id(lote_id)
        if lote is None:
            raise LoteNoEncontradoError("El lote solicitado no existe.")
        return self._enriquecer((lote,))[0]

    def crear(
        self, *, dto: CrearLoteDTO, actor: Usuario, ip_origen: str | None = None
    ) -> LoteDTO:
        _exigir_permiso(actor, "inventario.gestionar")
        producto = self._repo_productos.obtener_por_id(dto.producto_id)
        if producto is None:
            raise ProductoNoEncontradoError("El producto seleccionado no existe.")
        if not producto.activo:
            raise ProductoInactivoError("No se pueden registrar lotes para un producto inactivo.")
        if producto.requiere_vencimiento and dto.fecha_vencimiento is None:
            raise ValidacionInventarioError(
                "Este producto exige fecha de vencimiento para sus lotes."
            )
        codigo = normalizar_codigo_inv(dto.codigo_lote, "codigo_lote", 60)
        if self._repo.existe_codigo_en_producto(producto.id, codigo):
            raise LoteDuplicadoError("Ya existe un lote con ese codigo para el producto.")

        lote = Lote(
            producto_id=producto.id,
            codigo_lote=codigo,
            fecha_ingreso=dto.fecha_ingreso,
            fecha_vencimiento=dto.fecha_vencimiento,
            estado=dto.estado,
            creado_por_id=actor.id,
            actualizado_por_id=actor.id,
        )
        guardado = self._repo.guardar(lote)
        if self._auditoria:
            self._auditoria.registrar(
                entidad="Lote",
                entidad_id=guardado.id,
                accion="CREACION",
                actor_id=actor.id,
                datos_nuevos={"codigo_lote": guardado.codigo_lote, "producto": producto.sku},
                ip_origen=ip_origen,
            )
        return self._enriquecer((guardado,))[0]

    def actualizar(
        self,
        *,
        lote_id: UUID,
        dto: ActualizarLoteDTO,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> LoteDTO:
        _exigir_permiso(actor, "inventario.gestionar")
        lote = self._repo.obtener_por_id(lote_id)
        if lote is None:
            raise LoteNoEncontradoError("El lote solicitado no existe.")
        if dto.fecha_vencimiento is not _NO_SUMINISTRADO:
            nueva_fecha = dto.fecha_vencimiento  # type: ignore[assignment]
            if nueva_fecha is not None and nueva_fecha < lote.fecha_ingreso:
                raise ValidacionInventarioError(
                    "La fecha de vencimiento no puede ser anterior a la fecha de ingreso."
                )
            lote.fecha_vencimiento = nueva_fecha
        if dto.estado is not None:
            lote.estado = dto.estado
        lote.marcar_actualizacion(usuario_id=actor.id)
        guardado = self._repo.guardar(lote)
        if self._auditoria:
            self._auditoria.registrar(
                entidad="Lote",
                entidad_id=guardado.id,
                accion="ACTUALIZACION",
                actor_id=actor.id,
                datos_nuevos={"estado": guardado.estado.value},
                ip_origen=ip_origen,
            )
        return self._enriquecer((guardado,))[0]

    def listar_proximos_vencer(self, *, dias: int = 30, actor: Usuario) -> tuple[LoteDTO, ...]:
        _exigir_permiso(actor, "inventario.ver")
        return self._enriquecer(self._repo.listar_proximos_vencer(dias=dias), dias_umbral=dias)


class InventarioService(ServicioAplicacionBase):
    """Consultas consolidadas de existencias, alertas, estados de mapa y picking."""

    def __init__(
        self,
        *,
        repo_stock: RepositorioStockPort,
        consulta_picking: ConsultaInventarioPickingPort,
    ) -> None:
        super().__init__()
        self._repo_stock = repo_stock
        self._consulta_picking = consulta_picking

    def listar_existencias(
        self, *, filtros: FiltrosStock, paginacion: Paginacion, actor: Usuario
    ) -> ResultadoPaginado[StockDetalladoDTO]:
        _exigir_permiso(actor, "inventario.ver")
        res = self._repo_stock.listar_detallado_paginado(filtros, paginacion)
        return ResultadoPaginado(
            items=tuple(StockDetalladoDTO.desde_detalle(d) for d in res.items),
            total=res.total,
            pagina=res.pagina,
            tamano_pagina=res.tamano_pagina,
        )

    def existencias_por_ubicacion(
        self, *, ubicacion_id: UUID, actor: Usuario
    ) -> tuple[StockDetalladoDTO, ...]:
        _exigir_permiso(actor, "inventario.ver")
        return tuple(
            StockDetalladoDTO.desde_detalle(d)
            for d in self._repo_stock.listar_por_ubicacion(ubicacion_id)
        )

    def obtener_alertas(self, *, actor: Usuario) -> tuple[AlertaStockDTO, ...]:
        _exigir_permiso(actor, "inventario.ver")
        return tuple(
            AlertaStockDTO.desde_entidad(a)
            for a in self._repo_stock.obtener_alertas_stock()
        )

    def obtener_resumen(
        self, *, actor: Usuario, dias_vencimiento: int = 30
    ) -> ResumenInventarioDTO:
        _exigir_permiso(actor, "inventario.ver")
        return ResumenInventarioDTO.desde_metricas(
            self._repo_stock.obtener_metricas_resumen(dias_vencimiento=dias_vencimiento)
        )

    def obtener_resumen_y_alertas(
        self, *, actor: Usuario, dias_vencimiento: int = 30
    ) -> tuple[ResumenInventarioDTO, tuple[AlertaStockDTO, ...]]:
        _exigir_permiso(actor, "inventario.ver")
        resumen, alertas = self._repo_stock.obtener_metricas_y_alertas(
            dias_vencimiento=dias_vencimiento
        )
        return (
            ResumenInventarioDTO.desde_metricas(resumen),
            tuple(AlertaStockDTO.desde_entidad(a) for a in alertas),
        )

    def obtener_estados_ubicaciones(
        self, *, actor: Usuario, almacen_id: UUID | None = None
    ) -> dict[str, dict[str, object]]:
        _exigir_permiso(actor, "inventario.ver")
        raw = self._repo_stock.obtener_resumen_estado_ubicaciones(almacen_id=almacen_id)
        return {str(k): v for k, v in raw.items()}

    def consultar_candidatos_picking(
        self,
        *,
        producto_id: UUID,
        actor: Usuario,
        almacen_id: UUID | None = None,
    ) -> tuple[CandidatoPickingDTO, ...]:
        _exigir_permiso(actor, "inventario.ver")
        return tuple(
            CandidatoPickingDTO.desde_entidad(c)
            for c in self._consulta_picking.obtener_candidatos_por_producto(
                producto_id=producto_id, almacen_id=almacen_id
            )
        )


class MovimientoInventarioService(ServicioAplicacionBase):
    """Operaciones transaccionales atomicas con select_for_update y trazabilidad."""

    def __init__(
        self,
        *,
        repo_movimientos: RepositorioMovimientosPort,
        repo_stock: RepositorioStockPort,
        repo_productos: RepositorioProductosPort,
        repo_lotes: RepositorioLotesPort,
        repo_ubicaciones: RepositorioUbicacionesPort,
        registrador_auditoria: RegistradorAuditoriaPort | None = None,
        unidad_trabajo: UnidadTrabajoPort | None = None,
        publicador_eventos: PublicadorEventosPort | None = None,
    ) -> None:
        super().__init__(
            unidad_trabajo=unidad_trabajo,
            publicador_eventos=publicador_eventos,
        )
        self._repo = repo_movimientos
        self._repo_stock = repo_stock
        self._repo_productos = repo_productos
        self._repo_lotes = repo_lotes
        self._repo_ubicaciones = repo_ubicaciones
        self._auditoria = registrador_auditoria

    def _validar_producto_y_lote(
        self,
        *,
        producto_id: UUID,
        lote_id: UUID | None,
        es_salida: bool,
    ) -> tuple[Producto, Lote | None]:
        producto = self._repo_productos.obtener_por_id(producto_id)
        if producto is None:
            raise ProductoNoEncontradoError("El producto seleccionado no existe.")
        if not producto.activo:
            raise ProductoInactivoError(
                "No se pueden realizar movimientos con un producto inactivo."
            )
        lote: Lote | None = None
        if lote_id is not None:
            lote = self._repo_lotes.obtener_por_id(lote_id)
            if lote is None or lote.producto_id != producto.id:
                raise LoteNoEncontradoError(
                    "El lote seleccionado no existe o no pertenece al producto."
                )
            if es_salida and not lote.es_operable_para_salida():
                raise LoteNoOperableError(
                    "El lote seleccionado no esta disponible para salida (bloqueado o vencido)."
                )
            if not es_salida and not lote.es_operable_para_entrada():
                raise LoteNoOperableError(
                    "No se pueden ingresar existencias en un lote vencido."
                )
        elif producto.requiere_vencimiento:
            raise ValidacionInventarioError(
                "Este producto requiere especificar un lote con trazabilidad de vencimiento."
            )
        return producto, lote

    def _validar_ubicacion(self, ubicacion_id: UUID, *, exigir_activa: bool):
        ubicacion = self._repo_ubicaciones.obtener_por_id(ubicacion_id)
        if ubicacion is None:
            raise UbicacionNoEncontradaError("La ubicacion especificada no existe.")
        if exigir_activa and not ubicacion.activo:
            raise UbicacionInactivaError(
                f"La ubicacion {ubicacion.codigo_ubicacion} esta desactivada y no admite nuevas existencias."
            )
        return ubicacion

    def listar(
        self, *, filtros: FiltrosMovimientos, paginacion: Paginacion, actor: Usuario
    ) -> ResultadoPaginado[MovimientoDTO]:
        _exigir_permiso(actor, "inventario.ver")
        res = self._repo.listar_paginado(filtros, paginacion)
        return ResultadoPaginado(
            items=tuple(MovimientoDTO.desde_detalle(d) for d in res.items),
            total=res.total,
            pagina=res.pagina,
            tamano_pagina=res.tamano_pagina,
        )

    def obtener(self, *, movimiento_id: UUID, actor: Usuario) -> MovimientoDTO:
        _exigir_permiso(actor, "inventario.ver")
        det = self._repo.obtener_por_id(movimiento_id)
        if det is None:
            raise MovimientoNoEncontradoError("El movimiento solicitado no existe.")
        return MovimientoDTO.desde_detalle(det)

    def _normalizar_clave_idempotencia(self, clave: str | None) -> str | None:
        if clave is None:
            return None
        limpia = clave.strip()[:120]
        return limpia if limpia else None

    def _buscar_idempotente(
        self,
        *,
        usuario_id: UUID,
        clave: str | None,
        esperado: MovimientoInventario,
    ) -> MovimientoDTO | None:
        if not clave:
            return None
        previo = self._repo.obtener_por_clave_idempotencia(
            usuario_id=usuario_id, clave_idempotencia=clave
        )
        if previo is None:
            return None
        m = previo.movimiento
        coincide = (
            m.tipo == esperado.tipo
            and m.producto_id == esperado.producto_id
            and m.lote_id == esperado.lote_id
            and m.ubicacion_origen_id == esperado.ubicacion_origen_id
            and m.ubicacion_destino_id == esperado.ubicacion_destino_id
            and m.cantidad == esperado.cantidad
        )
        if not coincide:
            raise ConflictoEstadoError(
                mensaje="La clave de idempotencia ya fue utilizada para un movimiento distinto.",
                codigo="CLAVE_IDEMPOTENCIA_CONFLICTO",
                detalles={"movimiento_existente_id": str(m.id)},
            )
        return MovimientoDTO.desde_detalle(previo)

    def registrar_entrada(
        self,
        *,
        dto: OperacionEntradaDTO,
        actor: Usuario,
        tipo: TipoMovimiento = TipoMovimiento.ENTRADA,
        ip_origen: str | None = None,
    ) -> MovimientoDTO:
        _exigir_permiso(actor, "inventario.gestionar")
        producto, lote = self._validar_producto_y_lote(
            producto_id=dto.producto_id, lote_id=dto.lote_id, es_salida=False
        )
        destino = self._validar_ubicacion(dto.ubicacion_destino_id, exigir_activa=True)
        clave = self._normalizar_clave_idempotencia(dto.clave_idempotencia)

        mov = MovimientoInventario(
            producto_id=producto.id,
            lote_id=lote.id if lote else None,
            ubicacion_destino_id=destino.id,
            tipo=tipo,
            cantidad=dto.cantidad,
            usuario_id=actor.id,
            motivo=dto.motivo,
            referencia_documental=dto.referencia_documental,
            clave_idempotencia=clave,
            creado_por_id=actor.id,
            actualizado_por_id=actor.id,
        )

        repetido = self._buscar_idempotente(usuario_id=actor.id, clave=clave, esperado=mov)
        if repetido is not None:
            return repetido

        resultado_idempotente: MovimientoDTO | None = None

        def _ejecutar() -> MovimientoInventario | None:
            nonlocal resultado_idempotente
            stock = self._repo_stock.obtener_o_crear_para_actualizar(
                producto_id=producto.id,
                ubicacion_id=destino.id,
                lote_id=lote.id if lote else None,
            )
            repetido_tras_bloqueo = self._buscar_idempotente(
                usuario_id=actor.id, clave=clave, esperado=mov
            )
            if repetido_tras_bloqueo is not None:
                resultado_idempotente = repetido_tras_bloqueo
                return None

            stock.aplicar_entrada(mov.cantidad, actor_id=actor.id)
            self._repo_stock.guardar(stock)
            if lote and lote.estado == EstadoLote.AGOTADO:
                lote.estado = EstadoLote.DISPONIBLE
                self._repo_lotes.guardar(lote)
            guardado = self._repo.guardar(mov)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="MovimientoInventario",
                    entidad_id=guardado.id,
                    accion="CREACION",
                    actor_id=actor.id,
                    datos_nuevos={
                        "tipo": mov.tipo.value,
                        "sku": producto.sku,
                        "cantidad": str(mov.cantidad),
                        "destino": destino.codigo_ubicacion,
                    },
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _ejecutar()
        else:
            guardado = _ejecutar()

        if resultado_idempotente is not None:
            return resultado_idempotente
        assert guardado is not None
        self._publicar_evento_movimiento(guardado, producto.sku)
        return self.obtener(movimiento_id=guardado.id, actor=actor)

    def registrar_salida(
        self,
        *,
        dto: OperacionSalidaDTO,
        actor: Usuario,
        tipo: TipoMovimiento = TipoMovimiento.SALIDA,
        ip_origen: str | None = None,
    ) -> MovimientoDTO:
        _exigir_permiso(actor, "inventario.gestionar")
        producto, lote = self._validar_producto_y_lote(
            producto_id=dto.producto_id, lote_id=dto.lote_id, es_salida=True
        )
        origen = self._validar_ubicacion(dto.ubicacion_origen_id, exigir_activa=False)
        clave = self._normalizar_clave_idempotencia(dto.clave_idempotencia)

        mov = MovimientoInventario(
            producto_id=producto.id,
            lote_id=lote.id if lote else None,
            ubicacion_origen_id=origen.id,
            tipo=tipo,
            cantidad=dto.cantidad,
            usuario_id=actor.id,
            motivo=dto.motivo,
            referencia_documental=dto.referencia_documental,
            clave_idempotencia=clave,
            creado_por_id=actor.id,
            actualizado_por_id=actor.id,
        )

        repetido = self._buscar_idempotente(usuario_id=actor.id, clave=clave, esperado=mov)
        if repetido is not None:
            return repetido

        resultado_idempotente: MovimientoDTO | None = None

        def _ejecutar() -> MovimientoInventario | None:
            nonlocal resultado_idempotente
            stock = self._repo_stock.obtener_para_actualizar(
                producto_id=producto.id,
                ubicacion_id=origen.id,
                lote_id=lote.id if lote else None,
            )
            repetido_tras_bloqueo = self._buscar_idempotente(
                usuario_id=actor.id, clave=clave, esperado=mov
            )
            if repetido_tras_bloqueo is not None:
                resultado_idempotente = repetido_tras_bloqueo
                return None

            if stock is None:
                from dominio.inventario.excepciones import StockInsuficienteError

                raise StockInsuficienteError(
                    "No existe stock disponible para el producto y lote en la ubicacion origen."
                )
            stock.aplicar_salida(mov.cantidad, actor_id=actor.id)
            self._repo_stock.guardar(stock)
            guardado = self._repo.guardar(mov)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="MovimientoInventario",
                    entidad_id=guardado.id,
                    accion="CREACION",
                    actor_id=actor.id,
                    datos_nuevos={
                        "tipo": mov.tipo.value,
                        "sku": producto.sku,
                        "cantidad": str(mov.cantidad),
                        "origen": origen.codigo_ubicacion,
                    },
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _ejecutar()
        else:
            guardado = _ejecutar()

        if resultado_idempotente is not None:
            return resultado_idempotente
        assert guardado is not None
        self._publicar_evento_movimiento(guardado, producto.sku)
        return self.obtener(movimiento_id=guardado.id, actor=actor)

    def registrar_ajuste(
        self,
        *,
        dto: OperacionAjusteDTO,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> MovimientoDTO:
        if dto.tipo == TipoMovimiento.AJUSTE_POSITIVO:
            return self.registrar_entrada(
                dto=OperacionEntradaDTO(
                    producto_id=dto.producto_id,
                    ubicacion_destino_id=dto.ubicacion_id,
                    cantidad=dto.cantidad,
                    motivo=dto.motivo,
                    lote_id=dto.lote_id,
                    referencia_documental=dto.referencia_documental,
                    clave_idempotencia=dto.clave_idempotencia,
                ),
                actor=actor,
                tipo=TipoMovimiento.AJUSTE_POSITIVO,
                ip_origen=ip_origen,
            )
        if dto.tipo == TipoMovimiento.AJUSTE_NEGATIVO:
            return self.registrar_salida(
                dto=OperacionSalidaDTO(
                    producto_id=dto.producto_id,
                    ubicacion_origen_id=dto.ubicacion_id,
                    cantidad=dto.cantidad,
                    motivo=dto.motivo,
                    lote_id=dto.lote_id,
                    referencia_documental=dto.referencia_documental,
                    clave_idempotencia=dto.clave_idempotencia,
                ),
                actor=actor,
                tipo=TipoMovimiento.AJUSTE_NEGATIVO,
                ip_origen=ip_origen,
            )
        raise ValidacionInventarioError(
            "El tipo de ajuste debe ser AJUSTE_POSITIVO o AJUSTE_NEGATIVO."
        )

    def registrar_traslado(
        self,
        *,
        dto: OperacionTrasladoDTO,
        actor: Usuario,
        ip_origen: str | None = None,
    ) -> MovimientoDTO:
        _exigir_permiso(actor, "inventario.gestionar")
        producto, lote = self._validar_producto_y_lote(
            producto_id=dto.producto_id, lote_id=dto.lote_id, es_salida=True
        )
        origen = self._validar_ubicacion(dto.ubicacion_origen_id, exigir_activa=False)
        destino = self._validar_ubicacion(dto.ubicacion_destino_id, exigir_activa=True)
        clave = self._normalizar_clave_idempotencia(dto.clave_idempotencia)

        mov = MovimientoInventario(
            producto_id=producto.id,
            lote_id=lote.id if lote else None,
            ubicacion_origen_id=origen.id,
            ubicacion_destino_id=destino.id,
            tipo=TipoMovimiento.TRASLADO,
            cantidad=dto.cantidad,
            usuario_id=actor.id,
            motivo=dto.motivo,
            referencia_documental=dto.referencia_documental,
            clave_idempotencia=clave,
            creado_por_id=actor.id,
            actualizado_por_id=actor.id,
        )

        repetido = self._buscar_idempotente(usuario_id=actor.id, clave=clave, esperado=mov)
        if repetido is not None:
            return repetido

        resultado_idempotente: MovimientoDTO | None = None

        def _ejecutar() -> MovimientoInventario | None:
            nonlocal resultado_idempotente
            lote_uuid = lote.id if lote else None
            # Bloqueo deterministico por ID para prevenir deadlocks en traslados concurrentes.
            if str(origen.id) < str(destino.id):
                stock_origen = self._repo_stock.obtener_para_actualizar(
                    producto_id=producto.id, ubicacion_id=origen.id, lote_id=lote_uuid
                )
                stock_destino = self._repo_stock.obtener_o_crear_para_actualizar(
                    producto_id=producto.id, ubicacion_id=destino.id, lote_id=lote_uuid
                )
            else:
                stock_destino = self._repo_stock.obtener_o_crear_para_actualizar(
                    producto_id=producto.id, ubicacion_id=destino.id, lote_id=lote_uuid
                )
                stock_origen = self._repo_stock.obtener_para_actualizar(
                    producto_id=producto.id, ubicacion_id=origen.id, lote_id=lote_uuid
                )

            repetido_tras_bloqueo = self._buscar_idempotente(
                usuario_id=actor.id, clave=clave, esperado=mov
            )
            if repetido_tras_bloqueo is not None:
                resultado_idempotente = repetido_tras_bloqueo
                return None

            if stock_origen is None:
                from dominio.inventario.excepciones import StockInsuficienteError

                raise StockInsuficienteError(
                    "No existe stock en la ubicacion origen para trasladar."
                )

            stock_origen.aplicar_salida(mov.cantidad, actor_id=actor.id)
            stock_destino.aplicar_entrada(mov.cantidad, actor_id=actor.id)
            self._repo_stock.guardar(stock_origen)
            self._repo_stock.guardar(stock_destino)

            guardado = self._repo.guardar(mov)
            if self._auditoria:
                self._auditoria.registrar(
                    entidad="MovimientoInventario",
                    entidad_id=guardado.id,
                    accion="CREACION",
                    actor_id=actor.id,
                    datos_nuevos={
                        "tipo": mov.tipo.value,
                        "sku": producto.sku,
                        "cantidad": str(mov.cantidad),
                        "origen": origen.codigo_ubicacion,
                        "destino": destino.codigo_ubicacion,
                    },
                    ip_origen=ip_origen,
                )
            return guardado

        if self._unidad_trabajo is not None:
            with self._unidad_trabajo:
                guardado = _ejecutar()
        else:
            guardado = _ejecutar()

        if resultado_idempotente is not None:
            return resultado_idempotente
        assert guardado is not None
        self._publicar_evento_movimiento(guardado, producto.sku)
        return self.obtener(movimiento_id=guardado.id, actor=actor)

    def _publicar_evento_movimiento(
        self, mov: MovimientoInventario, sku: str
    ) -> None:
        if self._publicador_eventos is not None:
            self._publicador_eventos.publicar(
                EventoDominio(
                    nombre="inventario.movimiento_registrado",
                    agregado_id=mov.id,
                    datos={"tipo": mov.tipo.value, "sku": sku, "cantidad": str(mov.cantidad)},
                )
            )


ServicioInventario = InventarioService
