import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowLeftRight,
  ArrowUpRight,
  Boxes,
  Clock,
  Grid3X3,
  Plus,
  Users,
  Warehouse,
} from "lucide-react";
import { Link } from "react-router-dom";

import { useAuthStore } from "@/app/store/useAuthStore";
import { dashboardService } from "@/shared/api/dashboardService";
import { Badge, type BadgeVariant } from "@/shared/components/ui/Badge";
import { Panel } from "@/shared/components/ui/Panel";
import {
  EmptyState,
  ErrorState,
  LoadingState,
} from "@/shared/components/ui/StateDisplay";
import type { TipoMovimiento } from "@/shared/types/inventario";

const ETIQUETA_MOV: Record<TipoMovimiento, { texto: string; variante: BadgeVariant }> = {
  ENTRADA: { texto: "Entrada", variante: "operativo" },
  SALIDA: { texto: "Salida", variante: "incidencia" },
  AJUSTE_POSITIVO: { texto: "Ajuste +", variante: "operativo" },
  AJUSTE_NEGATIVO: { texto: "Ajuste -", variante: "advertencia" },
  TRASLADO: { texto: "Traslado", variante: "neutro" },
};

function formatearNumero(valor: string | number | undefined): string {
  const n = Number(valor ?? 0);
  return Number.isNaN(n)
    ? "0"
    : n.toLocaleString("es-CO", { maximumFractionDigits: 2 });
}

export function InicioPlataformaPage() {
  const { usuario, rolVisual } = useAuthStore();
  const consulta = useQuery({
    queryKey: ["dashboard", "resumen"],
    queryFn: () => dashboardService.obtenerResumen(),
  });

  if (consulta.isLoading) {
    return (
      <Panel>
        <LoadingState mensaje="Cargando resumen operativo..." />
      </Panel>
    );
  }

  if (consulta.isError || !consulta.data) {
    return (
      <ErrorState
        titulo="No fue posible cargar el tablero operativo"
        mensaje={
          consulta.error instanceof Error
            ? consulta.error.message
            : "Intenta actualizar nuevamente."
        }
        onReintentar={() => void consulta.refetch()}
      />
    );
  }

  const data = consulta.data;
  const esAdmin = data.rol === "ADMINISTRADOR";
  const inv = data.inventario;
  const alm = data.almacenes;
  const alertas = data.alertas_destacadas ?? [];
  const movimientos = data.ultimos_movimientos ?? [];
  const actividad = data.actividad_reciente ?? [];
  const operacion = data.operacion;

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-wms-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-wms-ink-900">
            {esAdmin ? "Panel de Administracion" : "Centro de Supervision Operativa"}
          </h1>
          <p className="mt-0.5 text-sm text-wms-ink-500">
            Bienvenido, {usuario?.nombre_completo ?? data.usuario_nombre}. Estado
            actual de almacenes, existencias y actividad reciente.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link
            to="/almacenes/mapa"
            className="inline-flex h-8 items-center gap-1.5 rounded border border-wms-borderStrong bg-wms-surface px-3 text-xs font-medium text-wms-ink-900 hover:bg-wms-subtle"
          >
            <Grid3X3 className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Mapa del almacen</span>
          </Link>
          <Link
            to="/inventario/movimientos"
            className="inline-flex h-8 items-center gap-1.5 rounded border border-wms-navy-900 bg-wms-navy-900 px-3 text-xs font-medium text-white hover:bg-wms-navy-700"
          >
            <ArrowLeftRight className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Movimientos</span>
          </Link>
        </div>
      </div>

      {/* Cinta compacta de metricas reales */}
      <div className="grid grid-cols-2 divide-y divide-wms-border overflow-hidden rounded-md border border-wms-border bg-wms-surface sm:grid-cols-4 sm:divide-x sm:divide-y-0">
        <div className="p-4">
          <p className="text-xs font-medium text-wms-ink-500">Almacenes activos</p>
          <p className="mt-1 font-mono text-2xl font-semibold text-wms-navy-900 tabular-nums">
            {alm?.activos ?? 0}
          </p>
          <p className="mt-0.5 text-xs text-wms-ink-500">
            {alm?.pasillos_activos ?? 0} pasillos · {alm?.ubicaciones_activas ?? 0} ubicaciones
          </p>
        </div>

        <div className="p-4">
          <p className="text-xs font-medium text-wms-ink-500">Productos activos</p>
          <p className="mt-1 font-mono text-2xl font-semibold text-wms-navy-900 tabular-nums">
            {inv?.productos_activos ?? 0}
          </p>
          <p className="mt-0.5 text-xs text-wms-ink-500">
            {formatearNumero(inv?.existencias_disponibles)} und. disponibles
          </p>
        </div>

        <div className="p-4">
          <p className="text-xs font-medium text-wms-ink-500">Alertas de stock</p>
          <p className="mt-1 font-mono text-2xl font-semibold text-wms-ink-900 tabular-nums">
            {(inv?.productos_stock_bajo ?? 0) + (inv?.productos_agotados ?? 0)}
          </p>
          <p className="mt-0.5 text-xs text-wms-ink-500">
            {inv?.productos_stock_bajo ?? 0} bajo · {inv?.productos_agotados ?? 0} agotado
          </p>
        </div>

        <div className="p-4">
          {esAdmin && data.usuarios ? (
            <>
              <p className="text-xs font-medium text-wms-ink-500">Usuarios activos</p>
              <p className="mt-1 font-mono text-2xl font-semibold text-wms-navy-900 tabular-nums">
                {data.usuarios.activos}
              </p>
              <p className="mt-0.5 text-xs text-wms-ink-500">
                {data.operarios_activos ?? 0} operarios · {data.usuarios.inactivos} inactivos
              </p>
            </>
          ) : (
            <>
              <p className="text-xs font-medium text-wms-ink-500">Operarios activos</p>
              <p className="mt-1 font-mono text-2xl font-semibold text-wms-navy-900 tabular-nums">
                {data.operarios_activos ?? 0}
              </p>
              <p className="mt-0.5 text-xs text-wms-ink-500">
                {inv?.lotes_proximos_vencer ?? 0} lotes por vencer (30 d)
              </p>
            </>
          )}
        </div>
      </div>

      {operacion ? (
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          {[
            ["Órdenes pendientes", operacion.ordenes_pendientes, "/ordenes"],
            ["Picking en ejecución", operacion.picking_en_ejecucion, "/picking"],
            ["Recepciones pendientes", operacion.recepciones_pendientes, "/inventario/recepciones"],
            ["Despachos preparados", operacion.despachos_preparados, "/despachos"],
          ].map(([label, value, href]) => (
            <Link key={label} to={String(href)} className="rounded-md border border-wms-border bg-wms-surface p-4 hover:border-wms-navy-700">
              <p className="text-xs font-medium text-wms-ink-500">{label}</p>
              <p className="mt-1 font-mono text-2xl font-semibold text-wms-navy-900">{value}</p>
            </Link>
          ))}
        </div>
      ) : null}

      {/* Accesos operativos directos */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Link
          to="/inventario/productos"
          className="flex items-center justify-between rounded-md border border-wms-border bg-wms-surface px-4 py-3 text-sm transition-colors hover:border-wms-navy-700"
        >
          <div className="flex items-center gap-2.5">
            <Boxes className="h-4 w-4 text-wms-navy-700" aria-hidden="true" />
            <span className="font-medium text-wms-ink-900">Catalogo de productos</span>
          </div>
          <ArrowUpRight className="h-4 w-4 text-wms-ink-400" aria-hidden="true" />
        </Link>

        <Link
          to="/inventario/existencias"
          className="flex items-center justify-between rounded-md border border-wms-border bg-wms-surface px-4 py-3 text-sm transition-colors hover:border-wms-navy-700"
        >
          <div className="flex items-center gap-2.5">
            <Plus className="h-4 w-4 text-wms-navy-700" aria-hidden="true" />
            <span className="font-medium text-wms-ink-900">Existencias por ubicacion</span>
          </div>
          <ArrowUpRight className="h-4 w-4 text-wms-ink-400" aria-hidden="true" />
        </Link>

        <Link
          to="/almacenes"
          className="flex items-center justify-between rounded-md border border-wms-border bg-wms-surface px-4 py-3 text-sm transition-colors hover:border-wms-navy-700"
        >
          <div className="flex items-center gap-2.5">
            <Warehouse className="h-4 w-4 text-wms-navy-700" aria-hidden="true" />
            <span className="font-medium text-wms-ink-900">Gestionar almacenes</span>
          </div>
          <ArrowUpRight className="h-4 w-4 text-wms-ink-400" aria-hidden="true" />
        </Link>

        {rolVisual === "ADMINISTRADOR" ? (
          <Link
            to="/usuarios"
            className="flex items-center justify-between rounded-md border border-wms-border bg-wms-surface px-4 py-3 text-sm transition-colors hover:border-wms-navy-700"
          >
            <div className="flex items-center gap-2.5">
              <Users className="h-4 w-4 text-wms-navy-700" aria-hidden="true" />
              <span className="font-medium text-wms-ink-900">Usuarios y perfiles</span>
            </div>
            <ArrowUpRight className="h-4 w-4 text-wms-ink-400" aria-hidden="true" />
          </Link>
        ) : (
          <Link
            to="/inventario"
            className="flex items-center justify-between rounded-md border border-wms-border bg-wms-surface px-4 py-3 text-sm transition-colors hover:border-wms-navy-700"
          >
            <div className="flex items-center gap-2.5">
              <AlertTriangle className="h-4 w-4 text-wms-amber-500" aria-hidden="true" />
              <span className="font-medium text-wms-ink-900">Alertas de inventario</span>
            </div>
            <ArrowUpRight className="h-4 w-4 text-wms-ink-400" aria-hidden="true" />
          </Link>
        )}
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <Panel
          titulo="Ultimos movimientos de inventario"
          subtitulo="Trazabilidad reciente en ubicaciones"
          className="lg:col-span-7"
          sinRelleno
          acciones={
            <Link
              to="/inventario/movimientos"
              className="text-xs font-medium text-wms-navy-700 hover:underline"
            >
              Ver historial
            </Link>
          }
        >
          {movimientos.length === 0 ? (
            <EmptyState
              titulo="Sin movimientos registrados"
              descripcion="Registra una entrada de inventario para comenzar a visualizar el flujo de existencias."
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
                      Ubicacion
                    </th>
                    <th className="px-4 py-2 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Fecha
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-wms-border">
                  {movimientos.map((m) => {
                    const info = ETIQUETA_MOV[m.tipo];
                    return (
                      <tr key={m.id}>
                        <td className="px-4 py-2.5">
                          <Badge variante={info.variante}>{info.texto}</Badge>
                        </td>
                        <td className="px-4 py-2.5">
                          <p className="font-mono font-medium text-wms-ink-900">
                            {m.producto_sku}
                          </p>
                          <p className="max-w-[200px] truncate text-wms-ink-500">
                            {m.producto_nombre}
                          </p>
                        </td>
                        <td className="px-4 py-2.5 text-right font-mono font-medium text-wms-ink-900 tabular-nums">
                          {formatearNumero(m.cantidad)}
                        </td>
                        <td className="px-4 py-2.5 font-mono text-wms-ink-700">
                          {m.ubicacion_origen_codigo && m.ubicacion_destino_codigo
                            ? `${m.ubicacion_origen_codigo} -> ${m.ubicacion_destino_codigo}`
                            : m.ubicacion_destino_codigo ||
                              m.ubicacion_origen_codigo ||
                              "—"}
                        </td>
                        <td className="px-4 py-2.5 font-mono text-wms-ink-500 tabular-nums">
                          {new Date(m.fecha).toLocaleDateString("es-CO")}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </Panel>

        <div className="space-y-5 lg:col-span-5">
          <Panel
            titulo="Alertas de inventario"
            subtitulo="Productos por debajo del minimo o agotados"
            sinRelleno
            acciones={
              <Link
                to="/inventario"
                className="text-xs font-medium text-wms-navy-700 hover:underline"
              >
                Ver todo
              </Link>
            }
          >
            {alertas.length === 0 ? (
              <EmptyState
                titulo="Sin alertas de stock"
                descripcion="Los productos activos se encuentran sobre su minimo configurado o aun no hay catalogo registrado."
              />
            ) : (
              <ul className="divide-y divide-wms-border text-xs">
                {alertas.map((a) => (
                  <li
                    key={a.producto_id}
                    className="flex items-center justify-between gap-3 px-4 py-2.5"
                  >
                    <div className="min-w-0">
                      <p className="truncate font-medium text-wms-ink-900">
                        {a.nombre}
                      </p>
                      <p className="font-mono text-[11px] text-wms-ink-500">
                        {a.sku} · Min. {formatearNumero(a.stock_minimo)}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <span className="font-mono font-semibold text-wms-ink-900 tabular-nums">
                        {formatearNumero(a.cantidad_disponible_total)}
                      </span>
                      <Badge
                        variante={
                          a.tipo_alerta === "AGOTADO"
                            ? "incidencia"
                            : "advertencia"
                        }
                      >
                        {a.tipo_alerta === "AGOTADO" ? "Agotado" : "Bajo"}
                      </Badge>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Panel>

          {esAdmin ? (
            <Panel
              titulo="Actividad reciente"
              subtitulo="Registros de auditoria del sistema"
              sinRelleno
            >
              {actividad.length === 0 ? (
                <EmptyState
                  titulo="Sin eventos recientes"
                  descripcion="Las acciones administrativas y operativas quedaran registradas aqui."
                />
              ) : (
                <ul className="divide-y divide-wms-border text-xs">
                  {actividad.slice(0, 6).map((ev) => (
                    <li
                      key={ev.id}
                      className="flex items-center justify-between gap-2 px-4 py-2.5"
                    >
                      <div className="flex min-w-0 items-center gap-2">
                        <Clock
                          className="h-3.5 w-3.5 shrink-0 text-wms-ink-400"
                          aria-hidden="true"
                        />
                        <span className="truncate font-medium text-wms-ink-900">
                          {ev.entidad} · {ev.accion.replace(/_/g, " ").toLowerCase()}
                        </span>
                      </div>
                      <span className="shrink-0 font-mono text-[11px] text-wms-ink-500 tabular-nums">
                        {new Date(ev.creado_en).toLocaleDateString("es-CO")}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </Panel>
          ) : null}
        </div>
      </div>
    </div>
  );
}
