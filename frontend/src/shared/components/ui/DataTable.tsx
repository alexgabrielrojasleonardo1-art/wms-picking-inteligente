import type { ReactNode } from "react";
import { useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, Search } from "lucide-react";

import { Button } from "@/shared/components/ui/Button";
import { TextInput } from "@/shared/components/ui/FormControls";
import {
  EmptyState,
  ErrorState,
  LoadingState,
} from "@/shared/components/ui/StateDisplay";

export interface ColumnaTabla<T> {
  clave: string;
  encabezado: string;
  alineacion?: "left" | "right" | "center";
  ancho?: string;
  render: (fila: T) => ReactNode;
}

interface DataTableProps<T> {
  datos: T[];
  columnas: ColumnaTabla<T>[];
  obtenerClaveFila: (fila: T) => string;
  cargando?: boolean;
  error?: string | null;
  onReintentar?: () => void;
  placeholderBusqueda?: string;
  filtrarFila?: (fila: T, termino: string) => boolean;
  filtrosExtra?: ReactNode;
  tamanoPaginaInicial?: number;
  tituloVacio?: string;
  descripcionVacia?: string;
}

export function DataTable<T>({
  datos,
  columnas,
  obtenerClaveFila,
  cargando = false,
  error = null,
  onReintentar,
  placeholderBusqueda = "Filtrar registros...",
  filtrarFila,
  filtrosExtra,
  tamanoPaginaInicial = 8,
  tituloVacio = "Sin registros disponibles",
  descripcionVacia = "No existen elementos para mostrar con los criterios actuales.",
}: DataTableProps<T>) {
  const [terminoBusqueda, setTerminoBusqueda] = useState("");
  const [paginaActual, setPaginaActual] = useState(1);
  const [tamanoPagina, setTamanoPagina] = useState(tamanoPaginaInicial);

  const datosFiltrados = useMemo(() => {
    const consulta = terminoBusqueda.trim().toLowerCase();
    if (!consulta || !filtrarFila) {
      return datos;
    }
    return datos.filter((fila) => filtrarFila(fila, consulta));
  }, [datos, terminoBusqueda, filtrarFila]);

  const totalRegistros = datosFiltrados.length;
  const totalPaginas = Math.max(1, Math.ceil(totalRegistros / tamanoPagina));
  const paginaSegura = Math.min(paginaActual, totalPaginas);
  const indiceInicio = (paginaSegura - 1) * tamanoPagina;
  const filasVisibles = datosFiltrados.slice(
    indiceInicio,
    indiceInicio + tamanoPagina,
  );

  const manejarCambioBusqueda = (valor: string) => {
    setTerminoBusqueda(valor);
    setPaginaActual(1);
  };

  return (
    <div className="overflow-hidden rounded-md border border-wms-border bg-wms-surface">
      {filtrarFila || filtrosExtra ? (
        <div className="flex flex-col gap-3 border-b border-wms-border bg-wms-surface px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
          {filtrarFila ? (
            <div className="relative w-full sm:max-w-xs">
              <Search
                className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-wms-ink-400"
                aria-hidden="true"
              />
              <TextInput
                type="search"
                value={terminoBusqueda}
                onChange={(e) => manejarCambioBusqueda(e.target.value)}
                placeholder={placeholderBusqueda}
                aria-label={placeholderBusqueda}
                className="pl-8"
              />
            </div>
          ) : (
            <div />
          )}
          {filtrosExtra ? (
            <div className="flex flex-wrap items-center gap-2">{filtrosExtra}</div>
          ) : null}
        </div>
      ) : null}

      {cargando ? (
        <LoadingState />
      ) : error ? (
        <div className="p-4">
          <ErrorState mensaje={error} onReintentar={onReintentar} />
        </div>
      ) : filasVisibles.length === 0 ? (
        <EmptyState titulo={tituloVacio} descripcion={descripcionVacia} />
      ) : (
        <>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-wms-border bg-wms-subtle">
                  {columnas.map((col) => (
                    <th
                      key={col.clave}
                      scope="col"
                      style={col.ancho ? { width: col.ancho } : undefined}
                      className={`px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700 ${
                        col.alineacion === "right"
                          ? "text-right"
                          : col.alineacion === "center"
                            ? "text-center"
                            : "text-left"
                      }`}
                    >
                      {col.encabezado}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-wms-border bg-wms-surface">
                {filasVisibles.map((fila) => (
                  <tr
                    key={obtenerClaveFila(fila)}
                    className="transition-colors hover:bg-wms-canvas/70"
                  >
                    {columnas.map((col) => (
                      <td
                        key={col.clave}
                        className={`px-4 py-2.5 align-middle text-sm text-wms-ink-900 ${
                          col.alineacion === "right"
                            ? "text-right tabular-nums"
                            : col.alineacion === "center"
                              ? "text-center"
                              : "text-left"
                        }`}
                      >
                        {col.render(fila)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex flex-col gap-3 border-t border-wms-border bg-wms-surface px-4 py-2.5 text-xs text-wms-ink-500 sm:flex-row sm:items-center sm:justify-between">
            <div className="tabular-nums">
              Mostrando{" "}
              <span className="font-semibold text-wms-ink-900">
                {indiceInicio + 1}
              </span>{" "}
              a{" "}
              <span className="font-semibold text-wms-ink-900">
                {Math.min(indiceInicio + tamanoPagina, totalRegistros)}
              </span>{" "}
              de{" "}
              <span className="font-semibold text-wms-ink-900">
                {totalRegistros}
              </span>{" "}
              registros
            </div>

            <div className="flex items-center gap-3">
              <label className="flex items-center gap-1.5">
                <span>Filas:</span>
                <select
                  value={tamanoPagina}
                  onChange={(e) => {
                    setTamanoPagina(Number(e.target.value));
                    setPaginaActual(1);
                  }}
                  aria-label="Filas por pagina"
                  className="h-7 rounded border border-wms-borderStrong bg-wms-surface px-1.5 text-xs text-wms-ink-900"
                >
                  {[5, 8, 12, 20].map((opcion) => (
                    <option key={opcion} value={opcion}>
                      {opcion}
                    </option>
                  ))}
                </select>
              </label>

              <div className="flex items-center gap-1">
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={paginaSegura <= 1}
                  onClick={() => setPaginaActual((p) => Math.max(1, p - 1))}
                  aria-label="Pagina anterior"
                >
                  <ChevronLeft className="h-3.5 w-3.5" />
                </Button>
                <span className="px-2 tabular-nums text-wms-ink-700">
                  {paginaSegura} / {totalPaginas}
                </span>
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={paginaSegura >= totalPaginas}
                  onClick={() =>
                    setPaginaActual((p) => Math.min(totalPaginas, p + 1))
                  }
                  aria-label="Pagina siguiente"
                >
                  <ChevronRight className="h-3.5 w-3.5" />
                </Button>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
