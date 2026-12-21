import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Grid3X3, Layers, Search } from "lucide-react";
import { Link } from "react-router-dom";

import { InventarioNav } from "@/modules/inventario/components/InventarioNav";
import { formatearCantidad } from "@/modules/inventario/utils/formato";
import { almacenesService } from "@/shared/api/almacenesService";
import { inventarioService } from "@/shared/api/inventarioService";
import { Badge } from "@/shared/components/ui/Badge";
import { SelectInput, TextInput } from "@/shared/components/ui/FormControls";
import { ServerPagination } from "@/shared/components/ui/ServerPagination";
import {
  EmptyState,
  ErrorState,
  LoadingState,
} from "@/shared/components/ui/StateDisplay";

export function ExistenciasPage() {
  const [busqueda, setBusqueda] = useState("");
  const [filtroAlmacen, setFiltroAlmacen] = useState("");
  const [filtroPasillo, setFiltroPasillo] = useState("");
  const [filtroEstante, setFiltroEstante] = useState("");
  const [filtroNivel, setFiltroNivel] = useState<number | "">("");
  const [soloConStock, setSoloConStock] = useState(false);
  const [pagina, setPagina] = useState(1);
  const [tamanoPagina, setTamanoPagina] = useState(20);

  const consultaAlmacenes = useQuery({
    queryKey: ["almacenes", "selector"],
    queryFn: () => almacenesService.listar({ pagina: 1, tamano_pagina: 100 }),
  });

  const consultaPasillos = useQuery({
    queryKey: ["pasillos", filtroAlmacen],
    queryFn: () => almacenesService.listarPasillos(filtroAlmacen),
    enabled: Boolean(filtroAlmacen),
  });

  const consulta = useQuery({
    queryKey: [
      "inventario",
      "existencias",
      {
        busqueda,
        filtroAlmacen,
        filtroPasillo,
        filtroEstante,
        filtroNivel,
        soloConStock,
        pagina,
        tamanoPagina,
      },
    ],
    queryFn: () =>
      inventarioService.listarExistencias({
        busqueda,
        almacen: filtroAlmacen || undefined,
        pasillo: filtroPasillo || undefined,
        estante: filtroEstante || undefined,
        nivel: filtroNivel,
        solo_con_stock: soloConStock,
        pagina,
        tamano_pagina: tamanoPagina,
      }),
  });

  const almacenes = consultaAlmacenes.data?.resultados ?? [];
  const pasillos = consultaPasillos.data ?? [];
  const existencias = consulta.data?.resultados ?? [];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-wms-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded border border-wms-border bg-wms-surface text-wms-navy-900">
            <Layers className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-wms-ink-900">
              Existencias por Ubicacion
            </h1>
            <p className="mt-0.5 text-sm text-wms-ink-500">
              Saldos disponibles, reservados y bloqueados desglosados por
              almacen, pasillo, estante, nivel y lote.
            </p>
          </div>
        </div>

        <Link
          to="/almacenes/mapa"
          className="inline-flex h-8 items-center gap-1.5 rounded border border-wms-borderStrong bg-wms-surface px-3 text-xs font-medium text-wms-ink-900 hover:bg-wms-subtle"
        >
          <Grid3X3 className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Ver en mapa</span>
        </Link>
      </div>

      <div className="overflow-hidden rounded-md border border-wms-border bg-wms-surface">
        <InventarioNav />

        <div className="grid grid-cols-1 gap-3 border-b border-wms-border px-4 py-3 sm:grid-cols-2 lg:grid-cols-6">
          <div className="relative sm:col-span-2">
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
              placeholder="Buscar SKU, producto, lote o ubicacion..."
              aria-label="Buscar existencias"
              className="pl-8"
            />
          </div>

          <SelectInput
            value={filtroAlmacen}
            aria-label="Filtrar por almacen"
            onChange={(e) => {
              setFiltroAlmacen(e.target.value);
              setFiltroPasillo("");
              setPagina(1);
            }}
          >
            <option value="">Todos los almacenes</option>
            {almacenes.map((a) => (
              <option key={a.id} value={a.id}>
                {a.codigo} — {a.nombre}
              </option>
            ))}
          </SelectInput>

          <SelectInput
            value={filtroPasillo}
            aria-label="Filtrar por pasillo"
            disabled={!filtroAlmacen}
            onChange={(e) => {
              setFiltroPasillo(e.target.value);
              setPagina(1);
            }}
          >
            <option value="">Todos los pasillos</option>
            {pasillos.map((p) => (
              <option key={p.id} value={p.id}>
                Pasillo {p.codigo}
              </option>
            ))}
          </SelectInput>

          <TextInput
            value={filtroEstante}
            placeholder="Estante (E01)"
            className="font-mono uppercase"
            aria-label="Filtrar por estante"
            onChange={(e) => {
              setFiltroEstante(e.target.value.toUpperCase());
              setPagina(1);
            }}
          />

          <div className="flex items-center gap-2">
            <TextInput
              type="number"
              min="1"
              placeholder="Nivel"
              className="w-20 font-mono"
              aria-label="Filtrar por nivel"
              value={filtroNivel}
              onChange={(e) => {
                setFiltroNivel(e.target.value ? Number(e.target.value) : "");
                setPagina(1);
              }}
            />
            <label className="flex cursor-pointer items-center gap-1.5 text-xs text-wms-ink-700">
              <input
                type="checkbox"
                checked={soloConStock}
                onChange={(e) => {
                  setSoloConStock(e.target.checked);
                  setPagina(1);
                }}
                className="h-4 w-4 rounded border-wms-borderStrong text-wms-navy-900"
              />
              <span>Con saldo</span>
            </label>
          </div>
        </div>

        {consulta.isLoading ? (
          <LoadingState mensaje="Consultando saldos de inventario..." />
        ) : consulta.isError ? (
          <div className="p-4">
            <ErrorState
              mensaje="No fue posible consultar las existencias."
              onReintentar={() => void consulta.refetch()}
            />
          </div>
        ) : existencias.length === 0 ? (
          <EmptyState
            titulo="Sin existencias registradas"
            descripcion="Los saldos se crean automaticamente al registrar entradas, ajustes o traslados de inventario."
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-wms-border bg-wms-subtle">
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Producto / SKU
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Almacen
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Pasillo
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Estante
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Nivel
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Lote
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
                      <td className="px-4 py-2.5">
                        <Link
                          to={`/inventario/productos/${s.producto_id}`}
                          className="font-medium text-wms-ink-900 hover:text-wms-navy-700 hover:underline"
                        >
                          {s.producto_nombre}
                        </Link>
                        <p className="font-mono text-[11px] text-wms-ink-500">
                          {s.sku}
                        </p>
                      </td>
                      <td className="px-4 py-2.5 font-mono text-wms-ink-700">
                        {s.almacen_codigo}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-wms-ink-700">
                        {s.pasillo_codigo}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-wms-ink-700">
                        {s.estante}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-wms-ink-700">
                        N{String(s.nivel).padStart(2, "0")}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-wms-ink-700">
                        {s.codigo_lote || (
                          <span className="text-wms-ink-400">Sin lote</span>
                        )}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono tabular-nums">
                        {Number(s.cantidad_disponible) === 0 ? (
                          <Badge variante="incidencia">0</Badge>
                        ) : (
                          <span className="font-semibold text-wms-estado-ok">
                            {formatearCantidad(s.cantidad_disponible)}
                          </span>
                        )}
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
    </div>
  );
}
