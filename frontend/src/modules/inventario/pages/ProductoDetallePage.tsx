import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowDownLeft, ArrowLeft, Boxes, Pencil, Plus } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { useAuthStore } from "@/app/store/useAuthStore";
import {
  LoteFormModal,
  MovimientoFormModal,
  ProductoFormModal,
} from "@/modules/inventario/components/InventarioModales";
import {
  BADGE_ESTADO_LOTE,
  BADGE_ESTADO_STOCK,
  formatearCantidad,
  formatearFechaCorta,
} from "@/modules/inventario/utils/formato";
import { inventarioService } from "@/shared/api/inventarioService";
import { Badge } from "@/shared/components/ui/Badge";
import { Button } from "@/shared/components/ui/Button";
import { Panel } from "@/shared/components/ui/Panel";
import {
  EmptyState,
  ErrorState,
  LoadingState,
} from "@/shared/components/ui/StateDisplay";

export function ProductoDetallePage() {
  const { productoId = "" } = useParams();
  const permisos = useAuthStore((s) => s.usuario?.rol.permisos ?? []);
  const puedeGestionar = permisos.includes("inventario.gestionar");

  const [modalEditar, setModalEditar] = useState(false);
  const [modalLote, setModalLote] = useState(false);
  const [modalEntrada, setModalEntrada] = useState(false);

  const consultaProducto = useQuery({
    queryKey: ["inventario", "producto", productoId],
    queryFn: () => inventarioService.obtenerProducto(productoId),
    enabled: Boolean(productoId),
  });

  const consultaExistencias = useQuery({
    queryKey: ["inventario", "producto", productoId, "existencias"],
    queryFn: () => inventarioService.obtenerExistenciasProducto(productoId),
    enabled: Boolean(productoId),
  });

  const consultaLotes = useQuery({
    queryKey: ["inventario", "lotes", { producto: productoId }],
    queryFn: () =>
      inventarioService.listarLotes({
        producto: productoId,
        pagina: 1,
        tamano_pagina: 50,
      }),
    enabled: Boolean(productoId),
  });

  if (consultaProducto.isLoading) {
    return (
      <Panel>
        <LoadingState mensaje="Cargando ficha del producto..." />
      </Panel>
    );
  }

  if (consultaProducto.isError || !consultaProducto.data) {
    return (
      <ErrorState
        mensaje="No fue posible consultar el producto solicitado."
        onReintentar={() => void consultaProducto.refetch()}
      />
    );
  }

  const producto = consultaProducto.data;
  const existencias = consultaExistencias.data ?? [];
  const lotes = consultaLotes.data?.resultados ?? [];
  const estadoStock = BADGE_ESTADO_STOCK[producto.estado_stock];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-wms-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-1">
          <Link
            to="/inventario/productos"
            className="inline-flex items-center gap-1 text-xs font-medium text-wms-ink-500 hover:text-wms-navy-900"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Volver a productos</span>
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <Boxes className="h-5 w-5 text-wms-navy-900" aria-hidden="true" />
            <h1 className="text-xl font-semibold text-wms-ink-900">
              {producto.nombre}
            </h1>
            <span className="rounded border border-wms-border bg-wms-subtle px-2 py-0.5 font-mono text-xs font-semibold text-wms-navy-900">
              {producto.sku}
            </span>
            <Badge variante={estadoStock.variante}>{estadoStock.texto}</Badge>
          </div>
          <p className="text-xs text-wms-ink-500">
            {producto.categoria_nombre} · Unidad: {producto.unidad_medida} ·
            Peso: {formatearCantidad(producto.peso_kg)} kg
          </p>
        </div>

        {puedeGestionar ? (
          <div className="flex flex-wrap items-center gap-2">
            <Button
              size="sm"
              variant="secondary"
              onClick={() => setModalEditar(true)}
              iconoIzquierda={<Pencil className="h-3.5 w-3.5" />}
            >
              Editar
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => setModalLote(true)}
              iconoIzquierda={<Plus className="h-3.5 w-3.5" />}
            >
              Nuevo lote
            </Button>
            <Button
              size="sm"
              variant="primary"
              onClick={() => setModalEntrada(true)}
              iconoIzquierda={<ArrowDownLeft className="h-3.5 w-3.5" />}
            >
              Registrar entrada
            </Button>
          </div>
        ) : null}
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <Panel titulo="Ficha tecnica" className="lg:col-span-7">
          <dl className="grid grid-cols-2 gap-4 text-xs sm:grid-cols-3">
            <div>
              <dt className="font-semibold uppercase tracking-wider text-wms-ink-500">
                SKU
              </dt>
              <dd className="mt-1 font-mono font-semibold text-wms-navy-900">
                {producto.sku}
              </dd>
            </div>
            <div>
              <dt className="font-semibold uppercase tracking-wider text-wms-ink-500">
                Codigo de barras
              </dt>
              <dd className="mt-1 font-mono text-wms-ink-900">
                {producto.codigo_barras || "—"}
              </dd>
            </div>
            <div>
              <dt className="font-semibold uppercase tracking-wider text-wms-ink-500">
                Estado
              </dt>
              <dd className="mt-1">
                <Badge
                  variante={producto.activo ? "operativo" : "incidencia"}
                  punto
                >
                  {producto.activo ? "Activo" : "Inactivo"}
                </Badge>
              </dd>
            </div>
            <div>
              <dt className="font-semibold uppercase tracking-wider text-wms-ink-500">
                Stock minimo
              </dt>
              <dd className="mt-1 font-mono text-wms-ink-900 tabular-nums">
                {formatearCantidad(producto.stock_minimo)}{" "}
                {producto.unidad_medida}
              </dd>
            </div>
            <div>
              <dt className="font-semibold uppercase tracking-wider text-wms-ink-500">
                Ubicacion principal
              </dt>
              <dd className="mt-1 font-mono text-wms-ink-900">
                {producto.ubicacion_principal_codigo || "Sin asignar"}
              </dd>
            </div>
            <div>
              <dt className="font-semibold uppercase tracking-wider text-wms-ink-500">
                Control vencimiento
              </dt>
              <dd className="mt-1 text-wms-ink-900">
                {producto.requiere_vencimiento ? "Si (FEFO)" : "No (FIFO)"}
              </dd>
            </div>
          </dl>
        </Panel>

        <Panel titulo="Balance de existencias" className="lg:col-span-5">
          <div className="grid grid-cols-3 gap-3 text-xs">
            <div className="rounded border border-wms-estado-okBorder bg-wms-estado-okBg p-3">
              <p className="text-wms-estado-ok">Disponible</p>
              <p className="mt-1 font-mono text-lg font-semibold text-wms-estado-ok tabular-nums">
                {formatearCantidad(producto.cantidad_disponible)}
              </p>
            </div>
            <div className="rounded border border-wms-border bg-wms-canvas p-3">
              <p className="text-wms-ink-500">Reservada</p>
              <p className="mt-1 font-mono text-lg font-semibold text-wms-navy-900 tabular-nums">
                {formatearCantidad(producto.cantidad_reservada)}
              </p>
            </div>
            <div className="rounded border border-wms-estado-warnBorder bg-wms-estado-warnBg p-3">
              <p className="text-wms-estado-warn">Bloqueada</p>
              <p className="mt-1 font-mono text-lg font-semibold text-wms-estado-warn tabular-nums">
                {formatearCantidad(producto.cantidad_bloqueada)}
              </p>
            </div>
          </div>
        </Panel>
      </div>

      <Panel
        titulo="Existencias por ubicacion y lote"
        subtitulo="Distribucion real en los almacenes"
        sinRelleno
      >
        {consultaExistencias.isLoading ? (
          <LoadingState mensaje="Consultando ubicaciones del producto..." />
        ) : existencias.length === 0 ? (
          <EmptyState
            titulo="Sin existencias registradas"
            descripcion="Este producto aun no registra stock en ninguna ubicacion fisica."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-wms-border bg-wms-subtle">
                  <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                    Ubicacion
                  </th>
                  <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                    Almacen / Pasillo
                  </th>
                  <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                    Lote
                  </th>
                  <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                    Vencimiento
                  </th>
                  <th className="px-4 py-2.5 text-right font-semibold uppercase tracking-wider text-wms-ink-700">
                    Disponible
                  </th>
                  <th className="px-4 py-2.5 text-right font-semibold uppercase tracking-wider text-wms-ink-700">
                    Reservada
                  </th>
                  <th className="px-4 py-2.5 text-right font-semibold uppercase tracking-wider text-wms-ink-700">
                    Bloqueada
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-wms-border">
                {existencias.map((s) => (
                  <tr key={s.stock_id} className="hover:bg-wms-canvas/70">
                    <td className="px-4 py-2.5 font-mono font-semibold text-wms-navy-900">
                      <Link
                        to={`/almacenes/${s.almacen_id}/mapa?pasillo=${s.pasillo_id}`}
                        className="hover:underline"
                      >
                        {s.codigo_ubicacion}
                      </Link>
                    </td>
                    <td className="px-4 py-2.5 text-wms-ink-700">
                      {s.almacen_codigo} · Pasillo {s.pasillo_codigo} ·{" "}
                      {s.estante} · N{String(s.nivel).padStart(2, "0")}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-wms-ink-700">
                      {s.codigo_lote || "Sin lote"}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-wms-ink-500 tabular-nums">
                      {formatearFechaCorta(s.fecha_vencimiento_lote)}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono font-semibold text-wms-estado-ok tabular-nums">
                      {formatearCantidad(s.cantidad_disponible)}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono text-wms-ink-700 tabular-nums">
                      {formatearCantidad(s.cantidad_reservada)}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono text-wms-ink-700 tabular-nums">
                      {formatearCantidad(s.cantidad_bloqueada)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>

      <Panel
        titulo="Lotes registrados"
        subtitulo="Trazabilidad por lote y fecha de vencimiento"
        sinRelleno
      >
        {lotes.length === 0 ? (
          <EmptyState
            titulo="Sin lotes asociados"
            descripcion="Los lotes permiten controlar fechas de ingreso y vencimiento."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-wms-border bg-wms-subtle">
                  <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                    Codigo lote
                  </th>
                  <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                    Ingreso
                  </th>
                  <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                    Vencimiento
                  </th>
                  <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                    Estado
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-wms-border">
                {lotes.map((lote) => {
                  const info = BADGE_ESTADO_LOTE[lote.estado];
                  return (
                    <tr key={lote.id}>
                      <td className="px-4 py-2.5 font-mono font-semibold text-wms-navy-900">
                        {lote.codigo_lote}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-wms-ink-700 tabular-nums">
                        {formatearFechaCorta(lote.fecha_ingreso)}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-wms-ink-700 tabular-nums">
                        {formatearFechaCorta(lote.fecha_vencimiento)}
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge variante={info.variante}>{info.texto}</Badge>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Panel>

      <ProductoFormModal
        abierto={modalEditar}
        productoEditando={producto}
        onCerrar={() => setModalEditar(false)}
      />
      <LoteFormModal
        abierto={modalLote}
        loteEditando={null}
        productoPreseleccionado={producto.id}
        onCerrar={() => setModalLote(false)}
      />
      <MovimientoFormModal
        abierto={modalEntrada}
        operacion="ENTRADA"
        productoInicial={producto.id}
        onCerrar={() => setModalEntrada(false)}
      />
    </div>
  );
}
