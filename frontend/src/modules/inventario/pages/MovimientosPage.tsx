import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowDownLeft,
  ArrowLeftRight,
  ArrowUpRight,
  Eye,
  Search,
  SlidersHorizontal,
} from "lucide-react";

import { useAuthStore } from "@/app/store/useAuthStore";
import {
  MovimientoFormModal,
  type OperacionMovimientoModal,
} from "@/modules/inventario/components/InventarioModales";
import { InventarioNav } from "@/modules/inventario/components/InventarioNav";
import {
  ETIQUETA_MOVIMIENTO,
  formatearCantidad,
  formatearFechaHora,
} from "@/modules/inventario/utils/formato";
import { inventarioService } from "@/shared/api/inventarioService";
import { Badge } from "@/shared/components/ui/Badge";
import { Button } from "@/shared/components/ui/Button";
import { SelectInput, TextInput } from "@/shared/components/ui/FormControls";
import { Modal } from "@/shared/components/ui/Modal";
import { ServerPagination } from "@/shared/components/ui/ServerPagination";
import {
  EmptyState,
  ErrorState,
  LoadingState,
} from "@/shared/components/ui/StateDisplay";
import type {
  MovimientoInventario,
  TipoMovimiento,
} from "@/shared/types/inventario";

export function MovimientosPage() {
  const permisos = useAuthStore((s) => s.usuario?.rol.permisos ?? []);
  const puedeGestionar = permisos.includes("inventario.gestionar");

  const [busqueda, setBusqueda] = useState("");
  const [filtroTipo, setFiltroTipo] = useState<TipoMovimiento | "">("");
  const [fechaDesde, setFechaDesde] = useState("");
  const [fechaHasta, setFechaHasta] = useState("");
  const [pagina, setPagina] = useState(1);
  const [tamanoPagina, setTamanoPagina] = useState(20);

  const [operacionModal, setOperacionModal] =
    useState<OperacionMovimientoModal | null>(null);
  const [detalleMovimiento, setDetalleMovimiento] =
    useState<MovimientoInventario | null>(null);

  const consulta = useQuery({
    queryKey: [
      "inventario",
      "movimientos",
      { busqueda, filtroTipo, fechaDesde, fechaHasta, pagina, tamanoPagina },
    ],
    queryFn: () =>
      inventarioService.listarMovimientos({
        busqueda,
        tipo: filtroTipo,
        fecha_desde: fechaDesde || undefined,
        fecha_hasta: fechaHasta || undefined,
        pagina,
        tamano_pagina: tamanoPagina,
      }),
  });

  const movimientos = consulta.data?.resultados ?? [];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-wms-border pb-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded border border-wms-border bg-wms-surface text-wms-navy-900">
            <ArrowLeftRight className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-wms-ink-900">
              Movimientos de Inventario
            </h1>
            <p className="mt-0.5 text-sm text-wms-ink-500">
              Registro historico inmutable de entradas, salidas, ajustes y
              traslados atomicos.
            </p>
          </div>
        </div>

        {puedeGestionar ? (
          <div className="flex flex-wrap items-center gap-2">
            <Button
              size="sm"
              variant="primary"
              onClick={() => setOperacionModal("ENTRADA")}
              iconoIzquierda={<ArrowDownLeft className="h-3.5 w-3.5" />}
            >
              Entrada
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => setOperacionModal("SALIDA")}
              iconoIzquierda={<ArrowUpRight className="h-3.5 w-3.5" />}
            >
              Salida
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => setOperacionModal("AJUSTE")}
              iconoIzquierda={<SlidersHorizontal className="h-3.5 w-3.5" />}
            >
              Ajuste
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => setOperacionModal("TRASLADO")}
              iconoIzquierda={<ArrowLeftRight className="h-3.5 w-3.5" />}
            >
              Traslado
            </Button>
          </div>
        ) : null}
      </div>

      <div className="overflow-hidden rounded-md border border-wms-border bg-wms-surface">
        <InventarioNav />

        <div className="grid grid-cols-1 gap-3 border-b border-wms-border px-4 py-3 sm:grid-cols-2 lg:grid-cols-5">
          <div className="relative lg:col-span-2">
            <Search
              className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-wms-ink-400"
              aria-hidden="true"
            />
            <TextInput
              type="search"
              value={busqueda}
              onChange={(e) => {
                setBusqueda(e.target.value);
                setPagina(1);
              }}
              placeholder="Buscar SKU, motivo, referencia o usuario..."
              aria-label="Buscar movimientos"
              className="pl-8"
            />
          </div>

          <SelectInput
            value={filtroTipo}
            aria-label="Filtrar por tipo de movimiento"
            onChange={(e) => {
              setFiltroTipo(e.target.value as TipoMovimiento | "");
              setPagina(1);
            }}
          >
            <option value="">Todos los tipos</option>
            <option value="ENTRADA">Entrada</option>
            <option value="SALIDA">Salida</option>
            <option value="AJUSTE_POSITIVO">Ajuste positivo</option>
            <option value="AJUSTE_NEGATIVO">Ajuste negativo</option>
            <option value="TRASLADO">Traslado</option>
          </SelectInput>

          <TextInput
            type="date"
            aria-label="Fecha desde"
            value={fechaDesde}
            onChange={(e) => {
              setFechaDesde(e.target.value);
              setPagina(1);
            }}
          />

          <TextInput
            type="date"
            aria-label="Fecha hasta"
            value={fechaHasta}
            onChange={(e) => {
              setFechaHasta(e.target.value);
              setPagina(1);
            }}
          />
        </div>

        {consulta.isLoading ? (
          <LoadingState mensaje="Consultando historial de movimientos..." />
        ) : consulta.isError ? (
          <div className="p-4">
            <ErrorState
              mensaje="No fue posible consultar el historial de movimientos."
              onReintentar={() => void consulta.refetch()}
            />
          </div>
        ) : movimientos.length === 0 ? (
          <EmptyState
            titulo="Sin movimientos registrados"
            descripcion="Toda modificacion de existencias queda registrada aqui con responsable, fecha y referencia."
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-wms-border bg-wms-subtle">
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Fecha
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Tipo
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Producto
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Ruta fisica
                    </th>
                    <th className="px-4 py-2.5 text-right font-semibold uppercase tracking-wider text-wms-ink-700">
                      Cantidad
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Responsable
                    </th>
                    <th className="px-4 py-2.5 text-right font-semibold uppercase tracking-wider text-wms-ink-700">
                      Detalle
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-wms-border">
                  {movimientos.map((m) => {
                    const info = ETIQUETA_MOVIMIENTO[m.tipo];
                    return (
                      <tr key={m.id} className="hover:bg-wms-canvas/70">
                        <td className="px-4 py-2.5 font-mono text-wms-ink-700 tabular-nums">
                          {formatearFechaHora(m.fecha)}
                        </td>
                        <td className="px-4 py-2.5">
                          <Badge variante={info.variante}>{info.texto}</Badge>
                        </td>
                        <td className="px-4 py-2.5">
                          <p className="font-mono font-semibold text-wms-navy-900">
                            {m.producto_sku}
                          </p>
                          <p className="max-w-[200px] truncate text-wms-ink-500">
                            {m.producto_nombre}
                          </p>
                        </td>
                        <td className="px-4 py-2.5 font-mono text-wms-ink-700">
                          {m.ubicacion_origen_codigo &&
                          m.ubicacion_destino_codigo
                            ? `${m.ubicacion_origen_codigo} -> ${m.ubicacion_destino_codigo}`
                            : m.ubicacion_destino_codigo ||
                              m.ubicacion_origen_codigo ||
                              "—"}
                        </td>
                        <td className="px-4 py-2.5 text-right font-mono font-semibold text-wms-ink-900 tabular-nums">
                          {formatearCantidad(m.cantidad)}
                        </td>
                        <td className="px-4 py-2.5 text-wms-ink-700">
                          {m.usuario_nombre}
                        </td>
                        <td className="px-4 py-2.5 text-right">
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => setDetalleMovimiento(m)}
                            iconoIzquierda={<Eye className="h-3 w-3" />}
                          >
                            Ver
                          </Button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            {consulta.data ? (
              <ServerPagination
                total={consulta.data.total}
                pagina={consulta.data.pagina}
                tamanoPagina={consulta.data.tamano_pagina}
                totalPaginas={consulta.data.total_paginas}
                onCambiarPagina={setPagina}
                onCambiarTamano={(t) => {
                  setTamanoPagina(t);
                  setPagina(1);
                }}
              />
            ) : null}
          </>
        )}
      </div>

      {operacionModal ? (
        <MovimientoFormModal
          abierto={Boolean(operacionModal)}
          operacion={operacionModal}
          onCerrar={() => setOperacionModal(null)}
        />
      ) : null}

      <Modal
        abierto={Boolean(detalleMovimiento)}
        titulo="Detalle de movimiento"
        subtitulo="Registro historico auditado"
        anchoMaximo="md"
        onCerrar={() => setDetalleMovimiento(null)}
      >
        {detalleMovimiento ? (
          <dl className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <dt className="font-semibold uppercase text-wms-ink-500">Tipo</dt>
              <dd className="mt-1">
                <Badge
                  variante={ETIQUETA_MOVIMIENTO[detalleMovimiento.tipo].variante}
                >
                  {ETIQUETA_MOVIMIENTO[detalleMovimiento.tipo].texto}
                </Badge>
              </dd>
            </div>
            <div>
              <dt className="font-semibold uppercase text-wms-ink-500">Fecha</dt>
              <dd className="mt-1 font-mono text-wms-ink-900">
                {formatearFechaHora(detalleMovimiento.fecha)}
              </dd>
            </div>
            <div className="col-span-2">
              <dt className="font-semibold uppercase text-wms-ink-500">
                Producto
              </dt>
              <dd className="mt-1 text-wms-ink-900">
                <span className="font-mono font-semibold text-wms-navy-900">
                  {detalleMovimiento.producto_sku}
                </span>{" "}
                — {detalleMovimiento.producto_nombre}
              </dd>
            </div>
            <div>
              <dt className="font-semibold uppercase text-wms-ink-500">
                Cantidad
              </dt>
              <dd className="mt-1 font-mono text-sm font-semibold text-wms-navy-900 tabular-nums">
                {formatearCantidad(detalleMovimiento.cantidad)}
              </dd>
            </div>
            <div>
              <dt className="font-semibold uppercase text-wms-ink-500">Lote</dt>
              <dd className="mt-1 font-mono text-wms-ink-900">
                {detalleMovimiento.lote_codigo || "Sin lote"}
              </dd>
            </div>
            <div>
              <dt className="font-semibold uppercase text-wms-ink-500">
                Ubicacion origen
              </dt>
              <dd className="mt-1 font-mono text-wms-ink-900">
                {detalleMovimiento.ubicacion_origen_codigo || "—"}
              </dd>
            </div>
            <div>
              <dt className="font-semibold uppercase text-wms-ink-500">
                Ubicacion destino
              </dt>
              <dd className="mt-1 font-mono text-wms-ink-900">
                {detalleMovimiento.ubicacion_destino_codigo || "—"}
              </dd>
            </div>
            <div className="col-span-2">
              <dt className="font-semibold uppercase text-wms-ink-500">
                Responsable
              </dt>
              <dd className="mt-1 text-wms-ink-900">
                {detalleMovimiento.usuario_nombre} (
                <span className="font-mono text-wms-ink-500">
                  {detalleMovimiento.usuario_username}
                </span>
                )
              </dd>
            </div>
            <div className="col-span-2">
              <dt className="font-semibold uppercase text-wms-ink-500">
                Motivo
              </dt>
              <dd className="mt-1 text-wms-ink-900">
                {detalleMovimiento.motivo}
              </dd>
            </div>
            <div className="col-span-2">
              <dt className="font-semibold uppercase text-wms-ink-500">
                Referencia documental
              </dt>
              <dd className="mt-1 font-mono text-wms-ink-700">
                {detalleMovimiento.referencia_documental || "—"}
              </dd>
            </div>
          </dl>
        ) : null}
      </Modal>
    </div>
  );
}
