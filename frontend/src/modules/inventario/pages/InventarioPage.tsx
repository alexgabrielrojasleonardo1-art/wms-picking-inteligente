import { useQuery } from "@tanstack/react-query";
import {
  ArrowDownLeft,
  ArrowLeftRight,
  Boxes,
  Grid3X3,
} from "lucide-react";
import { Link } from "react-router-dom";

import { useAuthStore } from "@/app/store/useAuthStore";
import { InventarioNav } from "@/modules/inventario/components/InventarioNav";
import {
  ETIQUETA_MOVIMIENTO,
  formatearCantidad,
  formatearFechaCorta,
} from "@/modules/inventario/utils/formato";
import { inventarioService } from "@/shared/api/inventarioService";
import { Badge } from "@/shared/components/ui/Badge";
import { Panel } from "@/shared/components/ui/Panel";
import {
  EmptyState,
  ErrorState,
  LoadingState,
} from "@/shared/components/ui/StateDisplay";

export function InventarioPage() {
  const permisos = useAuthStore((s) => s.usuario?.rol.permisos ?? []);
  const puedeGestionar = permisos.includes("inventario.gestionar");

  const consultaResumen = useQuery({
    queryKey: ["inventario", "resumen"],
    queryFn: () => inventarioService.obtenerResumen(30),
  });

  const consultaAlertas = useQuery({
    queryKey: ["inventario", "alertas"],
    queryFn: () => inventarioService.obtenerAlertas(),
  });

  const consultaVencimientos = useQuery({
    queryKey: ["inventario", "proximos-vencer"],
    queryFn: () => inventarioService.obtenerProximosVencer(30),
  });

  const consultaMovimientos = useQuery({
    queryKey: ["inventario", "movimientos", "recientes"],
    queryFn: () =>
      inventarioService.listarMovimientos({ pagina: 1, tamano_pagina: 8 }),
  });

  const resumen = consultaResumen.data;
  const alertas = consultaAlertas.data ?? [];
  const lotesVencer = consultaVencimientos.data ?? [];
  const movimientos = consultaMovimientos.data?.resultados ?? [];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-wms-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded border border-wms-border bg-wms-surface text-wms-navy-900">
            <Boxes className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-wms-ink-900">
              Inventario y Existencias
            </h1>
            <p className="mt-0.5 text-sm text-wms-ink-500">
              Control de catalogo SKU, lotes, vencimientos y existencias por
              ubicacion fisica.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link
            to="/almacenes/mapa"
            className="inline-flex h-8 items-center gap-1.5 rounded border border-wms-borderStrong bg-wms-surface px-3 text-xs font-medium text-wms-ink-900 hover:bg-wms-subtle"
          >
            <Grid3X3 className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Mapa del almacen</span>
          </Link>
          {puedeGestionar ? (
            <Link
              to="/inventario/movimientos"
              className="inline-flex h-8 items-center gap-1.5 rounded border border-wms-navy-900 bg-wms-navy-900 px-3 text-xs font-medium text-white hover:bg-wms-navy-700"
            >
              <ArrowDownLeft className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Registrar movimiento</span>
            </Link>
          ) : null}
        </div>
      </div>

      <div className="overflow-hidden rounded-md border border-wms-border bg-wms-surface">
        <InventarioNav />
      </div>

      {consultaResumen.isLoading ? (
        <Panel>
          <LoadingState mensaje="Calculando indicadores de inventario..." />
        </Panel>
      ) : consultaResumen.isError || !resumen ? (
        <ErrorState
          mensaje="No fue posible consultar el resumen de inventario."
          onReintentar={() => void consultaResumen.refetch()}
        />
      ) : (
        <div className="grid grid-cols-2 divide-y divide-wms-border overflow-hidden rounded-md border border-wms-border bg-wms-surface lg:grid-cols-5 lg:divide-x lg:divide-y-0">
          <div className="p-4">
            <p className="text-xs font-medium text-wms-ink-500">
              Productos activos
            </p>
            <p className="mt-1 font-mono text-2xl font-semibold text-wms-navy-900 tabular-nums">
              {resumen.productos_activos}
            </p>
            <p className="mt-0.5 text-xs text-wms-ink-500">en catalogo</p>
          </div>
          <div className="p-4">
            <p className="text-xs font-medium text-wms-ink-500">
              Existencias disponibles
            </p>
            <p className="mt-1 font-mono text-2xl font-semibold text-wms-estado-ok tabular-nums">
              {formatearCantidad(resumen.existencias_disponibles)}
            </p>
            <p className="mt-0.5 text-xs text-wms-ink-500">
              {formatearCantidad(resumen.existencias_reservadas)} res. ·{" "}
              {formatearCantidad(resumen.existencias_bloqueadas)} bloq.
            </p>
          </div>
          <div className="p-4">
            <p className="text-xs font-medium text-wms-ink-500">Stock bajo</p>
            <p className="mt-1 font-mono text-2xl font-semibold text-wms-estado-warn tabular-nums">
              {resumen.productos_stock_bajo}
            </p>
            <p className="mt-0.5 text-xs text-wms-ink-500">bajo el minimo</p>
          </div>
          <div className="p-4">
            <p className="text-xs font-medium text-wms-ink-500">Agotados</p>
            <p className="mt-1 font-mono text-2xl font-semibold text-wms-estado-error tabular-nums">
              {resumen.productos_agotados}
            </p>
            <p className="mt-0.5 text-xs text-wms-ink-500">sin disponibilidad</p>
          </div>
          <div className="p-4">
            <p className="text-xs font-medium text-wms-ink-500">
              Lotes por vencer
            </p>
            <p className="mt-1 font-mono text-2xl font-semibold text-wms-navy-900 tabular-nums">
              {resumen.lotes_proximos_vencer}
            </p>
            <p className="mt-0.5 text-xs text-wms-ink-500">proximos 30 dias</p>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <Panel
          titulo="Alertas de stock"
          subtitulo="Productos activos bajo su umbral minimo o sin stock"
          sinRelleno
          className="lg:col-span-6"
          acciones={
            <Link
              to="/inventario/productos"
              className="text-xs font-medium text-wms-navy-700 hover:underline"
            >
              Ver productos
            </Link>
          }
        >
          {consultaAlertas.isLoading ? (
            <LoadingState mensaje="Evaluando umbrales de stock..." />
          ) : alertas.length === 0 ? (
            <EmptyState
              titulo="Sin alertas de stock activas"
              descripcion="Cuando un producto alcance su stock minimo o quede agotado aparecera listado aqui."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-wms-border bg-wms-subtle">
                    <th className="px-4 py-2 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Producto
                    </th>
                    <th className="px-4 py-2 text-right font-semibold uppercase tracking-wider text-wms-ink-700">
                      Disp.
                    </th>
                    <th className="px-4 py-2 text-right font-semibold uppercase tracking-wider text-wms-ink-700">
                      Minimo
                    </th>
                    <th className="px-4 py-2 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Estado
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-wms-border">
                  {alertas.slice(0, 10).map((alerta) => (
                    <tr key={alerta.producto_id} className="hover:bg-wms-canvas/70">
                      <td className="px-4 py-2.5">
                        <Link
                          to={`/inventario/productos/${alerta.producto_id}`}
                          className="font-medium text-wms-ink-900 hover:text-wms-navy-700 hover:underline"
                        >
                          {alerta.nombre}
                        </Link>
                        <p className="font-mono text-[11px] text-wms-ink-500">
                          {alerta.sku} · {alerta.categoria_nombre}
                        </p>
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono font-semibold text-wms-ink-900 tabular-nums">
                        {formatearCantidad(alerta.cantidad_disponible_total)}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-wms-ink-500 tabular-nums">
                        {formatearCantidad(alerta.stock_minimo)}
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge
                          variante={
                            alerta.tipo_alerta === "AGOTADO"
                              ? "incidencia"
                              : "advertencia"
                          }
                        >
                          {alerta.tipo_alerta === "AGOTADO" ? "Agotado" : "Bajo"}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>

        <Panel
          titulo="Lotes proximos a vencer"
          subtitulo="Horizonte de 30 dias calendario"
          sinRelleno
          className="lg:col-span-6"
          acciones={
            <Link
              to="/inventario/lotes"
              className="text-xs font-medium text-wms-navy-700 hover:underline"
            >
              Gestionar lotes
            </Link>
          }
        >
          {consultaVencimientos.isLoading ? (
            <LoadingState mensaje="Consultando vencimientos..." />
          ) : lotesVencer.length === 0 ? (
            <EmptyState
              titulo="Sin lotes proximos a vencer"
              descripcion="No se encontraron lotes con vencimiento dentro de los proximos 30 dias."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-wms-border bg-wms-subtle">
                    <th className="px-4 py-2 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Lote
                    </th>
                    <th className="px-4 py-2 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Producto
                    </th>
                    <th className="px-4 py-2 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Vence
                    </th>
                    <th className="px-4 py-2 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Estado
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-wms-border">
                  {lotesVencer.slice(0, 10).map((lote) => (
                    <tr key={lote.id} className="hover:bg-wms-canvas/70">
                      <td className="px-4 py-2.5 font-mono font-semibold text-wms-navy-900">
                        {lote.codigo_lote}
                      </td>
                      <td className="px-4 py-2.5">
                        <p className="font-medium text-wms-ink-900">
                          {lote.producto_nombre}
                        </p>
                        <p className="font-mono text-[11px] text-wms-ink-500">
                          {lote.producto_sku}
                        </p>
                      </td>
                      <td className="px-4 py-2.5 font-mono text-wms-ink-700 tabular-nums">
                        {formatearFechaCorta(lote.fecha_vencimiento)}
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge
                          variante={lote.vencido ? "incidencia" : "advertencia"}
                        >
                          {lote.vencido ? "Vencido" : "Por vencer"}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
      </div>

      <Panel
        titulo="Ultimos movimientos"
        subtitulo="Entradas, salidas, ajustes y traslados recientes"
        sinRelleno
        acciones={
          <Link
            to="/inventario/movimientos"
            className="inline-flex items-center gap-1 text-xs font-medium text-wms-navy-700 hover:underline"
          >
            <ArrowLeftRight className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Historial completo</span>
          </Link>
        }
      >
        {consultaMovimientos.isLoading ? (
          <LoadingState mensaje="Consultando movimientos recientes..." />
        ) : movimientos.length === 0 ? (
          <EmptyState
            titulo="Sin movimientos registrados"
            descripcion="Registra entradas, salidas o traslados para auditar la trazabilidad del inventario."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-wms-border bg-wms-subtle">
                  <th className="px-4 py-2 font-semibold uppercase tracking-wider text-wms-ink-700">
                    Tipo
                  </th>
                  <th className="px-4 py-2 font-semibold uppercase tracking-wider text-wms-ink-700">
                    Producto
                  </th>
                  <th className="px-4 py-2 text-right font-semibold uppercase tracking-wider text-wms-ink-700">
                    Cantidad
                  </th>
                  <th className="px-4 py-2 font-semibold uppercase tracking-wider text-wms-ink-700">
                    Ruta fisica
                  </th>
                  <th className="px-4 py-2 font-semibold uppercase tracking-wider text-wms-ink-700">
                    Responsable
                  </th>
                  <th className="px-4 py-2 font-semibold uppercase tracking-wider text-wms-ink-700">
                    Fecha
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-wms-border">
                {movimientos.map((m) => {
                  const info = ETIQUETA_MOVIMIENTO[m.tipo];
                  return (
                    <tr key={m.id} className="hover:bg-wms-canvas/70">
                      <td className="px-4 py-2.5">
                        <Badge variante={info.variante}>{info.texto}</Badge>
                      </td>
                      <td className="px-4 py-2.5">
                        <p className="font-mono font-medium text-wms-ink-900">
                          {m.producto_sku}
                        </p>
                        <p className="max-w-[220px] truncate text-wms-ink-500">
                          {m.producto_nombre}
                        </p>
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono font-semibold text-wms-ink-900 tabular-nums">
                        {formatearCantidad(m.cantidad)}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-wms-ink-700">
                        {m.ubicacion_origen_codigo && m.ubicacion_destino_codigo
                          ? `${m.ubicacion_origen_codigo} -> ${m.ubicacion_destino_codigo}`
                          : m.ubicacion_destino_codigo ||
                            m.ubicacion_origen_codigo ||
                            "—"}
                      </td>
                      <td className="px-4 py-2.5 text-wms-ink-700">
                        {m.usuario_nombre}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-wms-ink-500 tabular-nums">
                        {formatearFechaCorta(m.fecha)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </div>
  );
}
