import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { CalendarClock, Pencil, Plus, Search } from "lucide-react";
import { Link } from "react-router-dom";

import { useAuthStore } from "@/app/store/useAuthStore";
import { LoteFormModal } from "@/modules/inventario/components/InventarioModales";
import { InventarioNav } from "@/modules/inventario/components/InventarioNav";
import {
  BADGE_ESTADO_LOTE,
  formatearFechaCorta,
} from "@/modules/inventario/utils/formato";
import { inventarioService } from "@/shared/api/inventarioService";
import { Badge } from "@/shared/components/ui/Badge";
import { Button } from "@/shared/components/ui/Button";
import { SelectInput, TextInput } from "@/shared/components/ui/FormControls";
import { ServerPagination } from "@/shared/components/ui/ServerPagination";
import {
  EmptyState,
  ErrorState,
  LoadingState,
} from "@/shared/components/ui/StateDisplay";
import type { EstadoLote, Lote } from "@/shared/types/inventario";

export function LotesPage() {
  const permisos = useAuthStore((s) => s.usuario?.rol.permisos ?? []);
  const puedeGestionar = permisos.includes("inventario.gestionar");

  const [busqueda, setBusqueda] = useState("");
  const [filtroEstado, setFiltroEstado] = useState<EstadoLote | "">("");
  const [soloProximos, setSoloProximos] = useState(false);
  const [pagina, setPagina] = useState(1);
  const [tamanoPagina, setTamanoPagina] = useState(20);

  const [modalAbierto, setModalAbierto] = useState(false);
  const [editando, setEditando] = useState<Lote | null>(null);

  const consulta = useQuery({
    queryKey: [
      "inventario",
      "lotes",
      { busqueda, filtroEstado, soloProximos, pagina, tamanoPagina },
    ],
    queryFn: () =>
      inventarioService.listarLotes({
        busqueda,
        estado: filtroEstado,
        proximos_dias: soloProximos ? 30 : undefined,
        pagina,
        tamano_pagina: tamanoPagina,
      }),
  });

  const lotes = consulta.data?.resultados ?? [];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-wms-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded border border-wms-border bg-wms-surface text-wms-navy-900">
            <CalendarClock className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-wms-ink-900">
              Control de Lotes y Vencimientos
            </h1>
            <p className="mt-0.5 text-sm text-wms-ink-500">
              Seguimiento por fecha de ingreso, caducidad y disponibilidad para
              despacho FIFO/FEFO.
            </p>
          </div>
        </div>

        {puedeGestionar ? (
          <Button
            variant="primary"
            size="sm"
            onClick={() => {
              setEditando(null);
              setModalAbierto(true);
            }}
            iconoIzquierda={<Plus className="h-3.5 w-3.5" />}
          >
            Nuevo lote
          </Button>
        ) : null}
      </div>

      <div className="overflow-hidden rounded-md border border-wms-border bg-wms-surface">
        <InventarioNav />

        <div className="flex flex-col gap-3 border-b border-wms-border px-4 py-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="relative w-full lg:max-w-sm">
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
              placeholder="Buscar por codigo de lote o producto..."
              aria-label="Buscar lotes"
              className="pl-8"
            />
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="w-40">
              <SelectInput
                value={filtroEstado}
                aria-label="Filtrar por estado"
                onChange={(e) => {
                  setFiltroEstado(e.target.value as EstadoLote | "");
                  setPagina(1);
                }}
              >
                <option value="">Todos los estados</option>
                <option value="DISPONIBLE">Disponible</option>
                <option value="BLOQUEADO">Bloqueado</option>
                <option value="VENCIDO">Vencido</option>
                <option value="AGOTADO">Agotado</option>
              </SelectInput>
            </div>

            <label className="flex cursor-pointer items-center gap-2 text-xs text-wms-ink-700">
              <input
                type="checkbox"
                checked={soloProximos}
                onChange={(e) => {
                  setSoloProximos(e.target.checked);
                  setPagina(1);
                }}
                className="h-4 w-4 rounded border-wms-borderStrong text-wms-navy-900"
              />
              <span>Proximos a vencer (30 d)</span>
            </label>
          </div>
        </div>

        {consulta.isLoading ? (
          <LoadingState mensaje="Consultando lotes..." />
        ) : consulta.isError ? (
          <div className="p-4">
            <ErrorState
              mensaje="No fue posible consultar los lotes."
              onReintentar={() => void consulta.refetch()}
            />
          </div>
        ) : lotes.length === 0 ? (
          <EmptyState
            titulo="Sin lotes encontrados"
            descripcion="No hay lotes registrados que coincidan con los filtros seleccionados."
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-wms-border bg-wms-subtle">
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Codigo lote
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Producto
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
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Alerta
                    </th>
                    {puedeGestionar ? (
                      <th className="px-4 py-2.5 text-right font-semibold uppercase tracking-wider text-wms-ink-700">
                        Acciones
                      </th>
                    ) : null}
                  </tr>
                </thead>
                <tbody className="divide-y divide-wms-border">
                  {lotes.map((lote) => {
                    const info = BADGE_ESTADO_LOTE[lote.estado];
                    return (
                      <tr key={lote.id} className="hover:bg-wms-canvas/70">
                        <td className="px-4 py-2.5 font-mono font-semibold text-wms-navy-900">
                          {lote.codigo_lote}
                        </td>
                        <td className="px-4 py-2.5">
                          <Link
                            to={`/inventario/productos/${lote.producto_id}`}
                            className="font-medium text-wms-ink-900 hover:text-wms-navy-700 hover:underline"
                          >
                            {lote.producto_nombre}
                          </Link>
                          <p className="font-mono text-[11px] text-wms-ink-500">
                            {lote.producto_sku}
                          </p>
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
                        <td className="px-4 py-2.5">
                          {lote.vencido ? (
                            <Badge variante="incidencia">Vencido</Badge>
                          ) : lote.proximo_a_vencer ? (
                            <Badge variante="advertencia">Por vencer</Badge>
                          ) : (
                            <span className="text-wms-ink-400">Vigente</span>
                          )}
                        </td>
                        {puedeGestionar ? (
                          <td className="px-4 py-2.5 text-right">
                            <Button
                              size="sm"
                              variant="secondary"
                              onClick={() => {
                                setEditando(lote);
                                setModalAbierto(true);
                              }}
                              iconoIzquierda={<Pencil className="h-3 w-3" />}
                            >
                              Editar
                            </Button>
                          </td>
                        ) : null}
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

      <LoteFormModal
        abierto={modalAbierto}
        loteEditando={editando}
        onCerrar={() => {
          setModalAbierto(false);
          setEditando(null);
        }}
      />
    </div>
  );
}
