"""Adaptadores Django ORM de inventario, existencias, movimientos y consulta picking."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

from django.db.models import Count, F, Q, Sum
from django.db.models.functions import Coalesce

from dominio.inventario.entidades import (
    Categoria,
    EstadoLote,
    Lote,
    MovimientoInventario,
    Producto,
    StockUbicacion,
    TipoMovimiento,
    seleccionar_estrategia_lote,
)
from dominio.inventario.puertos import (
    AlertaStockProducto,
    CandidatoPicking,
    FiltrosCategorias,
    FiltrosLotes,
    FiltrosMovimientos,
    FiltrosProductos,
    FiltrosStock,
    MovimientoDetallado,
    ResumenInventarioMetricas,
    StockDetallado,
)
from dominio.shared.value_objects import Paginacion, ResultadoPaginado

from .almacenes_models import UbicacionORM
from .inventario_models import (
    CategoriaORM,
    LoteORM,
    MovimientoInventarioORM,
    ProductoORM,
    StockUbicacionORM,
)
from .repositorios_base import RepositorioORMBase

CERO = Decimal("0.000")


class RepositorioCategoriasDjango(RepositorioORMBase[Categoria, CategoriaORM]):
    modelo_orm = CategoriaORM
    nombre_entidad_auditoria = "Categoria"

    def _a_dominio(self, m: CategoriaORM) -> Categoria:
        return Categoria(
            id=m.id,
            nombre=m.nombre,
            codigo=m.codigo,
            descripcion=m.descripcion,
            activo=m.activo,
            creado_en=m.creado_en,
            actualizado_en=m.actualizado_en,
            creado_por_id=m.creado_por_id,
            actualizado_por_id=m.actualizado_por_id,
            eliminado=m.eliminado,
            eliminado_en=m.eliminado_en,
            eliminado_por_id=m.eliminado_por_id,
        )

    def _aplicar_a_modelo(self, e: Categoria, m: CategoriaORM) -> CategoriaORM:
        m.nombre = e.nombre
        m.codigo = e.codigo
        m.descripcion = e.descripcion
        m.activo = e.activo
        return m

    def guardar(self, entidad: Categoria) -> Categoria:
        instancia = CategoriaORM.todos_los_registros.filter(id=entidad.id).first()
        if instancia is None:
            instancia = CategoriaORM(id=entidad.id)
        instancia = self._aplicar_a_modelo(entidad, instancia)
        instancia.creado_por_id = entidad.creado_por_id
        instancia.actualizado_por_id = entidad.actualizado_por_id
        instancia.eliminado = entidad.eliminado
        instancia.eliminado_en = entidad.eliminado_en
        instancia.eliminado_por_id = entidad.eliminado_por_id
        instancia.save()
        return self._a_dominio(instancia)

    def existe_codigo(self, codigo: str, excluir_id: UUID | None = None) -> bool:
        qs = CategoriaORM.todos_los_registros.filter(codigo__iexact=codigo.strip())
        if excluir_id is not None:
            qs = qs.exclude(id=excluir_id)
        return qs.exists()

    def contar_productos_activos(self, categoria_id: UUID) -> int:
        return ProductoORM.objects.filter(categoria_id=categoria_id, activo=True).count()

    def contar_productos_activos_por_categorias(
        self, categoria_ids: tuple[UUID, ...]
    ) -> dict[UUID, int]:
        if not categoria_ids:
            return {}
        filas = (
            ProductoORM.objects.filter(categoria_id__in=categoria_ids, activo=True)
            .values("categoria_id")
            .annotate(total=Count("id"))
        )
        return {fila["categoria_id"]: int(fila["total"]) for fila in filas}

    def obtener_nombres_por_ids(
        self, categoria_ids: tuple[UUID, ...]
    ) -> dict[UUID, str]:
        if not categoria_ids:
            return {}
        return dict(
            CategoriaORM.todos_los_registros.filter(id__in=categoria_ids).values_list(
                "id", "nombre"
            )
        )

    def listar_paginado(
        self, filtros: FiltrosCategorias, paginacion: Paginacion
    ) -> ResultadoPaginado[Categoria]:
        qs = CategoriaORM.objects.all()
        if filtros.busqueda:
            t = filtros.busqueda.strip()
            qs = qs.filter(Q(nombre__icontains=t) | Q(codigo__icontains=t))
        if filtros.activo is not None:
            qs = qs.filter(activo=filtros.activo)
        total = qs.count()
        filas = qs.order_by("nombre")[
            paginacion.desplazamiento : paginacion.desplazamiento + paginacion.tamano_pagina
        ]
        return ResultadoPaginado(
            items=tuple(self._a_dominio(f) for f in filas),
            total=total,
            pagina=paginacion.pagina,
            tamano_pagina=paginacion.tamano_pagina,
        )


class RepositorioProductosDjango(RepositorioORMBase[Producto, ProductoORM]):
    modelo_orm = ProductoORM
    nombre_entidad_auditoria = "Producto"

    def _a_dominio(self, m: ProductoORM) -> Producto:
        return Producto(
            id=m.id,
            sku=m.sku,
            nombre=m.nombre,
            categoria_id=m.categoria_id,
            unidad_medida=m.unidad_medida,
            peso_kg=m.peso_kg,
            codigo_barras=m.codigo_barras,
            ubicacion_principal_id=m.ubicacion_principal_id,
            stock_minimo=m.stock_minimo,
            requiere_vencimiento=m.requiere_vencimiento,
            activo=m.activo,
            creado_en=m.creado_en,
            actualizado_en=m.actualizado_en,
            creado_por_id=m.creado_por_id,
            actualizado_por_id=m.actualizado_por_id,
            eliminado=m.eliminado,
            eliminado_en=m.eliminado_en,
            eliminado_por_id=m.eliminado_por_id,
        )

    def _aplicar_a_modelo(self, e: Producto, m: ProductoORM) -> ProductoORM:
        m.sku = e.sku
        m.nombre = e.nombre
        m.categoria_id = e.categoria_id
        m.unidad_medida = e.unidad_medida
        m.peso_kg = e.peso_kg
        m.codigo_barras = e.codigo_barras
        m.ubicacion_principal_id = e.ubicacion_principal_id
        m.stock_minimo = e.stock_minimo
        m.requiere_vencimiento = e.requiere_vencimiento
        m.activo = e.activo
        return m

    def guardar(self, entidad: Producto) -> Producto:
        instancia = ProductoORM.todos_los_registros.filter(id=entidad.id).first()
        if instancia is None:
            instancia = ProductoORM(id=entidad.id)
        instancia = self._aplicar_a_modelo(entidad, instancia)
        instancia.creado_por_id = entidad.creado_por_id
        instancia.actualizado_por_id = entidad.actualizado_por_id
        instancia.eliminado = entidad.eliminado
        instancia.eliminado_en = entidad.eliminado_en
        instancia.eliminado_por_id = entidad.eliminado_por_id
        instancia.save()
        return self._a_dominio(instancia)

    def existe_sku(self, sku: str, excluir_id: UUID | None = None) -> bool:
        qs = ProductoORM.todos_los_registros.filter(sku__iexact=sku.strip())
        if excluir_id is not None:
            qs = qs.exclude(id=excluir_id)
        return qs.exists()

    def listar_paginado(
        self, filtros: FiltrosProductos, paginacion: Paginacion
    ) -> ResultadoPaginado[Producto]:
        qs = ProductoORM.objects.select_related("categoria", "ubicacion_principal")
        if filtros.busqueda:
            t = filtros.busqueda.strip()
            qs = qs.filter(
                Q(sku__icontains=t) | Q(nombre__icontains=t) | Q(codigo_barras__icontains=t)
            )
        if filtros.categoria_id is not None:
            qs = qs.filter(categoria_id=filtros.categoria_id)
        if filtros.activo is not None:
            qs = qs.filter(activo=filtros.activo)
        total = qs.count()
        filas = qs.order_by("sku")[
            paginacion.desplazamiento : paginacion.desplazamiento + paginacion.tamano_pagina
        ]
        return ResultadoPaginado(
            items=tuple(self._a_dominio(f) for f in filas),
            total=total,
            pagina=paginacion.pagina,
            tamano_pagina=paginacion.tamano_pagina,
        )

    def obtener_totales_por_producto(
        self, producto_ids: tuple[UUID, ...]
    ) -> dict[UUID, tuple[Decimal, Decimal, Decimal]]:
        if not producto_ids:
            return {}
        filas = (
            StockUbicacionORM.objects.filter(producto_id__in=producto_ids)
            .values("producto_id")
            .annotate(
                disp=Coalesce(Sum("cantidad_disponible"), CERO),
                res=Coalesce(Sum("cantidad_reservada"), CERO),
                bloq=Coalesce(Sum("cantidad_bloqueada"), CERO),
            )
        )
        return {
            fila["producto_id"]: (fila["disp"], fila["res"], fila["bloq"])
            for fila in filas
        }

    def obtener_resumen_basico_por_ids(
        self, producto_ids: tuple[UUID, ...]
    ) -> dict[UUID, tuple[str, str]]:
        if not producto_ids:
            return {}
        filas = ProductoORM.todos_los_registros.filter(id__in=producto_ids).values_list(
            "id", "sku", "nombre"
        )
        return {pid: (sku, nombre) for pid, sku, nombre in filas}


class RepositorioLotesDjango(RepositorioORMBase[Lote, LoteORM]):
    modelo_orm = LoteORM
    nombre_entidad_auditoria = "Lote"

    def _a_dominio(self, m: LoteORM) -> Lote:
        return Lote(
            id=m.id,
            producto_id=m.producto_id,
            codigo_lote=m.codigo_lote,
            fecha_ingreso=m.fecha_ingreso,
            fecha_vencimiento=m.fecha_vencimiento,
            estado=EstadoLote(m.estado),
            creado_en=m.creado_en,
            actualizado_en=m.actualizado_en,
            creado_por_id=m.creado_por_id,
            actualizado_por_id=m.actualizado_por_id,
            eliminado=m.eliminado,
            eliminado_en=m.eliminado_en,
            eliminado_por_id=m.eliminado_por_id,
        )

    def _aplicar_a_modelo(self, e: Lote, m: LoteORM) -> LoteORM:
        m.producto_id = e.producto_id
        m.codigo_lote = e.codigo_lote
        m.fecha_ingreso = e.fecha_ingreso
        m.fecha_vencimiento = e.fecha_vencimiento
        m.estado = e.estado.value
        return m

    def guardar(self, entidad: Lote) -> Lote:
        instancia = LoteORM.todos_los_registros.filter(id=entidad.id).first()
        if instancia is None:
            instancia = LoteORM(id=entidad.id)
        instancia = self._aplicar_a_modelo(entidad, instancia)
        instancia.creado_por_id = entidad.creado_por_id
        instancia.actualizado_por_id = entidad.actualizado_por_id
        instancia.eliminado = entidad.eliminado
        instancia.eliminado_en = entidad.eliminado_en
        instancia.eliminado_por_id = entidad.eliminado_por_id
        instancia.save()
        return self._a_dominio(instancia)

    def existe_codigo_en_producto(
        self, producto_id: UUID, codigo_lote: str, excluir_id: UUID | None = None
    ) -> bool:
        qs = LoteORM.objects.filter(
            producto_id=producto_id, codigo_lote__iexact=codigo_lote.strip()
        )
        if excluir_id is not None:
            qs = qs.exclude(id=excluir_id)
        return qs.exists()

    def listar_paginado(
        self, filtros: FiltrosLotes, paginacion: Paginacion
    ) -> ResultadoPaginado[Lote]:
        qs = LoteORM.objects.select_related("producto")
        if filtros.producto_id is not None:
            qs = qs.filter(producto_id=filtros.producto_id)
        if filtros.estado is not None:
            qs = qs.filter(estado=filtros.estado.value)
        if filtros.busqueda:
            t = filtros.busqueda.strip()
            qs = qs.filter(
                Q(codigo_lote__icontains=t)
                | Q(producto__sku__icontains=t)
                | Q(producto__nombre__icontains=t)
            )
        if filtros.proximos_vencer_dias is not None:
            hoy = date.today()
            limite = hoy + timedelta(days=filtros.proximos_vencer_dias)
            qs = qs.filter(
                fecha_vencimiento__isnull=False,
                fecha_vencimiento__gte=hoy,
                fecha_vencimiento__lte=limite,
            )
        total = qs.count()
        filas = qs.order_by(
            F("fecha_vencimiento").asc(nulls_last=True),
            "fecha_ingreso",
            "codigo_lote",
        )[paginacion.desplazamiento : paginacion.desplazamiento + paginacion.tamano_pagina]
        return ResultadoPaginado(
            items=tuple(self._a_dominio(f) for f in filas),
            total=total,
            pagina=paginacion.pagina,
            tamano_pagina=paginacion.tamano_pagina,
        )

    def listar_proximos_vencer(self, dias: int = 30) -> tuple[Lote, ...]:
        hoy = date.today()
        limite = hoy + timedelta(days=dias)
        qs = (
            LoteORM.objects.select_related("producto")
            .filter(
                fecha_vencimiento__isnull=False,
                fecha_vencimiento__gte=hoy,
                fecha_vencimiento__lte=limite,
            )
            .exclude(estado=LoteORM.Estado.AGOTADO)
            .order_by("fecha_vencimiento", "codigo_lote")
        )
        return tuple(self._a_dominio(f) for f in qs)


def _mapear_stock_detallado(s: StockUbicacionORM) -> StockDetallado:
    return StockDetallado(
        stock_id=s.id,
        producto_id=s.producto_id,
        sku=s.producto.sku,
        producto_nombre=s.producto.nombre,
        unidad_medida=s.producto.unidad_medida,
        peso_kg=s.producto.peso_kg,
        stock_minimo=s.producto.stock_minimo,
        almacen_id=s.ubicacion.almacen_id,
        almacen_codigo=s.ubicacion.almacen.codigo,
        almacen_nombre=s.ubicacion.almacen.nombre,
        pasillo_id=s.ubicacion.pasillo_id,
        pasillo_codigo=s.ubicacion.pasillo.codigo,
        orden_pasillo=s.ubicacion.pasillo.orden_secuencia,
        estante=s.ubicacion.estante,
        nivel=s.ubicacion.nivel,
        ubicacion_id=s.ubicacion_id,
        codigo_ubicacion=s.ubicacion.codigo_ubicacion,
        ubicacion_activa=s.ubicacion.activo,
        lote_id=s.lote_id,
        codigo_lote=s.lote.codigo_lote if s.lote else None,
        fecha_ingreso_lote=s.lote.fecha_ingreso if s.lote else None,
        fecha_vencimiento_lote=s.lote.fecha_vencimiento if s.lote else None,
        estado_lote=s.lote.estado if s.lote else None,
        cantidad_disponible=s.cantidad_disponible,
        cantidad_reservada=s.cantidad_reservada,
        cantidad_bloqueada=s.cantidad_bloqueada,
        actualizado_en=s.actualizado_en,
    )


class RepositorioStockDjango(RepositorioORMBase[StockUbicacion, StockUbicacionORM]):
    modelo_orm = StockUbicacionORM
    nombre_entidad_auditoria = "StockUbicacion"

    def _a_dominio(self, m: StockUbicacionORM) -> StockUbicacion:
        return StockUbicacion(
            id=m.id,
            producto_id=m.producto_id,
            ubicacion_id=m.ubicacion_id,
            lote_id=m.lote_id,
            cantidad_disponible=m.cantidad_disponible,
            cantidad_reservada=m.cantidad_reservada,
            cantidad_bloqueada=m.cantidad_bloqueada,
            creado_en=m.creado_en,
            actualizado_en=m.actualizado_en,
            creado_por_id=m.creado_por_id,
            actualizado_por_id=m.actualizado_por_id,
            eliminado=m.eliminado,
            eliminado_en=m.eliminado_en,
            eliminado_por_id=m.eliminado_por_id,
        )

    def _aplicar_a_modelo(self, e: StockUbicacion, m: StockUbicacionORM) -> StockUbicacionORM:
        m.producto_id = e.producto_id
        m.ubicacion_id = e.ubicacion_id
        m.lote_id = e.lote_id
        m.cantidad_disponible = e.cantidad_disponible
        m.cantidad_reservada = e.cantidad_reservada
        m.cantidad_bloqueada = e.cantidad_bloqueada
        return m

    def guardar(self, entidad: StockUbicacion) -> StockUbicacion:
        instancia = StockUbicacionORM.todos_los_registros.filter(id=entidad.id).first()
        if instancia is None:
            instancia = StockUbicacionORM(id=entidad.id)
        instancia = self._aplicar_a_modelo(entidad, instancia)
        instancia.creado_por_id = entidad.creado_por_id
        instancia.actualizado_por_id = entidad.actualizado_por_id
        instancia.eliminado = entidad.eliminado
        instancia.eliminado_en = entidad.eliminado_en
        instancia.eliminado_por_id = entidad.eliminado_por_id
        instancia.save()
        return self._a_dominio(instancia)

    def obtener_para_actualizar(
        self, *, producto_id: UUID, ubicacion_id: UUID, lote_id: UUID | None
    ) -> StockUbicacion | None:
        qs = StockUbicacionORM.objects.select_for_update().filter(
            producto_id=producto_id, ubicacion_id=ubicacion_id
        )
        qs = qs.filter(lote_id=lote_id) if lote_id is not None else qs.filter(lote__isnull=True)
        instancia = qs.first()
        return self._a_dominio(instancia) if instancia else None

    def obtener_o_crear_para_actualizar(
        self, *, producto_id: UUID, ubicacion_id: UUID, lote_id: UUID | None
    ) -> StockUbicacion:
        existente = self.obtener_para_actualizar(
            producto_id=producto_id, ubicacion_id=ubicacion_id, lote_id=lote_id
        )
        if existente is not None:
            return existente
        nuevo, _ = StockUbicacionORM.objects.select_for_update().get_or_create(
            producto_id=producto_id,
            ubicacion_id=ubicacion_id,
            lote_id=lote_id,
            eliminado=False,
            defaults={
                "cantidad_disponible": CERO,
                "cantidad_reservada": CERO,
                "cantidad_bloqueada": CERO,
            },
        )
        return self._a_dominio(nuevo)

    def _base_detallado(self):
        return StockUbicacionORM.objects.select_related(
            "producto",
            "lote",
            "ubicacion",
            "ubicacion__almacen",
            "ubicacion__pasillo",
        )

    def listar_detallado_paginado(
        self, filtros: FiltrosStock, paginacion: Paginacion
    ) -> ResultadoPaginado[StockDetallado]:
        qs = self._base_detallado()
        if filtros.producto_id is not None:
            qs = qs.filter(producto_id=filtros.producto_id)
        if filtros.ubicacion_id is not None:
            qs = qs.filter(ubicacion_id=filtros.ubicacion_id)
        if filtros.almacen_id is not None:
            qs = qs.filter(ubicacion__almacen_id=filtros.almacen_id)
        if filtros.pasillo_id is not None:
            qs = qs.filter(ubicacion__pasillo_id=filtros.pasillo_id)
        if filtros.estante:
            qs = qs.filter(ubicacion__estante__iexact=filtros.estante.strip())
        if filtros.nivel is not None:
            qs = qs.filter(ubicacion__nivel=filtros.nivel)
        if filtros.lote_id is not None:
            qs = qs.filter(lote_id=filtros.lote_id)
        if filtros.solo_con_stock:
            qs = qs.filter(
                Q(cantidad_disponible__gt=0)
                | Q(cantidad_reservada__gt=0)
                | Q(cantidad_bloqueada__gt=0)
            )
        if filtros.busqueda:
            t = filtros.busqueda.strip()
            qs = qs.filter(
                Q(producto__sku__icontains=t)
                | Q(producto__nombre__icontains=t)
                | Q(ubicacion__codigo_ubicacion__icontains=t)
                | Q(lote__codigo_lote__icontains=t)
            )
        total = qs.count()
        filas = qs.order_by(
            "producto__sku",
            "ubicacion__almacen__codigo",
            "ubicacion__pasillo__orden_secuencia",
            "ubicacion__codigo_ubicacion",
        )[paginacion.desplazamiento : paginacion.desplazamiento + paginacion.tamano_pagina]
        return ResultadoPaginado(
            items=tuple(_mapear_stock_detallado(f) for f in filas),
            total=total,
            pagina=paginacion.pagina,
            tamano_pagina=paginacion.tamano_pagina,
        )

    def listar_por_producto(self, producto_id: UUID) -> tuple[StockDetallado, ...]:
        qs = self._base_detallado().filter(producto_id=producto_id).order_by(
            "ubicacion__almacen__codigo",
            "ubicacion__pasillo__orden_secuencia",
            "ubicacion__codigo_ubicacion",
        )
        return tuple(_mapear_stock_detallado(f) for f in qs)

    def listar_por_ubicacion(self, ubicacion_id: UUID) -> tuple[StockDetallado, ...]:
        qs = self._base_detallado().filter(ubicacion_id=ubicacion_id).order_by(
            "producto__sku", "lote__codigo_lote"
        )
        return tuple(_mapear_stock_detallado(f) for f in qs)

    def obtener_alertas_stock(self) -> tuple[AlertaStockProducto, ...]:
        productos = (
            ProductoORM.objects.select_related("categoria")
            .filter(activo=True)
            .annotate(
                disp=Coalesce(
                    Sum("existencias__cantidad_disponible", filter=Q(existencias__eliminado=False)),
                    CERO,
                ),
                res=Coalesce(
                    Sum("existencias__cantidad_reservada", filter=Q(existencias__eliminado=False)),
                    CERO,
                ),
                bloq=Coalesce(
                    Sum("existencias__cantidad_bloqueada", filter=Q(existencias__eliminado=False)),
                    CERO,
                ),
            )
            .order_by("sku")
        )
        alertas: list[AlertaStockProducto] = []
        for p in productos:
            if p.disp <= CERO:
                alertas.append(
                    AlertaStockProducto(
                        producto_id=p.id,
                        sku=p.sku,
                        nombre=p.nombre,
                        categoria_nombre=p.categoria.nombre,
                        stock_minimo=p.stock_minimo,
                        cantidad_disponible_total=p.disp,
                        cantidad_reservada_total=p.res,
                        cantidad_bloqueada_total=p.bloq,
                        tipo_alerta="AGOTADO",
                    )
                )
            elif p.stock_minimo > CERO and p.disp < p.stock_minimo:
                alertas.append(
                    AlertaStockProducto(
                        producto_id=p.id,
                        sku=p.sku,
                        nombre=p.nombre,
                        categoria_nombre=p.categoria.nombre,
                        stock_minimo=p.stock_minimo,
                        cantidad_disponible_total=p.disp,
                        cantidad_reservada_total=p.res,
                        cantidad_bloqueada_total=p.bloq,
                        tipo_alerta="STOCK_BAJO",
                    )
                )
        return tuple(alertas)

    def obtener_metricas_resumen(self, dias_vencimiento: int = 30) -> ResumenInventarioMetricas:
        resumen, _ = self.obtener_metricas_y_alertas(dias_vencimiento=dias_vencimiento)
        return resumen

    def obtener_metricas_y_alertas(
        self, dias_vencimiento: int = 30
    ) -> tuple[ResumenInventarioMetricas, tuple[AlertaStockProducto, ...]]:
        totales = StockUbicacionORM.objects.aggregate(
            disp=Coalesce(Sum("cantidad_disponible"), CERO),
            res=Coalesce(Sum("cantidad_reservada"), CERO),
            bloq=Coalesce(Sum("cantidad_bloqueada"), CERO),
        )
        alertas = self.obtener_alertas_stock()
        agotados = sum(1 for a in alertas if a.tipo_alerta == "AGOTADO")
        stock_bajo = sum(1 for a in alertas if a.tipo_alerta == "STOCK_BAJO")
        hoy = date.today()
        limite = hoy + timedelta(days=dias_vencimiento)
        lotes_prox = (
            LoteORM.objects.filter(
                fecha_vencimiento__isnull=False,
                fecha_vencimiento__gte=hoy,
                fecha_vencimiento__lte=limite,
            )
            .exclude(estado=LoteORM.Estado.AGOTADO)
            .count()
        )
        resumen = ResumenInventarioMetricas(
            productos_activos=ProductoORM.objects.filter(activo=True).count(),
            existencias_disponibles=totales["disp"],
            existencias_reservadas=totales["res"],
            existencias_bloqueadas=totales["bloq"],
            productos_stock_bajo=stock_bajo,
            productos_agotados=agotados,
            lotes_proximos_vencer=lotes_prox,
            total_movimientos=MovimientoInventarioORM.objects.count(),
        )
        return resumen, alertas

    def obtener_resumen_estado_ubicaciones(
        self, almacen_id: UUID | None = None
    ) -> dict[UUID, dict[str, object]]:
        qs = StockUbicacionORM.objects.select_related("producto")
        if almacen_id is not None:
            qs = qs.filter(ubicacion__almacen_id=almacen_id)

        por_ubicacion: dict[UUID, dict[str, object]] = {}
        por_prod_en_ubicacion: dict[tuple[UUID, UUID], dict[str, Decimal]] = {}
        for row in qs:
            entry = por_ubicacion.get(row.ubicacion_id)
            if entry is None:
                entry = {
                    "disponible": CERO,
                    "reservada": CERO,
                    "bloqueada": CERO,
                    "items": 0,
                }
                por_ubicacion[row.ubicacion_id] = entry
            entry["disponible"] = entry["disponible"] + row.cantidad_disponible  # type: ignore[operator]
            entry["reservada"] = entry["reservada"] + row.cantidad_reservada  # type: ignore[operator]
            entry["bloqueada"] = entry["bloqueada"] + row.cantidad_bloqueada  # type: ignore[operator]
            entry["items"] = int(entry["items"]) + 1  # type: ignore[arg-type]

            clave_pu = (row.ubicacion_id, row.producto_id)
            prod_entry = por_prod_en_ubicacion.get(clave_pu)
            if prod_entry is None:
                prod_entry = {"disp": CERO, "min": row.producto.stock_minimo}
                por_prod_en_ubicacion[clave_pu] = prod_entry
            prod_entry["disp"] = prod_entry["disp"] + row.cantidad_disponible

        ubicaciones_bajo: set[UUID] = {
            ubic_id
            for (ubic_id, _prod_id), pinfo in por_prod_en_ubicacion.items()
            if pinfo["disp"] > CERO and pinfo["min"] > CERO and pinfo["disp"] < pinfo["min"]
        }

        resultado: dict[UUID, dict[str, object]] = {}
        for ubic_id, info in por_ubicacion.items():
            disp = info["disponible"]
            if disp <= CERO:  # type: ignore[operator]
                estado = "agotado"
            elif ubic_id in ubicaciones_bajo:
                estado = "stock_bajo"
            else:
                estado = "disponible"
            resultado[ubic_id] = {
                "estado_inventario": estado,
                "cantidad_disponible": str(disp),
                "cantidad_reservada": str(info["reservada"]),
                "cantidad_bloqueada": str(info["bloqueada"]),
                "items_registrados": info["items"],
            }
        return resultado


def _mapear_movimiento_detallado(m: MovimientoInventarioORM) -> MovimientoDetallado:
    entidad = MovimientoInventario(
        id=m.id,
        producto_id=m.producto_id,
        lote_id=m.lote_id,
        ubicacion_origen_id=m.ubicacion_origen_id,
        ubicacion_destino_id=m.ubicacion_destino_id,
        tipo=TipoMovimiento(m.tipo),
        cantidad=m.cantidad,
        usuario_id=m.usuario_id,
        motivo=m.motivo,
        referencia_documental=m.referencia_documental,
        clave_idempotencia=m.clave_idempotencia,
        fecha=m.fecha,
        creado_en=m.creado_en,
        actualizado_en=m.actualizado_en,
        creado_por_id=m.creado_por_id,
        actualizado_por_id=m.actualizado_por_id,
        eliminado=m.eliminado,
        eliminado_en=m.eliminado_en,
        eliminado_por_id=m.eliminado_por_id,
    )
    return MovimientoDetallado(
        movimiento=entidad,
        producto_sku=m.producto.sku,
        producto_nombre=m.producto.nombre,
        lote_codigo=m.lote.codigo_lote if m.lote else None,
        ubicacion_origen_codigo=(
            m.ubicacion_origen.codigo_ubicacion if m.ubicacion_origen else None
        ),
        ubicacion_destino_codigo=(
            m.ubicacion_destino.codigo_ubicacion if m.ubicacion_destino else None
        ),
        usuario_username=m.usuario.username,
        usuario_nombre=m.usuario.nombre_completo,
    )


class RepositorioMovimientosDjango:
    def _base_qs(self):
        return MovimientoInventarioORM.objects.select_related(
            "producto",
            "lote",
            "ubicacion_origen",
            "ubicacion_destino",
            "usuario",
        )

    def obtener_por_id(self, movimiento_id: UUID) -> MovimientoDetallado | None:
        m = self._base_qs().filter(id=movimiento_id).first()
        return _mapear_movimiento_detallado(m) if m else None

    def obtener_por_clave_idempotencia(
        self, *, usuario_id: UUID, clave_idempotencia: str
    ) -> MovimientoDetallado | None:
        clave = clave_idempotencia.strip()
        if not clave:
            return None
        m = (
            self._base_qs()
            .filter(usuario_id=usuario_id, clave_idempotencia=clave)
            .first()
        )
        return _mapear_movimiento_detallado(m) if m else None

    def listar_paginado(
        self, filtros: FiltrosMovimientos, paginacion: Paginacion
    ) -> ResultadoPaginado[MovimientoDetallado]:
        qs = self._base_qs()
        if filtros.producto_id is not None:
            qs = qs.filter(producto_id=filtros.producto_id)
        if filtros.tipo is not None:
            qs = qs.filter(tipo=filtros.tipo.value)
        if filtros.usuario_id is not None:
            qs = qs.filter(usuario_id=filtros.usuario_id)
        if filtros.ubicacion_id is not None:
            qs = qs.filter(
                Q(ubicacion_origen_id=filtros.ubicacion_id)
                | Q(ubicacion_destino_id=filtros.ubicacion_id)
            )
        if filtros.fecha_desde is not None:
            qs = qs.filter(fecha__gte=filtros.fecha_desde)
        if filtros.fecha_hasta is not None:
            qs = qs.filter(fecha__lte=filtros.fecha_hasta)
        if filtros.busqueda:
            t = filtros.busqueda.strip()
            qs = qs.filter(
                Q(producto__sku__icontains=t)
                | Q(producto__nombre__icontains=t)
                | Q(motivo__icontains=t)
                | Q(referencia_documental__icontains=t)
            )
        total = qs.count()
        filas = qs.order_by("-fecha", "-creado_en")[
            paginacion.desplazamiento : paginacion.desplazamiento + paginacion.tamano_pagina
        ]
        return ResultadoPaginado(
            items=tuple(_mapear_movimiento_detallado(f) for f in filas),
            total=total,
            pagina=paginacion.pagina,
            tamano_pagina=paginacion.tamano_pagina,
        )

    def guardar(self, movimiento: MovimientoInventario) -> MovimientoInventario:
        instancia = MovimientoInventarioORM.objects.create(
            id=movimiento.id,
            producto_id=movimiento.producto_id,
            lote_id=movimiento.lote_id,
            ubicacion_origen_id=movimiento.ubicacion_origen_id,
            ubicacion_destino_id=movimiento.ubicacion_destino_id,
            tipo=movimiento.tipo.value,
            cantidad=movimiento.cantidad,
            fecha=movimiento.fecha,
            usuario_id=movimiento.usuario_id,
            motivo=movimiento.motivo,
            referencia_documental=movimiento.referencia_documental,
            clave_idempotencia=movimiento.clave_idempotencia,
            creado_por_id=movimiento.creado_por_id,
            actualizado_por_id=movimiento.actualizado_por_id,
        )
        return _mapear_movimiento_detallado(
            self._base_qs().get(id=instancia.id)
        ).movimiento


class ConsultaInventarioPickingDjango:
    """Adaptador puro de lectura preparado para el motor de optimizacion de rutas."""

    def obtener_candidatos_por_producto(
        self,
        *,
        producto_id: UUID,
        almacen_id: UUID | None = None,
    ) -> tuple[CandidatoPicking, ...]:
        qs = (
            StockUbicacionORM.objects.select_related(
                "producto",
                "lote",
                "ubicacion",
                "ubicacion__almacen",
                "ubicacion__pasillo",
            )
            .filter(
                producto_id=producto_id,
                producto__activo=True,
                ubicacion__activo=True,
                ubicacion__eliminado=False,
                cantidad_disponible__gt=0,
            )
            .exclude(lote__estado__in=[LoteORM.Estado.BLOQUEADO, LoteORM.Estado.VENCIDO])
        )
        if almacen_id is not None:
            qs = qs.filter(ubicacion__almacen_id=almacen_id)

        filas = list(qs)
        if not filas:
            return ()

        hoy = date.today()
        filtradas = [
            s
            for s in filas
            if not (s.lote and s.lote.fecha_vencimiento and s.lote.fecha_vencimiento < hoy)
        ]

        requiere_venc = filas[0].producto.requiere_vencimiento
        estrategia = seleccionar_estrategia_lote(requiere_venc)

        if estrategia.value == "FEFO":
            filtradas.sort(
                key=lambda s: (
                    s.lote.fecha_vencimiento if s.lote and s.lote.fecha_vencimiento else date.max,
                    s.lote.fecha_ingreso if s.lote else date.max,
                    s.ubicacion.pasillo.orden_secuencia,
                    s.ubicacion.codigo_ubicacion,
                )
            )
        else:
            filtradas.sort(
                key=lambda s: (
                    s.lote.fecha_ingreso if s.lote else date.max,
                    s.ubicacion.pasillo.orden_secuencia,
                    s.ubicacion.codigo_ubicacion,
                )
            )

        return tuple(
            CandidatoPicking(
                producto_id=s.producto_id,
                sku=s.producto.sku,
                nombre=s.producto.nombre,
                peso_kg=s.producto.peso_kg,
                requiere_vencimiento=s.producto.requiere_vencimiento,
                estrategia_sugerida=estrategia.value,
                almacen_id=s.ubicacion.almacen_id,
                almacen_codigo=s.ubicacion.almacen.codigo,
                pasillo_id=s.ubicacion.pasillo_id,
                pasillo_codigo=s.ubicacion.pasillo.codigo,
                orden_pasillo=s.ubicacion.pasillo.orden_secuencia,
                estante=s.ubicacion.estante,
                nivel=s.ubicacion.nivel,
                ubicacion_id=s.ubicacion_id,
                codigo_ubicacion=s.ubicacion.codigo_ubicacion,
                lote_id=s.lote_id,
                codigo_lote=s.lote.codigo_lote if s.lote else None,
                fecha_ingreso=s.lote.fecha_ingreso if s.lote else None,
                fecha_vencimiento=s.lote.fecha_vencimiento if s.lote else None,
                cantidad_disponible=s.cantidad_disponible,
                cantidad_reservada=s.cantidad_reservada,
            )
            for s in filtradas
        )


class VerificadorOperacionesConInventarioAdapter:
    """Conecta las validaciones de desactivacion de almacenes con stock real en PostgreSQL."""

    def _filtro_stock_positivo(self) -> Q:
        return (
            Q(cantidad_disponible__gt=0)
            | Q(cantidad_reservada__gt=0)
            | Q(cantidad_bloqueada__gt=0)
        )

    def tiene_operaciones_activas_almacen(self, almacen_id: UUID) -> tuple[bool, str]:
        existe = StockUbicacionORM.objects.filter(
            self._filtro_stock_positivo(),
            ubicacion__almacen_id=almacen_id,
        ).exists()
        if existe:
            return True, "No se puede desactivar el almacen porque contiene stock activo."
        return False, ""

    def tiene_stock_activo_pasillo(self, pasillo_id: UUID) -> tuple[bool, str]:
        existe = StockUbicacionORM.objects.filter(
            self._filtro_stock_positivo(),
            ubicacion__pasillo_id=pasillo_id,
        ).exists()
        if existe:
            return True, "No se puede desactivar el pasillo porque tiene ubicaciones con stock activo."
        return False, ""

    def tiene_stock_activo_ubicacion(self, ubicacion_id: UUID) -> tuple[bool, str]:
        existe = StockUbicacionORM.objects.filter(
            self._filtro_stock_positivo(),
            ubicacion_id=ubicacion_id,
        ).exists()
        if existe:
            return True, "No se puede desactivar la ubicacion porque tiene stock activo."
        return False, ""
